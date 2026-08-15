#!/usr/bin/env python
# -*- coding: utf-8 -*-
'''
LabNoteBook.py - a data logging application written in Python3 and PyQt5
  
Copyright 2020  <billwilliams2718@gmail.com>

This program is free software: you can redistribute it and/or modify it 
under the terms of the GNU General Public License as published by the 
Free Software Foundation, either version 3 of the License, or (at your 
option) any later version.

This program is distributed in the hope that it will be useful,but WITHOUT
ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or 
FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General Public License for 
more details.

You should have received a copy of the GNU General Public License along
with this program.  If not, see <https://www.gnu.org/licenses/>.
'''
from	platform			import *
from	PyQt5.QtCore		import *
from	PyQt5.QtGui			import *
from	PyQt5.QtWidgets		import *
from 	PyQt5.QtPrintSupport import *

import	os
import	sys
import	uuid
from	functools import partial		# works better than lambda functions

from	Globals				import *
from	Utils				import *
from	TimeStamp			import *

FONT_SIZES = [ 7,  8,  9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 
			  21, 22, 23, 24, 36, 48, 64, 72]
IMAGE_EXTENSIONS = ['.jpg','.png','.bmp']
HTML_EXTENSIONS = ['.htm', '.html', '.rtf']		# Add RTF??

def hexuuid():
	return uuid.uuid4().hex

def splitext(p):
	return os.path.splitext(p)[1].lower()

from	Globals		import *

class TextEdit(QTextEdit):
	'''
	Subclassed QTextEdit to handle drag and drop operations
	'''
	def setPath(self,path):	
		self.path = path
	def SetStatus(self,InsOvr,Caps):
		self.InsOvr = InsOvr
		self.Caps = Caps
	def keyPressEvent(self,e):
		if e.key() == Qt.Key_Insert:
			OVR = not self.overwriteMode() # False is Insert
			self.setOverwriteMode(OVR)
			self.InsOvr.setText("OVR" if OVR else "INS")
		elif e.key() == Qt.Key_CapsLock:
			self.Caps.setText("" if self.Caps.text() == "CAPS" else "CAPS")
		return super(TextEdit, self).keyPressEvent(e)
	def canInsertFromMimeData(self, source):
		if source.hasImage():
			return True
		else:
			return super(TextEdit, self).canInsertFromMimeData(source)
	def insertFromMimeData(self, source):
		'''
		Image file is being pasted or dragged/dropped onto document
		Change to LabNotebook directory
		'''
		cursor = self.textCursor()
		document = self.document()

		if source.hasUrls():
			for u in source.urls():
				file_ext = splitext(str(u.toLocalFile()))
				if u.isLocalFile() and file_ext in IMAGE_EXTENSIONS:
					image = QImage(u.toLocalFile())
					document.addResource(QTextDocument.ImageResource, u, image)
					cursor.insertImage(u.toLocalFile())
				else:
					# If we hit a non-image or non-local URL break the loop and fall out
					# to the super call & let Qt handle it
					break
			else:
				# If all were valid images, finish here.
				return
		elif source.hasImage():
			'''
			Image is begin pasted from the clipboard
			imageData is a QPixmap - need to convert to QImage
			Change to LabNotebook directory
			'''
			image = source.imageData()
			w = image.width()
			h = image.height()
			uuid = self.path + hexuuid() + ".PNG"
			image.save(uuid)
			#image = image.scaledToWidth(794,Qt.SmoothTransformation)
			document.addResource(QTextDocument.ImageResource, QUrl(uuid), source.imageData())
			cursor.insertImage(uuid)	# Path too!
			return
		super(TextEdit, self).insertFromMimeData(source)

class LabNotebook ( QDialog ):
	'''
	Main Dialog Handler for the LabNotebook
	The QTextEdit does most of the heacy lifting - handling all text
	formatting, cut/paste, etc.
	'''
	LabNotebookFile = None
	IsOpen = False
	
	def __init__(self, parent, title, labnotebookname, labnotebookdir ):
		super().__init__()
		self.parent = parent
		self.title = title
		self.path = labnotebookname
		self.dir = labnotebookdir
		self.setWindowTitle(title)
		self.initUI()
		#print(QFontDatabase().writingSystems())
	def initUI(self):
		self.resize(1024, 768)
		self.MainGrid = QGridLayout()
		self.MainGrid.setSpacing(2)
		self.editor = TextEdit()
		self.editor.setPath(self.dir + '/')
		#-- the default fonts for the editor
		self.monofont = QFont("FreeMono",12)
		self.font = QFont('Piboto Light', 12)
		self.editor.setFont(self.font)
		self.editor.setFontPointSize(12)
		self.editor.setAcceptRichText(True)
		self.editor.setReadOnly(False)
		self.editor.copyAvailable.connect(self.CopyAvailable)
		self.editor.undoAvailable.connect(self.UndoAvailable)
		self.editor.redoAvailable.connect(self.RedoAvailable)
		#int fontWidth = QFontMetrics(self.editor.currentCharFormat().font()).averageCharWidth();
		self.editor.setTabStopWidth(Globals.Preferences['editor']['tabstopsize']) #EditorTabStopSize)
		self.document = QTextDocument(self.editor)
		#self.editor.setDocument()
		self.document.setMetaInformation(QTextDocument.DocumentUrl,self.dir+'/')
		self.editor.setDocumentTitle(f"Lab Notebook: '{self.path}'")
		self.document.setDefaultFont(self.font)
		
		self.MainGrid.addWidget(self.editor,3,0,1,-1)
		self.MainGrid.setRowStretch(3,1000)
		
		self.MenuBar = QMenuBar()
		self.MainGrid.addWidget(self.MenuBar,0,0,1,-1)
		
		file_toolbar = QToolBar("File")
		file_toolbar.setIconSize(QSize(18, 18))
		self.MainGrid.addWidget(file_toolbar,1,0)
		file_menu = self.MenuBar.addMenu("&File")
		
		self.Save = SetupAction(self,"Assets/Editor/disk.png",
			'Save',"Save current page",self.file_save,file_menu,file_toolbar)
		file_menu.addSeparator()
		SetupAction(self,"Assets/Editor/printer.png",
			'Print...',"Print current page",self.file_print,file_menu,file_toolbar,shortcut="Ctrl+P")
		file_menu.addSeparator()
		SetupAction(self,None,'Preferences...',"Lab Notebook preferences",self.PrefsClicked,
			file_menu)
		file_menu.addSeparator()
		SetupAction(self,None,
			'Close',"Close Lab Notebook",self.close,file_menu,None,shortcut="Ctrl+X")
		file_menu.aboutToShow.connect(partial(self.FilePopupShowing,file_menu))
		
		edit_toolbar = QToolBar("Edit")
		edit_toolbar.setIconSize(QSize(18, 18))
		self.MainGrid.addWidget(edit_toolbar,1,1)
		edit_menu = self.MenuBar.addMenu("&Edit")

		self.undoAction = SetupAction(self,"Assets/Editor/arrow-curve-180-left.png",
			'Undo',"Undo last change",self.editor.undo,edit_menu,edit_toolbar,shortcut="Ctrl+Z")
		self.redoAction = SetupAction(self,"Assets/Editor/arrow-curve.png",
			'Redo',"Redo last change",self.editor.redo,edit_menu,edit_toolbar,shortcut="Ctrl+Y")
		edit_menu.addSeparator()
		SetupAction(self,'Assets/Editor/scissors.png',
			'Cut',"Cut selected text",self.editor.cut,edit_menu,edit_toolbar,shortcut="Ctrl+X")
		self.copyAction = SetupAction(self,"Assets/Editor/document-copy.png",
			'Copy',"Copy selected text",self.editor.copy,edit_menu,edit_toolbar,shortcut="Ctrl+C")
		self.pasteAction = SetupAction(self,"Assets/Editor/clipboard-paste-document-text.png",
			'Paste',"Paste from clipboard",self.PasteStuff,edit_menu,edit_toolbar,shortcut="Ctrl+V")
		edit_menu.addSeparator()
		SetupAction(self,"Assets/Editor/selection-input.png",
			'Select all',"Select all text",self.editor.selectAll,edit_menu,edit_toolbar,shortcut="Ctrl+A")
		edit_menu.addSeparator()
		SetupAction(self,None,
			'Insert Measurement setup',"Insert Current Measurement setup",self.InsertMeasurement,edit_menu,None,shortcut="Ctrl+M")		
		edit_menu.addSeparator()
		insert_date_menu = edit_menu.addMenu("Insert Date")
		# Setup dictionary of Date type keys with their values
		self.DateFormats = {
				'Full: Fri 27 Mar 2020 11:01:23 PM' : '%c', 
				'dd.mm.yyyy' : '%d.%m.%Y', 'mm.dd.yyyy' : '%m.%d.%Y', 
				'dd/mm/yyyy' : '%d/%m/%Y', 'mm/dd/yyyy' : '%m/%d/%Y', 
				'mm/dd/yyyy hh:mm:ss AM/PM' : '%m/%d/%Y %H:%M:%S %p',
				'dd/mm/yyyy hh:mm:ss AM/PM' : '%d/%m/%Y %H:%M:%S %p',
				'Use Custom' : '',
			}
		for (date, val) in self.DateFormats.items():
			SetupAction(self,None,date,"Insert date",partial(self.InsertDate,val),
				insert_date_menu,None,shortcut=None)
		insert_date_menu.addSeparator()
		SetupAction(self,None,'Edit Custom Date',"Edit Custom date",self.EditCustomDate,
				insert_date_menu,None,shortcut=None)

		search_menu = self.MenuBar.addMenu("&Search")
		
		view_menu = self.MenuBar.addMenu("&View")
		self.OnTop = SetupAction(self,None,
			'Always on top',"Keep notebook always the topmost window",
			self.toggleOnTop,view_menu,None,checkable=True,checked=False)

		format_toolbar = QToolBar("Format")
		format_toolbar.setIconSize(QSize(18, 18))
		self.MainGrid.addWidget(format_toolbar,1,2)
		format_menu = self.MenuBar.addMenu("&Format")

		# We need references to these actions/settings to update as selection changes, so attach to self.
		self.fonts = QFontComboBox()
		self.fonts.setWritingSystem(QFontDatabase.Latin)
		self.fonts.setStyleSheet("combobox-popup: 0;")
		self.fonts.setFontFilters(QFontComboBox.ScalableFonts | QFontComboBox.ProportionalFonts | QFontComboBox.MonospacedFonts)
		self.fonts.currentFontChanged.connect(self.editor.setCurrentFont)
		self.fonts.setStatusTip("Available fonts")
		self.fonts.setToolTip("Fonts")
		format_toolbar.addWidget(self.fonts)

		self.fontsize = QComboBox()
		self.fontsize.addItems([str(s) for s in FONT_SIZES])
		self.fontsize.setStatusTip("Available font sizes")
		self.fontsize.setToolTip("Font sizes")
		self.fontsize.setStyleSheet("combobox-popup: 0;")

		# Connect to the signal producing the text of the current selection. Convert the string to float
		# and set as the pointsize. We could also use the index + retrieve from FONT_SIZES.
		self.fontsize.currentIndexChanged[str].connect(lambda s : self.SetFontPointSize(s))
		format_toolbar.addWidget(self.fontsize)

		self.bold_action = SetupAction(self,"Assets/Editor/edit-bold.png",
			'Bold',"Bold",lambda x: self.editor.setFontWeight(QFont.Bold if x else QFont.Normal),
			format_menu,format_toolbar,shortcut=QKeySequence.Bold,checkable=True)
		self.italic_action = SetupAction(self,"Assets/Editor/edit-italic.png",
			'Italic',"Italic",self.editor.setFontItalic,
			format_menu,format_toolbar,shortcut=QKeySequence.Italic,checkable=True)
		self.underline_action = SetupAction(self,"Assets/Editor/edit-underline.png",
			'Underline',"Underline",self.editor.setFontUnderline,
			format_menu,format_toolbar,shortcut=QKeySequence.Underline,checkable=True)
		format_menu.addSeparator()
		self.alignl_action = SetupAction(self,"Assets/Editor/edit-alignment.png",
			'Align left',"Align text left",lambda: self.editor.setAlignment(Qt.AlignLeft),
			format_menu,format_toolbar,shortcut=None,checkable=True)
		self.alignc_action = SetupAction(self,"Assets/Editor/edit-alignment-center.png",
			'Align center',"Align text center",lambda: self.editor.setAlignment(Qt.AlignCenter),
			format_menu,format_toolbar,shortcut=None,checkable=True)
		self.alignr_action = SetupAction(self,"Assets/Editor/edit-alignment-right.png",
			'Align right',"Align text right",lambda: self.editor.setAlignment(Qt.AlignRight),
			format_menu,format_toolbar,shortcut=None,checkable=True)
		self.alignj_action = SetupAction(self,"Assets/Editor/edit-alignment-justify.png",
			'Justify',"Justify text",lambda: self.editor.setAlignment(Qt.AlignJustify),
			format_menu,format_toolbar,shortcut=None,checkable=True)
		format_menu.addSeparator()
		SetupAction(self,None,'Set Tab Stops',"Set Tab Stops",self.SetTabStops,
			format_menu,None,shortcut=None,checkable=False)
		SetupAction(self,None,'Select Font',"Select Font",self.SetFont,
			format_menu,None,shortcut=None,checkable=False)
		
		help_menu = self.MenuBar.addMenu("&Help")
		SetupAction(self,None,'Lab Notebook help...',"Display Lab Notebook help in a webpage",self.ShowKeyBindings,
			help_menu,None,shortcut=None,checkable=False)

		format_group = QActionGroup(self)
		format_group.setExclusive(True)
		format_group.addAction(self.alignl_action)
		format_group.addAction(self.alignc_action)
		format_group.addAction(self.alignr_action)
		format_group.addAction(self.alignj_action)

		format_menu.addSeparator()

		# A list of all format-related widgets/actions, so we can disable/enable signals when updating.
		self._format_actions = [
			self.fonts,
			self.fontsize,
			self.bold_action,
			self.italic_action,
			self.underline_action,
			# We don't need to disable signals for alignment, as they are paragraph-wide.
		]
		
		self.MainGrid.addWidget(QWidget(),1,6)
		self.MainGrid.setColumnStretch(6,1000)

		self.update_format()

		self.StatusBar = QStatusBar();
		self.StatusBar.setStyleSheet("QStatusBar{background:rgba(0,0,0,16);color:black;}")
		self.StatusBar.messageChanged.connect(self.StatusChanged)
		self.StatusBar.showMessage('File read...',3000)
		self.CursorPos = QLabel("Para: 100 Col: 100")
		self.CursorPos.setMinimumSize(self.CursorPos.sizeHint())
		self.CursorPos.setAlignment(Qt.AlignCenter)
		self.StatusBar.addPermanentWidget(self.CursorPos)
		self.InsertOverwrite = QLabel("INS")
		self.InsertOverwrite.setMinimumSize(self.InsertOverwrite.sizeHint())
		self.InsertOverwrite.setAlignment(Qt.AlignCenter)
		self.StatusBar.addPermanentWidget(self.InsertOverwrite)
		self.Caps = QLabel("   ")
		self.Caps.setMinimumSize(self.Caps.sizeHint())
		self.Caps.setAlignment(Qt.AlignCenter)
		self.StatusBar.addPermanentWidget(self.Caps)
		self.Saving = QLabel(" Saving ")
		self.Saving.setMinimumSize(self.Saving.sizeHint())
		self.Saving.setAlignment(Qt.AlignCenter)
		self.Saving.setText("")
		self.StatusBar.addPermanentWidget(self.Saving)
		self.editor.SetStatus(self.InsertOverwrite,self.Caps)
		self.MainGrid.addWidget(self.StatusBar,100,0,1,-1)
		
		self.editor.cursorPositionChanged.connect(self.CursorChanged)
		self.setLayout(self.MainGrid)

		self.editor.document().setBaseUrl(QUrl(self.dir + "/"))
		try:
			with open(self.path, 'r') as f:
				text = f.read()
		except Exception as e:
			self.dialog_critical(str(e))
			print(e)
		else:
			self.editor.setText(text)
			
		self.CloseNotebook = False
		self.BackgroundSave() 	# Loop saving the lab notebook
	'''
	Write the filename and created date here followed by the description
	'''
	def Init(self,initText):
		self.InsertText(initText,None,self.monofont)
	'''
	Function to insert text at the current cursor position
	'''
	def InsertText(self,text,cur=None,font=None):
		if font is not None:
			fmt = QTextCharFormat()
			fmt.setFont(font)
		else: fmt = None
		cursor = cur if cur else self.editor.textCursor()
		cursor.insertText(text,fmt)
		# if font is not None:	cursor.insertText(text,fmt)
		# else:					cursor.insertText(text)
		if font is not None:
			fmt.setFont(self.font,12)
			cursor.insertText(" ",fmt)
	'''
	Meunus are showing
	'''
	def FilePopupShowing(self,menu):
		self.Save.setEnabled(self.editor.document().isModified())
	def InsertMeasurement(self,cursor=None):
		'''
		Insert how the current measurement is setup... Channels, Gain, SPS, etc
		'''
		self.InsertText(
			"------------------------ Measurement Setup ---------------------\n"
			"                   ASSIGNED MEASUREMENT CHANNELS:\n",cursor,self.monofont)
		for i in Globals.CurrentPlots:
			# TODO: Add from to setups
			self.InsertText(
				f"\tChannel {i+1} '{Globals.PlotInfo['plot']['name'][i]}'\t\t(IN+ TBD IN- TBD) Gain: "
				f"{Globals.ChannelGains[i]}\n",cursor,self.monofont)
		self.InsertText("----------------------------------------------------------------\n",cursor,self.monofont)
	def PrefsClicked(self,val):
		LabNotebookPrefs().exec_()
	def InsertDate(self, dateFmt):
		fmt = dateFmt if len(dateFmt) > 0 else Globals.EditorCustomDateFormat
		self.InsertText(datetime.datetime.now().strftime(fmt))
	def EditCustomDate(self):
		dlg = TimeStampDialog(self,"Set Editor Custom Date format",Globals.EditorCustomDateFormat)
		dlg.exec_()
		Globals.EditorCustomDateFormat = dlg.CurrentTimeStamp
	def ReplaceAll(self,old,new):
		self.editor.textCursor().beginEditBlock()
		doc = self.editor.document()
		cursor = QTextCursor(doc)
		while True:
			cursor = doc.find(old, cursor, QTextDocument.FindCaseSensitively | QTextDocument.FindWholeWords)
			if cursor.isNull():
				break
			cursor.insertText(new)
		self.editor.textCursor().endEditBlock()
	def toggleOnTop(self):
		if self.OnTop.isChecked():
			self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
		else: self.setWindowFlags(self.windowFlags() & ~Qt.WindowStaysOnTopHint)
		QTimer.singleShot(10,self.show)	# Seems to need this to reset itself
	def SetFontPointSize(self,s):
		'''
		This could fail if there is an embedded image or some other non-font
		entity.
		'''
		try:	self.editor.setFontPointSize(float(s))
		except Exception as e: pass
	def SetTabStops(self,status):
		text, ok = QInputDialog().getInt(self, "Tab Stops",
			"Set Tab Stops (in Pixels)",value=Globals.Preferences['editor']['tabstopsize'], #Globals.EditorTabStopSize,
			min=10,max=100,step=1)
		if ok and text:
			Globals.Preferences['editor']['tabstopsize'] = int(text) #Globals.EditorTabStopSize = int(text)
			self.editor.setTabStopWidth(Globals.EditorTabStopSize)
	def dialog_critical(self, s):
		dlg = QMessageBox(self)
		dlg.setText(s)
		dlg.setIcon(QMessageBox.Critical)
		dlg.show()
	def CursorChanged(self):
		'''
		Here is where we can update other information such as the font
		under the cursor, it's size, and other items
		'''
		y = self.editor.textCursor().blockNumber() + 1
		x = self.editor.textCursor().columnNumber() + 1
		self.CursorPos.setText("Para: %d Col: %d" % (y,x))
		i = int(self.editor.fontPointSize())
		self.fontsize.setCurrentIndex(self.fontsize.findText(str(i)))
		self.underline_action.setChecked(self.editor.fontUnderline())
		self.italic_action.setChecked(self.editor.fontItalic())
		self.bold_action.setChecked(self.editor.fontWeight() == QFont.Bold)
		f = self.editor.fontFamily()
		self.fonts.setCurrentIndex(self.fonts.findText(f))
		self.alignl_action.setChecked(self.editor.alignment() == Qt.AlignLeft)
		self.alignc_action.setChecked(self.editor.alignment() == Qt.AlignCenter)
		self.alignr_action.setChecked(self.editor.alignment() == Qt.AlignRight)
		self.alignj_action.setChecked(self.editor.alignment() == Qt.AlignJustify)
	def CopyAvailable(self,yes):
		self.copyAction.setEnabled(yes)
	def UndoAvailable(self,yes):
		self.undoAction.setEnabled(yes)
	def RedoAvailable(self,yes):
		self.redoAction.setEnabled(yes)
	def file_save(self):
		self.Saving.setStyleSheet("QLabel {background:LightGreen;}")
		self.Saving.setText("Saving")
		if self.path is None: return
		text = self.editor.toHtml()
		try:
			with open(self.path, 'w') as f:
				f.write(text)
			self.editor.document().setModified(False)
			QTimer.singleShot(500,self.SaveCompleted)
		except Exception as e:
			self.dialog_critical(str(e))
	def SaveCompleted(self):
		self.Saving.setStyleSheet("QLabel {background:Transparent;}")
		self.Saving.setText("")
	def BackgroundSave(self):
		self.file_save()  # Globals.EditorSaveFileRate
		QTimer.singleShot(Globals.Preferences['editor']['savefilerate'] * 1000,self.BackgroundSave)
	def file_print(self):
		dlg = QPrintDialog()
		if dlg.exec_():	self.editor.print_(dlg.printer())
	def PasteStuff(self):
		self.editor.paste()
	def SetFont(self):
		font, ok = QFontDialog.getFont()
		if ok: self.editor.setFont(font) # Global change...
	def ShowKeyBindings(self):
		WebHelp('Lab Notebook.html')
	def block_signals(self, objects, b):
		for o in objects: o.blockSignals(b)
	def update_format(self):
		"""
		Update the font format toolbar/actions when a new text selection is made. This is neccessary to keep
		toolbars/etc. in sync with the current edit state.
		"""
		# Disable signals for all format widgets, so changing values here does not trigger further formatting.
		self.block_signals(self._format_actions, True)

		self.fonts.setCurrentFont(self.editor.currentFont())
		# Nasty, but we get the font-size as a float but want it was an int
		self.fontsize.setCurrentText(str(int(self.editor.fontPointSize())))

		self.italic_action.setChecked(self.editor.fontItalic())
		self.underline_action.setChecked(self.editor.fontUnderline())
		self.bold_action.setChecked(self.editor.fontWeight() == QFont.Bold)

		self.alignl_action.setChecked(self.editor.alignment() == Qt.AlignLeft)
		self.alignc_action.setChecked(self.editor.alignment() == Qt.AlignCenter)
		self.alignr_action.setChecked(self.editor.alignment() == Qt.AlignRight)
		self.alignj_action.setChecked(self.editor.alignment() == Qt.AlignJustify)

		self.block_signals(self._format_actions, False)
	def PlotStatus(self,msg,addMeasSetup = False):
		# Need to figure out how to save current cursor position, move to
		# the end. If not on column 0 then add a newline, then write the
		# msg, then return to the last cursor position
		newCursor = QTextCursor(self.editor.document())
		newCursor.movePosition(QTextCursor.End)
		newCursor.insertText(msg)
		if addMeasSetup: self.InsertMeasurement(newCursor)
	def PlotStatusHtml(self,html):
		# Insert HTML content (e.g. bold label) at the end of the notebook.
		# html: HTML-formatted string to append (caller must escape user data).
		newCursor = QTextCursor(self.editor.document())
		newCursor.movePosition(QTextCursor.End)
		newCursor.insertHtml(html)
	def StatusChanged(self,text):
		'''
		Handle status messages. If Error or Warning found, then change 
		background and text color.
		Also, remove any html/rtf(?) formatting tags <b> </b> <u> </u>
		'''
		if not text:	# Clearing the status message
			self.StatusBar.setStyleSheet("QStatusBar{background:rgba(0,0,0,16);color:black;}")
		else:			# Check for Error, Warning, etc. change color
			s = text
			s = s.replace("<b>","")
			s = s.replace("</b>","")
			s = s.replace("<u>","")
			s = s.replace("</u>","")
			if not s == text:
				self.StatusBar.showMessage(s)
			if 'Error' in s:
				self.StatusBar.setStyleSheet("QStatusBar{background:rgba(255,0,0,128);color:black;}")
			elif 'Warning' in s:
				self.StatusBar.setStyleSheet("QStatusBar{background:rgba(0,0,64,128);color:white;}")
	def CloseLabNotebook(self):
		self.file_save()
		self.CloseNotebook = True
		self.close()
	def closeEvent(self, event):
		if self.CloseNotebook:
			event.accept()
		else:
			self.hide()
			event.ignore()

class LabNotebookPrefs ( QDialog ):
	def __init__(self):
		QDialog.__init__(self,flags=Qt.Dialog)
		self.setWindowTitle("Lab Notebook preferences")
		self.resize(300,400)
		maingrid = QGridLayout(self)

		gb = QGroupBox("General options")
		layout = QFormLayout()
		grid = QHBoxLayout()						# Globals.EditorSaveFileRate
		s = SetupSpinBox(minval=5,maxval=30,val=Globals.Preferences['editor']['savefilerate'],
			callback=self.AutoSaveRateChanged,helptext="Adjust the rate at which the Lab Notebook is saved in seconds")
		grid.addWidget(s)
		grid.addWidget(QLabel("seconds"))
		layout.addRow(QLabel("Auto save rate:"),grid)
		gb.setLayout(layout)
		maingrid.addWidget(gb,1,0,1,-1)

		maingrid.addWidget(QWidget(),2,0)
		maingrid.setRowStretch(2,1000)

		bbox = QDialogButtonBox(QDialogButtonBox.Ok)
		bbox.accepted.connect(self.accept)
		maingrid.addWidget(bbox,3,0)
	def AutoSaveRateChanged(self,val):
		#Globals.EditorSaveFileRate = val
		Globals.Preferences['editor']['savefilerate'] = val
