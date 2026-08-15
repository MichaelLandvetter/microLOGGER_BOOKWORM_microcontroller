#!/usr/bin/env python
# -*- coding: utf-8 -*-
'''
Utils.py - a data logging application written in Python3 and PyQt5
  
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

Line 552,  #Changed to int value

'''
import	os
import	math
import	subprocess
from	functools import partial		# works better than lambda functions
import	webbrowser

from	PyQt5.QtCore		import *
from	PyQt5.QtGui			import *
from	PyQt5.QtWidgets		import *

from	Globals				import *

def CopyTextToClipboard(text):
	try:
		cb = QApplication.clipboard()
		cb.clear(mode=cb.Clipboard )
		cb.setText(text, mode=cb.Clipboard)
		return True
	except Exception as ex:
		QMessageBox.critical(None,f"Clipboard Error",
			f"<p><span style='color: red'>Unexpected error using the clipboard.</span></p><p>{ex}</p>")	
		return False

def AddResetIcon(bbox):
    rst = bbox.button(QDialogButtonBox.Reset)
    rst.setIcon(QIcon("Assets/reset1.png"))  
    
def AddHelpIcon(bbox):
    hlp = bbox.button(QDialogButtonBox.Help)
    hlp.setIcon(QIcon("Assets/help.png"))

def TimeStamp(key):
	ts = Globals.Preferences['default'][key]
	#-----Change & to %
	return ts.replace('&','%')

'''
----- Generic dialog for displaying HTML files to the user -----
'''
class HTMLHelpTextDialog ( QDialog ):

	def __init__(self, title, htmlfilepath, size=None ):
		QDialog.__init__(self,flags=Qt.Dialog)
		mainGrid = QGridLayout(self)
		if size is None: self.resize(500, 600)
		else: self.resize(size[0], size[1])
		self.setWindowTitle(title)	
		text = QTextEdit()
		text.setAcceptRichText(True)
		text.setReadOnly(True)
		try:
			with open(htmlfilepath) as f: text.setText(f.read())
		except IOError:
			text.append(f"\n\n\n\t\tError reading file {htmlfilepath}")
		mainGrid.addWidget(text)

		bbox = QDialogButtonBox(QDialogButtonBox.Ok)
		bbox.accepted.connect(self.accept)
		mainGrid.addWidget(bbox,11,0)
'''       
---------------------- Some utility functions --------------------------
'''
def SetGeometry(self):
	self.app.setStyle(QStyleFactory.create(Globals.Preferences['default']['theme']))
	geo = Globals.Preferences['window']['geometry']
	if geo is not None:
		# WOW - this is a subtle fix --- 'latin1' ????
		self.restoreGeometry(geo.encode('latin1'))
	state = Globals.Preferences['window']['state']
	if state is not None:
		self.restoreState(state.encode('latin1'))

def WebHelp(page):
	path = os.path.dirname(os.path.abspath(__file__)) + '/Help/' + page
	url = 'file://' + path
	try:
		subprocess.Popen(['xdg-open', url], start_new_session=True)
	except Exception:
		try:
			webbrowser.open_new_tab(url)
		except Exception as e:
			print(f"Error opening help file: {e}")
	
def caseinsensitive_sort(stringList):
	"""case-insensitive string comparison sort
	doesn't do locale-specific compare
	though that would be a nice addition
	usage: stringList = caseinsensitive_sort(stringList)"""

	tupleList = [(x.lower(), x) for x in stringList]
	tupleList.sort()
	return [x[1] for x in tupleList]
	
def GetImageSize(sizeString):
    '''
    Parse a string of the form 'VGA: (640x480)' and return a tuple of
    ( width, height )
    '''
    s = sizeString                  # 'VGA: (640x480)'
    s = s.split('(')[1]             # '640x480)'
    s = s.split(')')[0]             # '640x480'
    #s = s.split('x')                # ['640','480'] 
    #return (int(s[0]),int(s[1]))    # (640, 480)
    return (map(int,s.split('x')))

def debugWidgetsInUse():
	# Function to allow to see what widgets are currently existing/in use from Qt
	# This can be used to help to detect if there are any "leaks"

	allWidgets = QtWidgets.QApplication.allWidgets()
	errfunctions.uiLogger.debug("Existing widgets: {}".format(len(allWidgets)))

	allDialogs = [w for w in allWidgets if isinstance(w, QtWidgets.QDialog)]
	for dlg in allDialogs:
		errfunctions.uiLogger.debug("Existing dialog: {} ({}) ({})".format(
			str(type(dlg)), dlg.windowTitle(), "visible" if dlg.isVisible() else "invisible"))

	allOrphans = [
		w for w in allWidgets
		if w.parent() is None
		and not isinstance(w, QtWidgets.QDesktopWidget)
		and not isinstance(w, QtWidgets.QMainWindow)
	]
	for w in allOrphans:
		text = w.objectName()
		if text == "":
			if hasattr(w, "text"):
				text = w.text()
		descendants = [
			descendant for descendant in allWidgets
			if descendant != w and w.isAncestorOf(descendant)
		]
		errfunctions.uiLogger.debug("Orphan widget: {} ({}) ({} descendant(s))".format(
			str(type(w)), text, len(descendants)))

def GroupBoxChecked(gb):
	HideAllOnPage(gb,not gb.isChecked())
	QTimer.singleShot(100,UpdatePreview)
def UpdatePreview():
	Globals.Camera.preview.window = Globals.Viewer.PreviewRect()
def DisableAllOnPage(startWidgetList,Disable):
	for widget in startWidgetList:
		for child in widget.findChildren(QWidget):
			child.setEnabled(not Disable)

def HideAllOnPage(startWidget,Hide):
	for child in startWidget.findChildren(QWidget):
		# If child is already hidden must keep hidden. How to do thie?
		# Need an extra param for the child.....
		# Case where the parent of this child is a frame too
		if type(child.parent()) in [QFrame, SetupFrame]: continue
		if Hide:
			try: child.hidden = not child.isVisible()
			except: pass
			child.hide()
		else: 
			try: 
				if not child.hidden: child.show()
			except: child.show()

def ChangeCheckboxOnGroupBoxes(AddCheck):
	for child in Globals.App.findChildren(QWidget):
		if type(child) == SetupGroupBox:
			child.setCheckable(AddCheck)
			QTimer.singleShot(100,UpdatePreview)

def SetLabelNumberStyle(label,value):
	if value < 0:
		label.setStyleSheet("QLabel {color:Red;}")
	elif value > 0:
		label.setStyleSheet("QLabel {color:Blue;}")
	else:
		label.setStyleSheet("QLabel {color:Black;}")

def SetPermanantWidget(window,text=None,icon=None):
	l = QLabel("" if text is None else text)
	if text is not None:
		l.setMinimumSize(l.sizeHint());
	else:
		l.setPixmap(QPixmap(icon))
		l.setMinimumSize(20,20)
	l.setAlignment(Qt.AlignCenter);
	window.statusBar().insertPermanentWidget(0,l)
	return l

def SetupAction(self,icon,text,tip,command,menu,toolbar=None,shortcut=None,
				checkable=False,checked=False,icontext=None):
	'''
	Create QAction for menu and optional toolbar
	'''
	a = QAction(text, self)
	if icon is not None: 
		a.setIcon(QIcon(icon))
		if icontext != None: a.setIconText(icontext)
	a.setStatusTip(tip)
	a.setToolTip(tip)
	if shortcut is not None:  a.setShortcut(shortcut)
	if checkable == True: 
		a.setCheckable(True)
		a.setChecked(checked)
	if command is not None: a.triggered.connect(command)
	menu.addAction(a)
	if toolbar is not None: toolbar.addAction(a)
	return a
'''
--------------- Base class for pages added to QTabWidget----------------
'''
class BasePage ( QWidget ):
	def __init__(self,parent=None,camera=None,initialGB=True,initialstretch=True):
		super().__init__()
		self.parent = parent
		self.camera = camera
		self.MainGrid = QGridLayout()
		if initialstretch: self.MainGrid.setRowStretch(10,1000)
		self.initialGB = initialGB
		self.gb = QGroupBox("")	
		self.grid = QGridLayout()
		self.initUI()
	def initUI(self): pass	# Override this!
	def Finish(self):
		self.gb.setLayout(self.grid)
		if self.initialGB: self.MainGrid.addWidget(self.gb)
		self.setLayout(self.MainGrid)
		self.InitControls(True)
	def InitControls(FirstTime): pass # Override this!!
'''
------------- Base class for all widgets I'm subclassing----------------
'''
class MyBaseObject(QWidget):
	def __init__(self,helptext=None,text=None,callback=None,grid=None,
				 row=0,col=0,height=None,width=None,readonly=False,font=None):
		super().__init__()
		self.hidden = False		# added for Hiding controls
		if text is not None:
			self.setText(text)
		if helptext is not None:
			if type(helptext) is int:
				pass
				# self.setToolTip(ToolTip.GetTooltipText(helptext))
				# self.setStatusTip(ToolTip.GetShowMessageText(helptext))
			else:
				self.setStatusTip(helptext)
				self.setToolTip(helptext)
		if grid is not None:
			if row is None:
				if width is None: grid.addWidget(self)
				else: grid.addWidget(self,stretch=width)
			else:
				if height is None:
					grid.addWidget(self,row,col)
				else:
					grid.addWidget(self,row,col,height,width)
		if font:
			try: 	self.setFont(font)
			except: pass
		if readonly:
			try: 	self.setReadOnly(readonly)
			except: pass
'''
----------------- Added functionality to QLineEdit ---------------------
'''
class SetupNumberEdit(QLineEdit,MyBaseObject):
	'''
	Add ability to range check the float value of the entered text against
	a minval and a maxval. Not using QValidator because I don't understand it
	If out of range, set background and text color
	If there is an error, the number value returned is None
	
	TODO:  Need a QStatusBar subclass that contains an error stack. It
	shows the most recent error - and doesn't clear the error untill ALL
	errors have been removed from the stack, at which point normal status
	messages can be displayed.
	'''
	def __init__(self,number=0,callback=None,errcallback=None,
					helptext="",grid=None,row=0,col=0,width=None,height=None,
					style=None,minval=-math.inf,maxval=math.inf):
		super().__init__(helptext=helptext,text=str(number),grid=grid,
						 row=row,col=col,width=width,height=height)
		self.textEdited.connect(self.CheckEntry)
		self.callback = callback
		self.errcallback = errcallback
		if style is not None:
			self.setStyleSheet(f"QLineEdit {{{style}}}")
		self.minVal = minval
		self.maxVal = maxval
		self.value = None
		self.ValOK = False
		self.errText = ""
	def setText(self,text):
		super().setText(text)
		try: 
			self.Validate()
		except: 
			pass
	def CheckEntry(self,val):
		self.Validate()
		if self.callback is not None:
			self.callback(val)
	def Validate(self):
		'''
		Replaces QValidator since I really don't want to deal with it...
		'''
		self.error = False
		style = "color:black; background-color : transparent"
		self.value = None
		self.errText = ""
		try:
			self.value = float(self.text())
			if self.value < self.minVal or self.value > self.maxVal:
				raise ValueError(f"Value out of range: {self.minVal:0.3f} \u2264 {self.value:0.3f} \u2264 {self.maxVal:0.3f}")
		except (ValueError) as err:
			style = "color:White; background-color : Red"
			self.value = None
			self.error = True
			self.errText = err
			if self.errcallback is not None:
				self.errcallback(err)
		self.setStyleSheet(f"QLineEdit {{{style}}}")
		return not self.error
	def SetNormalStyle(self, normal):
		self.setStyleSheet("QLineEdit {color:White; background-color : Red}"  if normal \
			else "QLineEdit {color:black; background-color : transparent}")
	@property
	def Error ( self ): return self.error
	@property
	def ErrorText ( self ): return self.errText
	@property
	def Value ( self ):
		self.Validate()	
		if self.value is None: return None
		return float(self.value) # Could be None on an error
	@property
	def MinVal ( self ): return self.minVal
	@MinVal.setter
	def MinVal ( self, val ): 	# can send None or -math.inf
		self.minVal = val if val is not None else -math.inf
	@property
	def MaxVal ( self ): return self.maxVal
	@MaxVal.setter
	def MaxVal ( self, val ):	# can send None or math.inf
		self.maxVal = val if val is not None else math.inf

class HorzLine(QFrame):
	def __init__(self,grid=None,row=0,col=0):
		super().__init__()
		self.setFrameShape(QFrame.HLine)
		self.setStyleSheet("QFrame {color:Lightgray;}")
		if grid is not None: grid.addWidget(self,row,col,1,-1)

class SetupQuickAdj1(MyBaseObject):
	'''
	Create a label name, a label value, and a slider. The label value will
	be updated by the slider change, then the callback procedure is
	called
	'''
	def __init__(self, name=None,minval=0,maxval=100,val=50,
				 callback=None,helptext="",grid=None,row=0,col=0,height=1,width=1,labelloc='L'):
		super().__init__()
		self.callback = callback
		inc = 0
		if name is not None:
			grid.addWidget(QLabel(name),row,col)
			inc = 1
		lpos = inc
		cpos = inc + 1
		if labelloc == 'R':
			lpos = inc + width	# account for sizing the slider
			cpos = inc
		self.label = SetupLabel("","-100",Qt.AlignCenter,"Current programmed value",
			"QLabel {color:Blue;}",grid,row,col+lpos)
		self.slider = SetupSlider(minval=minval,maxval=maxval,val=val,
			callback=self.SliderChanged,
			helptext=helptext,
			grid=grid,row=row,col=col+cpos,height=height,width=width)
		self.UpdateLabel(val)
	def UpdateLabel(self,val):
		self.label.setText(str(val))
		SetLabelNumberStyle(self.label,val)	
	def SliderChanged(self,val):
		self.UpdateLabel(val)
		if self.callback is not None: 
			self.callback(val)
	def UpdateSelf(self,value=None,DoCallBack=True):
		if value is None: val = self.slider.value()
		else:
			self.slider.setValue(value) 
			val = value
		self.UpdateLabel(val)
		if DoCallBack and self.callback is not None: self.callback(val)
	@property
	def Value(self): return self.slider.value()
	@Value.setter
	def Value(self,val):
		self.slider.setValue(val)
		self.UpdateLabel(val)
		
class DateAndTimeEdit:
	'''
	A single class that create both a QDateEdit and a QTimeEdit
	'''
	def __init__(self,dt=None,callback=None,datehelptext=None,
				timehelptext=None,grid=None,row=0,col=0):
		super().__init__()
		if dt is None:
			dt = QDateTime.currentDateTime()
		self.dateEdit = DateEdit(date=dt.date(),callback=callback,helptext=datehelptext,
			grid=grid,row=row,col=col)
		self.timeEdit = TimeEdit(time=dt.time(),callback=callback,helptext=timehelptext,
			grid=grid,row=row,col=col+1)
	@property
	def date(self): return self.dateEdit.date()
	@date.setter
	def date(self,d): self.dateEdit.setDate(d)
	@property
	def time(self): return self.timeEdit.time()
	@time.setter
	def time(self,t): self.timeEdit.setTime(t)
	@property
	def datetime(self):
		dt = QDateTime()
		dt.setDate(self.dateEdit.date())
		dt.setTime(self.timeEdit.time())
		return dt
	@datetime.setter
	def datetime(self,dt): 
		self.dateEdit.setDate(dt.date())
		self.timeEdit.setTime(dt.time())
	@property
	def toISOString(self): return self.datetime.toString('yyyy-MM-ddTHH:mm:ss')
	def setEnabled(self,en):
		self.dateEdit.setEnabled(en)
		self.timeEdit.setEnabled(en)

class SetupGroupBox(QGroupBox):
	def __init__(self,name=""):
		super().__init__(name)
		self.setCheckable(Globals.ShowGBCheckbox)
		self.clicked.connect(partial(GroupBoxChecked,self))

class SetupFrame(QFrame,MyBaseObject):
	def __init__(self):
		super().__init__()

class SetupLabelCombo(MyBaseObject):
	def __init__(self,label="",labelalign=None,items=[],
			callback=None,helptext="",grid=None,row=0,col=0,height=1,width=1):
		super().__init__()
		self.label = SetupLabel(name=label,align=labelalign,grid=grid,row=row,col=col)
		self.combo = SetupCombo(items=items,callback=callback,helptext=helptext,
			grid=grid,row=row,col=col+1,height=height,width=width)
		self.label.setBuddy(self.combo)
	
class SetupLabelEdit(MyBaseObject):
	def __init__(self,label="",labelalign=None,align=None,text="",callback=None,helptext="",
			grid=None,row=0,col=0,width=None,height=None,style=None,
			numbers=False,minval=0.0,maxval=0.0,statusbar=None):
		super().__init__()
		self.label = SetupLabel(name=label,align=labelalign,grid=grid,row=row,col=col)
		self.edit = SetupLineEdit(text=text,callback=callback,helptext=helptext,
			grid=grid,row=row,col=col+1,width=width,height=height,style=style,
			numbers=numbers,minval=minval,maxval=maxval,statusbar=statusbar)
		self.label.setBuddy(self.edit)

class SetupLabel(QLabel,MyBaseObject):
	def __init__(self,name="",fixedWidth=None,align=None,helptext="",style=None,
				grid=None,row=0,col=0,height=None,width=None,fontname=None,fontsize=12):
		super().__init__(helptext=helptext,text=name,grid=grid,
						 row=row,col=col,width=width,height=height)
		if fontname is not None: self.setFont(QFont(fontname,fontsize))
		if fixedWidth is not None:
			self.setFixedWidth(self.fontMetrics().boundingRect(fixedWidth).width())
		if align is not None: self.setAlignment(align)
		if style is not None: self.setStyleSheet(style)

class DateTimeEdit(QDateTimeEdit,MyBaseObject):
	def __init__(self,datetime=None,callback=None,helptext=None,
				grid=None,row=0,col=0,height=1,width=1):
		super().__init__(helptext=helptext,grid=grid,
						 row=row,col=col,width=width,height=height)
		self.DateTimeEdit = QDateTimeEdit(datetime)
		self.DateTimeEdit.setCalendarPopup(True)
		self.DateTimeEdit.setDisplayFormat("MMMM dd yyyy hh:mm ap")
		self.DateTimeEdit.dateChanged.connect(callback)

class DateEdit(QDateEdit,MyBaseObject):
	def __init__(self,date=None,callback=None,helptext=None,
				grid=None,row=0,col=0,height=1,width=1):
		super().__init__(helptext=helptext,grid=grid,
						 row=row,col=col,width=width,height=height)
		self.setCalendarPopup(True)
		self.setDate(date)
		self.setDisplayFormat("MMMM dd yyyy")
		self.dateChanged.connect(callback)
		
class TimeEdit(QTimeEdit,MyBaseObject):
	def __init__(self,time=None,callback=None,helptext=None,
				grid=None,row=0,col=0,height=1,width=1):
		super().__init__(helptext=helptext,grid=grid,
						 row=row,col=col,width=width,height=height)
		self.setTime(time)
		self.setDisplayFormat("hh:mm:ss ap")
		self.dateChanged.connect(callback)

class SetupRadio(QRadioButton,MyBaseObject):
	def __init__(self,text="",callback=None,helptext=None,checked=False,
				grid=None,row=0,col=0,height=1,width=1,callbacktext=None):
		super().__init__(helptext=helptext,text=text,grid=grid,
						 row=row,col=col,width=width,height=height)
		self.setChecked(checked)
		if callback is not None:
			if callbacktext is not None:
				self.clicked.connect(lambda:callback(callbacktext))
			else:
				self.clicked.connect(lambda:callback(self))

class SetupCheckbox(QCheckBox,MyBaseObject):
	def __init__(self,text="",callback=None,helptext="",checked=False,
				 grid=None,row=0,col=0,width=None,height=None):
		super().__init__(text=text,helptext=helptext,grid=grid,
						 row=row,col=col,width=width,height=height)
		self.setChecked(checked)
		if callback is not None:
			self.toggled.connect(lambda:callback(self))
			
class MyCheckbox(QCheckBox,MyBaseObject):
	def __init__(self,text="",callback=None,helptext="",checked=False,
				 grid=None,row=0,col=0,width=None,height=None):
		super().__init__(text=text,helptext=helptext,grid=grid,
						 row=row,col=col,width=width,height=height)
		self.setChecked(checked)
		if callback is not None:
			self.toggled.connect(callback)

class SetupSpinBox(QSpinBox,MyBaseObject):
	def __init__(self,minval=0,maxval=100,val=50,callback=None,helptext="",
				 grid=None,row=0,col=0,height=None,width=None):
		super().__init__(helptext=helptext,grid=grid,row=row,col=col,
						 height=height,width=width)
		self.setRange(minval,maxval)
		self.setValue(int(val)) #Changed to int value
		if callback is not None:
			self.valueChanged.connect(callback)

class SetupSlider(QSlider,MyBaseObject):
	def __init__(self,minval=0,maxval=100,val=50,callback=None,helptext="",
				 grid=None,row=0,col=0,height=None,width=None):
		super().__init__(helptext=helptext,grid=grid,row=row,col=col,
						 height=height,width=width)
		self.callback = callback
		self.setOrientation(Qt.Horizontal)
		self.setMinimum(minval)
		self.setMaximum(maxval)
		self.setValue(val)
		self.setTickPosition(QSlider.TicksBelow)
		self.setTickInterval((maxval-minval)//10)
		if callback is not None: 
			self.valueChanged.connect(self.HERE)#callback)
	def HERE(self,val):
		self.callback(val)

class SetupCombo(QComboBox,MyBaseObject):
	def __init__(self,items=[],callback=None,helptext="",val=None,grid=None,
				 row=0,col=0,height=None,width=None):
		super().__init__(helptext=helptext,grid=grid,row=row,col=col,
						 height=height,width=width)
		self.addItems(items)
		if val is not None:
			if type(val) is int:	self.setCurrentIndex(val)
			elif type(val) is str:	self.setCurrentText(val)
		else: self.setCurrentIndex(0)
		self.setStyleSheet("combobox-popup: 0;")	# Force smaller dropdown
		if callback is not None: self.currentIndexChanged.connect(callback)

class SetupButton(QPushButton,MyBaseObject):
	def __init__(self,name="",icon=None,callback=None,helptext="",grid=None,
				 row=0,col=0,height=1,width=1,style=None,size=(16,16)):
		super().__init__(text=name,helptext=helptext,grid=grid,
						 row=row,col=col,height=height,width=width)
		if icon is not None:
			self.setIcon(icon)
			self.setIconSize(QSize(size[0],size[1]))
		if callback is not None: self.clicked.connect(callback)
		if style is not None: self.setStyleSheet(f"QPushButton {{{style}}}")
		
class SetupEdit(QLineEdit,MyBaseObject):
	def __init__(self,text="",callback=None,helptext="",grid=None,
		row=0,col=0,width=None,height=None,style=None,readonly=False,font=None):
		super().__init__(helptext=helptext,text=text,grid=grid,
						 row=row,col=col,width=width,height=height,readonly=readonly,font=font)
		if callback: self.textEdited.connect(callback)
		
class SetupTextEdit(QTextEdit,MyBaseObject):
	def __init__(self,text="",callback=None,helptext="",grid=None,
		row=0,col=0,width=None,height=None,style=None,readonly=False,font=None):
		super().__init__(helptext=helptext,text=text,grid=grid,
						 row=row,col=col,width=width,height=height,readonly=readonly,font=font)
		if callback: self.textChanged.connect(callback)
		self.setAcceptRichText(True)

