#!/usr/bin/env python
# -*- coding: utf-8 -*-
'''
AboutDialog.py - a data logging application written in Python3 and PyQt5
  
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

import	numpy
import	os
import	time
import	datetime

from 	pyqtgraph import PlotWidget, plot, ViewBox
import 	pyqtgraph as pg

from	Globals		import *
from	Utils		import *
from	Plot		import *
from	TimeStamp	import *
from	BasicControls import *

class PreferencesDialog ( QDialog ):
	'''
	Main Dialog Handler for the About Dialog
	'''
	@staticmethod
	def CreateDirectoryInputs(grid,row,default,icon,text,tip,callback):
		b = QPushButton("")
		b.setIcon(icon)
		b.setIconSize(QSize(32,32))
		b.clicked.connect(callback)
		b.setStatusTip(tip)
		b.setToolTip(tip)
		grid.addWidget(b)#,row,0)
		grid.addWidget(QLabel(text))#,row,1)
		l = QLabel(default)
		l.setStyleSheet("color: blue");
		l.setWordWrap(True)
		#l.setFont(QFont("Arial", 11))
		l.setStatusTip("Current "+text)
		l.setToolTip("Current "+text)
		grid.addWidget(l)#,row,2,1,-1)
		return l
	def __init__(self, parent, title):
		QDialog.__init__(self,flags=Qt.Dialog)
		self.parent = parent
		self.title = title
		self.setWindowTitle(title)
		#self.resize(100,500)
		self.MainGrid = QGridLayout(self)
		#self.MainGrid.setColumnMinimumWidth(0,400)
		#self.resize(5500, 500)

		self.NoteBook = QTabWidget()
		self.MainGrid.addWidget(self.NoteBook,0,0)
		self.NoteBook.addTab(ExperimentPage(self.NoteBook),"Experiment")
		self.NoteBook.addTab(NoExperimentPage(self.NoteBook),"No experiment selected")
		self.NoteBook.addTab(FileDefaultsPage(self.NoteBook),"Common")
		self.NoteBook.addTab(InterfacePage(self.NoteBook,self.parent),"Interface")
		
		bbox = QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Apply|QDialogButtonBox.Help)
		AddHelpIcon(bbox)
		bbox.clicked.connect(self.Clicked)
		self.MainGrid.addWidget(bbox,11,0,1,-1)
	def Clicked(self,button):
		if button.text() == "Help":
			WebHelp('System Prefs.html') 
		else:
			ok = True
			for i in range(self.NoteBook.count()):
				ok = ok and self.NoteBook.widget(i).SaveChanges()
			if ok:
				for plot in Globals.PlotWidgets: plot.setupPlot()
				if button.text() == "OK": self.close()
			 
# Handle General preferences
class ExperimentPage ( QWidget ):
	def __init__(self, parent ):
		super().__init__()
		self.parent = parent
		self.MainGrid = QGridLayout(self)
		
		gb = QGroupBox("Set the path to the 'Experiments' directory")
		grid = QGridLayout()
		grid.setColumnStretch(2,1000)
		self.ExperimentLabel = PreferencesDialog.CreateDirectoryInputs(grid,0,
			Globals.DefaultExperimentsDirectory,QIcon("Assets/experiment.png"),
			"Path to 'Experiments'","Select where to save <b>experiments</b>",
			self.SelectExperimentPath)
		self.IntroLabel1 = QLabel("")
		self.IntroLabel1.setWordWrap(True)
		grid.addWidget(self.IntroLabel1,1,0,1,-1)
		gb.setLayout(grid)
		self.MainGrid.addWidget(gb,0,0)
		gb = QGroupBox("Format of an Experiment folder")
		grid = QGridLayout()
		self.IntroLabel2 = QLabel("")
		self.IntroLabel2.setWordWrap(True)
		grid.addWidget(self.IntroLabel2,0,0,1,-1)
		gb.setLayout(grid)
		self.MainGrid.addWidget(gb,1,0)
		self.MainGrid.addWidget(QWidget(),20,0)
		self.MainGrid.setRowStretch(20,1000)
		
		self.FillIntroLabel()
	def FillIntroLabel(self):
		expPath = Globals.DefaultExperimentsDirectory
		s = "<p style='margin-left:15px;font-size:10pt'><span style='color:blue'>"
		p = "</span>"
		r = "<span style='color:red'>"
		txt = f"<p>If the 'Experiments' directory does not exist, it is created:</p>" \
			  f"{s}{expPath}</span>/{r}Experiments{p}</p>"
		self.IntroLabel1.setText(txt)
		path = f"{s}{expPath}{p}/{r}Experiments{p}/<span style='color:darkgreen'>'My Experiment'{p}"
		txt = f"<p>When a new experiment is created (for example <span style='color:darkgreen'>'My Experiment'{p})" \
			  f" the following folders are created:</p>" + \
			  path + "<p>" + \
			  path + "/<b>LabNotebook</b></p>" + \
			  path + "/<b>ConfigurationFiles</b></p>" + \
			  path + "/<b>DataLogs</b></p>" + \
			  path + "/<b>DataLogs/VideoFiles</b></p>" + \
			  path + "/<b>DataLogs/Pictures</b></p>" + \
			  path + "/<b>Screenshots</b></p>"
		self.IntroLabel2.setText(txt)
	def SelectExperimentPath(self):
		path = QFileDialog.getExistingDirectory(self, "Select Experiment Path",
			Globals.DefaultExperimentsDirectory,QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks)
		if len(path) > 0:
			Globals.DefaultExperimentsDirectory = path
			self.ExperimentLabel.setText(path)
			self.FillIntroLabel()
	def SaveChanges ( self ):
		return True
			
# Handle General preferences
class NoExperimentPage ( QWidget ):
	def __init__(self, parent ):
		super().__init__()
		self.parent = parent
		maingrid = QFormLayout(self)

		l = QLabel('<p><span style="font-size:12pt"><span style="color: blue"><b>Note:</b></span> '
			'The options on this page are <u><b>only</b></u> used when <b><u>no Experiment is selected!</u></b></span></p>')
		l.setWordWrap(True)
		maingrid.addRow(l)

		gb = QGroupBox("Default folders for storing...")
		grid = QVBoxLayout(gb)
		gb1 = QFrame()
		grid1 = QGridLayout(gb1)
		grid1.setColumnStretch(2,1000)
		self.DataLogsLabel = PreferencesDialog.CreateDirectoryInputs(grid1,1,Globals.DefaultDataLogDir,
			QIcon("Assets/datalog.png"),  #self.style().standardIcon(getattr(QStyle, "SP_FileDialogDetailedView")),
			"Data logs and video files","Select where to save <b>data logs and video files</b>",self.SelectDataLogsDirectory)
		#-----
		self.ScreenshotDirLabel = PreferencesDialog.CreateDirectoryInputs(grid1,2,
			Globals.DefaultScreenShotDir,QIcon("Assets/camera1.png"),
			"Screen shots/photos","Select where to save save <b>screen shots and photos</b>",
			self.SelectScreenshotDirectory)
		#-----
		self.SetupFilesLabel = PreferencesDialog.CreateDirectoryInputs(grid1,3,Globals.DefaultConfigurationFilesDir,
			QIcon("Assets/config.png"),  #self.style().standardIcon(getattr(QStyle, "SP_FileDialogDetailedView")),
			"Configuration files","Select where to save <b>microLogger configuration files</b>",self.SelectConfigurationFilesDirectory)
		grid.addWidget(gb1)
		maingrid.addRow(gb)

		gb = QGroupBox("Default filenames")
		grid = QFormLayout(gb)
		self.DefaultFilename = SetupEdit(text=Globals.DefaultFilename,
			callback=self.NameChanged,
			helptext="Change default <b>data log filename</b>")
		# self.DefaultFilename = SetupLineEdit(text=Globals.DefaultFilename,
			# callback=self.NameChanged,helptext="Change default <b>data log filename</b>",AllowEmpty=False)
		grid.addRow("Data logs and video files:",self.DefaultFilename)
		self.DefaultPlotFilename = SetupEdit(text=Globals.DefaultScreenshotName,
			callback=self.Name1Changed,
			helptext="Change default <b>screen shot</b> filename")
		# self.DefaultPlotFilename = SetupLineEdit(text=Globals.DefaultScreenshotName,
			# callback=self.Name1Changed,helptext="Change default <b>screen shot</b> filename",AllowEmpty=False)
		grid.addRow("Screen shots:",self.DefaultPlotFilename)
		maingrid.addRow(gb)
		#-----
	def CreateFilenameEdits(self,grid,row,defaultName,text,tip,command):
		grid.addWidget(QLabel(text),row,0)
		e = QLineEdit(defaultName)
		e.textChanged.connect(command)
		s = tip
		e.setStatusTip(s)
		e.setToolTip(s)
		grid.addWidget(e,row,1) #,1,-1)
		return e
	def SelectDataLogsDirectory ( self ):
		path = QFileDialog.getExistingDirectory(self, "Select data logs and video files folder",
			Globals.DefaultDataLogDir,QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks)
		if len(path) > 0:
			Globals.DefaultDataLogDir = path
			self.DataLogsLabel.setText(path)
	def SelectScreenshotDirectory ( self ):
		path = QFileDialog.getExistingDirectory(self, "Select screen shots folder",
			Globals.DefaultScreenShotDir,QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks)
		if len(path) > 0:
			Globals.DefaultScreenShotDir = path
			self.ScreenshotDirLabel.setText(path)
	def SelectConfigurationFilesDirectory(self):
		path = QFileDialog.getExistingDirectory(self, "Select configuration files folder",
			Globals.DefaultConfigurationFilesDir,QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks)
		if len(path) > 0:
			Globals.DefaultConfigurationFilesDir = path
			self.SetupFilesLabel.setText(path)
	def NameChanged(self,text):
		if len(text) > 0:
			Globals.DefaultFilename = text
	def Name1Changed(self,text):
		if len(text) > 0:
			Globals.DefaultScreenshotName = text
	def SaveChanges ( self ):
		if len(self.DefaultFilename.text()) == 0 or \
			len(self.DefaultPlotFilename.text()) == 0:
			return False
		return True

# Handle Interface preferences
class FileDefaultsPage ( QWidget ):
	def __init__(self, parent):
		super().__init__()
		self.parent = parent
		maingrid = QFormLayout(self)
		
		gb = QGroupBox("Filenames")
		grid = QFormLayout(gb)
		cb = MyCheckbox(text="Always ask for a data / video filename.",
			helptext="Ask for a filename",
			callback=self.AskDataVideoFilename,checked=False)
		cb.setEnabled(False)
		grid.addRow(cb)
		cb = MyCheckbox(text="Always ask for a screenshot filename.",
			helptext="Ask for a filename",
			callback=self.AskScreenshotFilename,checked=False)
		cb.setEnabled(False)
		grid.addRow(cb)

		maingrid.addRow(gb)
		
		gb = QGroupBox("Timestamps")
		grid = QFormLayout(gb)
		self.TimeStampFormatLabel = SetupLabel(name="",helptext="Current timestamp format",
			style="QLabel{color:blue;}")
		grid.addRow('Current time stamp format',self.TimeStampFormatLabel)
		grid.addRow(MyCheckbox(text="Append to all datalog, screenshot, photo, and video filenames",
			helptext="<p>Append the timestamp in the displayed format to:</p><p><b>datalogs, screenshots, photos and videos</b></p>",
			callback=self.AppendTimestamp,checked=Globals.LoggingTimestamp))
		hbox = QHBoxLayout()
		b = SetupButton(icon=QIcon("Assets/time.png"),callback=self.SetTimestampFormat,
			helptext="Edit the timestamp format")
		#b.setIconSize(QSize(32,32))
		#grid.addRow("Change timestamp format:",b)
		hbox.addWidget(QLabel("Change timestamp format:"))
		hbox.addWidget(b)
		hbox.addWidget(QWidget(),stretch=1000)
		grid.addRow(hbox)
		maingrid.addRow(gb)
		
		gb = QGroupBox("Screenshots")
		grid = QHBoxLayout(gb)
		self.ImageFormats = SetupCombo(items=["PNG","JPEG","BMP"],
			callback=self.ImageFormatChanged,helptext="Select default image save format")
		self.ImageFormats.setCurrentText(Globals.DefaultScreenshotFormat)
		grid.addWidget(QLabel("Default file format:"))
		grid.addWidget(self.ImageFormats,stretch=300)
		grid.addWidget(QWidget(),stretch=1000)
		maingrid.addRow(gb)
		
		self.UpdateTimestamp()
	def AskDataVideoFilename(self,state):
		pass
	def AskScreenshotFilename(self,state):
		pass
	def AppendTimestamp(self,state):
		Globals.LoggingTimestamp = state
	def SetTimestampFormat(self,state):
		dlg = TimeStampDialog(self,"Set file timestamp format",Globals.DefaultTimestampFormat)
		dlg.exec_()
		Globals.DefaultTimestampFormat = dlg.CurrentTimeStamp
		self.UpdateTimestamp()
	def UpdateTimestamp(self):
		self.TimeStampFormatLabel.setText(datetime.datetime.now(). \
			strftime(Globals.DefaultTimestampFormat))
		QTimer.singleShot(1000,self.UpdateTimestamp)
	def ImageFormatChanged(self,val):
		Globals.DefaultScreenshotFormat = self.ImageFormats.currentText()
	def SaveChanges ( self ):
		return True

# Handle Interface preferences
class InterfacePage ( QWidget ):
	def __init__(self, parent, app):
		super().__init__()
		self.parent = parent
		self.app = app
		maingrid = QVBoxLayout(self)
		
		self.NoteBook = QTabWidget()
		maingrid.addWidget(self.NoteBook)

		self.ThemePageTab = ThemePage(self.NoteBook,self.app)
		self.InterfacePage = CommonPlotOptionsPage(self.NoteBook,self.app)
		tab1 = self.NoteBook.addTab(self.ThemePageTab,"Themes/User interfce")
		tab2 = self.NoteBook.addTab(self.InterfacePage,"Common plot options")
	def SaveChanges ( self ):
		return True

class ThemePage ( QWidget ):
	'''
	Handle Logging Preferences...
	'''
	def __init__(self, parent, app ):
		super().__init__()
		self.parent = parent
		self.app = app
		layout = QFormLayout(self)
		gb = QGroupBox("User interface style")
		grid = QHBoxLayout(gb)
		img = QLabel()
		img.setPixmap(QPixmap.fromImage(QImage("Assets/computer-monitor.png")))
		grid.addWidget(img)
		l = QStyleFactory.keys()
		del l[0:2]
		self.Themes = SetupCombo(items=l,callback=self.ThemesSelected,
			helptext="Change the <b>Theme</b> of the User Interface")
		grid.addWidget(self.Themes,stretch=1000)
		layout.addRow(gb)
		gb = QGroupBox("User interface complexity")
		l = QFormLayout(gb)
		self.newUser = SetupRadio(text="User interface for new users",callback=self.UserTypeChanged,
			helptext="Display a user interface targeting new users")
		l.addRow(self.newUser)
		r = SetupRadio(text="User interface for experienced users",callback=self.UserTypeChanged,
			helptext="Display a user interface targeting experienced users")
		l.addRow(r)	
		if Globals.Preferences['window']['simpleview']: self.newUser.setChecked(True)
		else: r.setChecked(True)
		layout.addRow(gb)	
	def ThemesSelected ( self, event ):
		Globals.DefaultTheme = self.Themes.currentText()
		self.app.setStyle(QStyleFactory.create(Globals.DefaultTheme))
	def UserTypeChanged(self,val):
		if self.newUser.isChecked(): Globals.ChannelsTab.SimpleView()
		else: Globals.ChannelsTab.ComplexView()
		Globals.Preferences['window']['simpleview'] = self.newUser.isChecked()
	def SaveChanges ( self ):
		return True

class LoggingPrefsDialog ( QDialog ):
	def __init__(self, title):
		QDialog.__init__(self,flags=Qt.Dialog)
		maingrid = QGridLayout(self)
		self.setWindowTitle(title)

		gb = QGroupBox("Data log formatting")
		layout = QFormLayout(gb)
		grid = QHBoxLayout()
		grid.addWidget(SetupSpinBox(minval=5,maxval=30,val=Globals.Preferences['logging']['autosaverate'], #Globals.LoggingAutoSaveRate,
			callback=self.LogSaveRateChanged,helptext="Set time between auto saving Data Logfile in seconds"))
		grid.addWidget(QLabel("seconds"))
		layout.addRow(QLabel("Data logging auto save rate:"),grid)
		maingrid.addWidget(gb,0,0)

		gb = QGroupBox("Optional first line of data logfile")
		layout = QFormLayout(gb)
		c = MyCheckbox(text="Include setup filename",
			helptext="Add the filename of the plot/logging setup to the first line of the datalog file",
			callback=self.IncludeDatalogFilename,checked=Globals.Preferences['logging']['addsetupfilenametoheader'])
		c.setEnabled(False)
		layout.addRow(c)
		layout.addRow(QLabel("Additional user text to add to the first line"))
		self.HeaderFirstLine = SetupEdit(text=Globals.Preferences['logging']['additionalheaderline'],
			callback=self.HeaderLineChanged,
			helptext="Additional text to display in first line of log file header")
		# self.HeaderFirstLine = SetupLineEdit(text=Globals.Preferences['logging']['additionalheaderline'],
			# callback=self.HeaderLineChanged,
			# helptext="Additional text to display in first line of log file header",AllowEmpty=True)
		layout.addRow(self.HeaderFirstLine)
		maingrid.addWidget(gb,1,0)

		gb = QGroupBox("Add logging information to Lab notebook")
		layout = QFormLayout(gb)
		layout.addRow(MyCheckbox(text="Add data log start time entry to Lab notebook",
			helptext="Add an entry to the lab notebook when a new datalog is started",
			callback=self.AddStartLogChecked,checked=Globals.Preferences['logging']['addstartlogentry']))
		layout.addRow(MyCheckbox(text="Add Measurement setup to Lab notebook",
			helptext="Add measurement setup when starting a new logfile",
			callback=self.AddMeasurementSetupChecked,checked=Globals.Preferences['logging']['addmeasurementsetup']))
		layout.addRow(MyCheckbox(text="Add data log stop time entry to Lab notebook",
			helptext="Add an entry to the lab notebook when a datalog is stopped/completed",
			callback=self.AddEndLogChecked,checked=Globals.Preferences['logging']['addendlogentry']))
		maingrid.addWidget(gb,2,0)

		maingrid.addWidget(QWidget(),3,0)
		maingrid.setRowStretch(3,1000)
		maingrid.addWidget(HorzLine(),4,0)

		bbox = QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Help)
		AddHelpIcon(bbox)
		bbox.accepted.connect(self.accept)
		bbox.clicked.connect(self.Clicked)
		maingrid.addWidget(bbox,5,0)
	def Clicked(self,button):
		if button.text() == "Help":
			WebHelp('Logging Options.html')
	def LogSaveRateChanged(self,val):
		Globals.Preferences['logging']['autosaverate'] = float(val) #LoggingAutoSaveRate = float(val)
		Globals.DataThread.SetFlushTime(float(val))
	def IncludeDatalogFilename(self,state):
		Globals.Preferences['logging']['addsetupfilenametoheader'] = state
	def HeaderLineChanged(self,text):
		Globals.Preferences['logging']['additionalheaderline'] = text
	def AddStartLogChecked(self,state):
		Globals.Preferences['logging']['addstartlogentry'] = state
	def AddMeasurementSetupChecked(self,state):
		Globals.Preferences['logging']['addmeasurementsetup'] = state
	def AddEndLogChecked(self,state):
		Globals.Preferences['logging']['addendlogentry'] = state        

