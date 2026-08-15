#!/usr/bin/env python3
# -*- coding: utf-8 -*-
'''
microLogger.py - a data logging application written in Python3 and PyQt5
  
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


Line 218 .. Calibration tab commented out

'''


import	os
import	sys
assert	sys.version_info >= (3, 7, 3)   # Python ver 3.7.3 or greater is required
import	html
import	time
import	math
import	queue
import	datetime
import	numpy as np
from	functools import partial		# works better than lambda functions
import	multiprocessing					# NEW !!!

from	PyQt5.QtCore		import *
from	PyQt5.QtGui			import *
from	PyQt5.QtWidgets		import *

from 	pyqtgraph import PlotWidget, plot, ViewBox
import	pyqtgraph.exporters
import 	pyqtgraph as pg

#Show an error for any deprecated function

import	warnings
warnings.filterwarnings('error', category=DeprecationWarning)

from	Globals				import *
from	Utils				import *
from	Plot				import *
from	ConfigFile			import *
from	Experiment			import *
from	AcquireDataThread	import *	# NEW!!
from	BasicControls		import *	# NEW!!
from	Display				import *
from	Calibration			import *
from	Preferences			import *
from	About				import *
from	LabNotebook			import *
from	RPIConnectors		import *
from	Video				import *	# Camera previews and capture

class App(QMainWindow):
	def __init__(self, title, app):
		super().__init__()
		self.NoExperimentSelected = ": No Experiment selected"
		self.title = title
		self.app = app
		Globals.mainWindow = self

		Globals.Timer = QTimer(self)

		self.INIfile = "%s.INI" % self.title
		#self.title = title + self.NoExperimentSelected
		LoadPreferences(self.INIfile)	# First thing to do!
		Globals.CALfile = "%s.CAL" % self.title
		LoadCalibration(Globals.CALfile)

		SetGeometry(self) # Restore the window theme, size, and position
		'''
		We should check which cameras are present. If both, then provide
		some kind of selection option
		'''
		cam = Globals.VideoInfo['camera']
		BaseCamera.CheckForCameras()
		both = False
		if BaseCamera.PiCameraPresent and BaseCamera.WebCamPresent:
			# Enable a Selection menu to select which one to use???
			both = True
			
		if BaseCamera.PiCameraPresent and cam == 'picamera':
			Globals.CameraThread = PiCamera() 
		elif BaseCamera.WebCamPresent and cam == 'webcam':
			Globals.CameraThread = Webcam()
		else:	# cam = None
			Globals.CameraThread = NullCamera()
			 
		self.CameraThread = Globals.CameraThread
		
		# Display warning if no cameras detected and disable video controls
		if not BaseCamera.AnyCamera():
			QMessageBox.warning(None, 'No Cameras!', 
			"No cameras detected.\nAll Video commands will be disabled", QMessageBox.Ok)
		
		#------------ TEST LOADING A MODULE -------------

		# sys.path.insert(0,'/home/pi/Programs/microLoggerV0.2/Hardware/FirstADC')
		# # print(sys.path)
		# module = __import__("ADCBase")#"Hardware/FirstADC/ADCBase")
		# my_class = getattr(module, "ADCMain")
		# ADCMain = my_class()
		
		self.SetupExperimentsDirectory()
		
		self.SavedLoggerSetup = None	# No microLogger Setup File has been read
		self.LabNotebook = None
		'''
		-----------------------      PLOTS     -------------------------
		Setup the eight plot widgets that will be assigned to the
		self.PlotGrid QGridLayout. If there are more plot widgets in the
		grid then required, then remove them. Also create the YData
		arrays for each plot. There is only one XData array.
		'''
		self.YData = []				# list of numpy arrays
		self.XData = []
		for i in range(8):
			self.YData.append([])	# Initially no data
			self.XData.append([])	# Initially no data
		self.PlotWidgets = []
		Globals.PlotWidgets = self.PlotWidgets
		self.CurrentYData = []
		self.CurrentXData = []
		'''
		----------------- The Data Acqusition process ------------------
		'''
		self.SYNC_PWRDN = 27        # Probably dont need these anymore
		self.DAC_CS = 23
		self.ADC_CS = 22
		self.ADC_DRDY = 17

		self.queue = multiprocessing.Queue()
		Globals.msgqueue = multiprocessing.Queue()

		# NEW: queue used for calibration averaging responses
		self.calqueue = multiprocessing.Queue()
		Globals.calqueue = self.calqueue

		# NOTE: ReadDataThread signature updated to include calqueue
		self.DataThread = ReadDataThread(
			self.queue, Globals.msgqueue, self.calqueue,
			Globals.ADCInputs, Globals.SampleRate,
			self.ADC_CS, self.ADC_DRDY, self.SYNC_PWRDN)

		self.DataThread.Pause(True)
		self.DataThread.SetFlushTime(Globals.Preferences['logging']['autosaverate'])
		Globals.DataThread = self.DataThread
		Globals.msgqueue.put(('settle',Globals.ADCBoardInfo['delays']['muxsettle']))
		'''
		------------------------- Main Menu ----------------------------
		'''
		fileMenu = self.menuBar().addMenu('File')
		SetupAction(self,None,'&New experiment...',"Create a new experiment",
			self.CreateNewExperiment,fileMenu,None,shortcut='Ctrl+N',checkable=False)
		self.OpenExp = SetupAction(self,None,'&Open experiment...',"Open a previously saved experiment",
			self.OpenExperiment,fileMenu,None,shortcut='Ctrl+O',checkable=False)
		self.CloseExp = SetupAction(self,None,'Close experiment',"Close an opened experiment",
			self.CloseExperiment,fileMenu,None,shortcut=None,checkable=False)
		fileMenu.addSeparator()
		SetupAction(self,None,'Open configuration file...',"Open a previously saved plot/logging setup",
			self.OpenLoggerSetup,fileMenu,None,shortcut=None,checkable=False)
		SetupAction(self,None,'Save configuration file',"Save the current plot/logging setup",
			self.SaveLoggerSetup,fileMenu,None,shortcut=None,checkable=False)
		SetupAction(self,None,'Save configuration file as...',"Save the current plot/logging setup to a new file",
			self.SaveLoggerSetupAs,fileMenu,None,shortcut=None,checkable=False)
		fileMenu.addSeparator()
		SetupAction(self,None,'Open mp4 video file...',"Open an mp4 video file",
			self.OpenVideoFileCLicked,fileMenu,None,shortcut=None,checkable=False)
		SetupAction(self,None,'Batch convert video files...',"mjpeg to mp4 batch conversions",
			self.BatchConversionCLicked,fileMenu,None,shortcut=None,checkable=False)
		fileMenu.addSeparator()
		SetupAction(self,None,'System &preferences...',"Change <b>microLogger system preferences</b>",
			self.PrefsDialog,fileMenu,None,shortcut=None,checkable=False)
		fileMenu.addSeparator()
		SetupAction(self,None,'E&xit',f'Exit {self.title}',self.close,
			fileMenu,None,shortcut='Ctrl+X',checkable=False)
		fileMenu.aboutToShow.connect(partial(self.FilePopupShowing,fileMenu))
		
		editMenu = self.menuBar().addMenu('Edit')
		SetupAction(self,None,'Copy all plots to &clipboard','Copy <b>all plots to clipboard</b>',
			self.CopyAllPlotsToClipboard,editMenu,None,shortcut='Alt+Shift+C',checkable=False)
		SetupAction(self,None,'Capture all plots to a &file','Capture <b>all plots to a file</b>',
			self.CapturePlotToFileClicked,editMenu,None,shortcut='Alt+Shift+F',
			checkable=False)
		editMenu.aboutToShow.connect(partial(self.EditPopupShowing,editMenu))
		
		viewMenu = self.menuBar().addMenu('View')
		self.ShowLab = SetupAction(self,None,'&Lab notebook','<b>Edit Lab notebook</b> for this experiment run',
			self.ShowLabNotebook,viewMenu,None,shortcut='Shift+L',checkable=True,checked=False)
		viewMenu.addSeparator()
		self.ShowPreview = SetupAction(self,None,'Video preview &window',
			'Toggle visibility of the <b>video preview</b> window',
			self.ShowPreviewToggled,viewMenu,None,shortcut='Shift+W',checkable=True,
			checked=Globals.VideoInfo['picamera']['preview']['visible'])
		self.PreviewPrefs = SetupAction(self,None,'Video preview options...',
		'Edit options for the <b>video preview</b> window',
			self.PreviewPrefsToggled,viewMenu,None,shortcut=None,checkable=False,checked=False)
		viewMenu.addSeparator()
		viewControlsMenu = viewMenu.addMenu('Layout')
		SetupAction(self,None,'&Statusbar','Show/Hide the Statusbar',
			self.ToggleStatusBar,viewControlsMenu,None,shortcut='Shift+S',checkable=True,
			checked=Globals.Preferences['window']['statusbar'])
		SetupAction(self,None,'&Controls','Show/Hide the Controls panel',
			self.ToggleViewControls,viewControlsMenu,None,shortcut='Shift+C',checkable=True,
			checked=Globals.Preferences['window']['maingrid'])
		SetupAction(self,None,'Plot tool&bar','Show/Hide the Plot toolbar',
			self.TogglePlotButtons,viewControlsMenu,None,shortcut='Shift+B',checkable=True,
			checked=Globals.Preferences['window']['capturetoolbar'])
		viewMenu.aboutToShow.connect(partial(self.ViewPopupShowing,viewMenu))
	
	#Commented out since it does not have any fuction
# 		calibrationMenu = self.menuBar().addMenu('Calibration')
# 		SetupAction(self,None,'Disable calibration...','Return ADC voltages without calibration added',
# 			self.DisableCalibration,calibrationMenu,None,None,checkable=True,checked=True)
# 		SetupAction(self,None,'Run calibration...','Run Calibration for all channels',
# 			self.RunCalibration,calibrationMenu,None,None,checkable=False,checked=True)
# 		self.ShowCalButtons = SetupAction(self,None,'Show calibration buttons','Show calibration buttons',
# 			self.ShowCalButtonsClicked,calibrationMenu,None,None,checkable=True,checked=True)
# 	
		self.captureToolbar = QToolBar("Capture")
		self.captureToolbar.setIconSize(QSize(32, 32))
		self.captureToolbar.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
	
		captureMenu = self.menuBar().addMenu('Capture')
		self.AcquireData = SetupAction(self,None, #QIcon("Assets/run.png"),
			'Start captu&re','Toggle data acquisition On/Off',
			self.AcquireDataClicked,captureMenu,None,#self.captureToolbar,
			shortcut='Ctrl+R',
			checkable=False,checked=True)#,icontext="Start capture")
		captureMenu.addSeparator()
		#self.captureToolbar.addSeparator()
		self.LoggingData = SetupAction(self,QIcon("Assets/folders.png"),'Start &logging','Toggle data logging to a file On/Off',
			self.LoggingDataClicked,captureMenu,self.captureToolbar,shortcut='Ctrl+L',
			checkable=False,checked=False,icontext="Start logging") 
		self.PauseLoggingData = SetupAction(self,QIcon("Assets/pause2.png"),'Pause logging','Pause/Resume logging data',
			self.PauseLoggingDataClicked,captureMenu,self.captureToolbar,shortcut=None,
			checkable=False,checked=False,icontext="Pause logging")
		self.LoggingOptions = SetupAction(self,None,'Logging options...','Set logging options',
			self.LoggingPrefsClicked,captureMenu)
		captureMenu.addSeparator()
		self.CreateVideo = SetupAction(self,None,'Create &video when logging data',
			'Toggle creating a video file with the plot data',
			self.CreateVideoToggled,captureMenu,None,shortcut=None,checkable=True,checked=Globals.VideoInfo['picamera']['preview']['visible'])
		self.VideoParams = SetupAction(self,None,'Video options...','Edit video capture options',
			self.VideoParamsClicked,captureMenu,None,shortcut=None,checkable=False,checked=False)
		captureMenu.aboutToShow.connect(partial(self.CaptureMenuShowing,captureMenu))
		
		plotMenu = self.menuBar().addMenu('Plot')
		self.captureToolbar.addSeparator()
		self.PlotData = SetupAction(self,QIcon("Assets/pause2.png"),'Pause plotting','Toggle plotting On/Off',
			self.PlotDataClicked,plotMenu,self.captureToolbar,shortcut=None,#'Ctrl+R',
			checkable=False,checked=True,icontext="Pause plotting")
		self.ClearAction = SetupAction(self,QIcon("Assets/cancel.png"),'Clear all plots','Clear all data in the plots',
			self.ClearPlotClicked,plotMenu,self.captureToolbar,shortcut=None,icontext='Clear') 
		plotMenu.addSeparator()
		SetupAction(self,None,'Plot &autoscale','Toggle Plot <b>Autoscaling</b>',
			lambda e=None : self.AutoScaleClicked(e),plotMenu,None,shortcut='Ctrl+A',
			checkable=True,checked=Globals.PlotAutoScale)
		SetupAction(self,None,'Organize plots in rows','Toggle <b>Plot Organization</b>',
			lambda e=None : self.plotInRowsClicked(e),plotMenu,None,shortcut=None,
			checkable=True,checked=Globals.ArrangePlotsInRows)
		plotMenu.addSeparator()
		self.ShowCursors = SetupAction(self,None,'Cursors','Toggle cursors',
			self.ToggleShowCursors,plotMenu,checkable=True,checked=Globals.PlotInfo['cursor']['enabled']) 
		SetupAction(self,None,'Common plot options...','Display common plot option dialog',
			self.CommonPlotOptionsClicked,plotMenu,None,shortcut=None,checkable=False)
		viewPlotsMenu = plotMenu.addMenu('Individual plot options...')
		self.IndividualPlotOptions = []
		for i in range(8):
			self.IndividualPlotOptions.append(SetupAction(self,None,
				"",'Options for the selected plot',
				partial(self.IndividualPlotOptionsClicked,i),viewPlotsMenu,None,
				shortcut=f'Ctrl+{i+1}',checkable=False,checked=False))
		viewPlotsMenu.aboutToShow.connect(partial(self.viewPlotsMenuShowing,viewMenu))
		plotMenu.aboutToShow.connect(partial(self.plotMenuShowing,plotMenu))
		
		self.PlotData.setEnabled(False)
		self.LoggingData.setEnabled(False)
		self.PauseLoggingData.setEnabled(False)
		
		helpMenu = self.menuBar().addMenu('Help')
		SetupAction(self,None,'microLogger Help...','Display help',
			self.HelpSystemClicked,helpMenu,None,shortcut=None,checkable=False)
		#SetupAction(self,None,'&RPI GPIO...','RPI GPIO Connector information',
		# self.RPIGPIOConnector,helpMenu,None,shortcut=None,checkable=False)
		helpMenu.addSeparator()
		SetupAction(self,None,'&About microLogger...','About <b>microLogger</b> application',
			self.AboutMicroLogger,helpMenu,None,shortcut=None,checkable=False)
		'''
		------------------------ Status Bar ----------------------------
		'''
		self.statusBar().setStyleSheet("QStatusBar{background:rgba(0,0,0,16);color:black;}")
		self.statusBar().messageChanged.connect(self.StatusChanged)
		self.statusBar().showMessage('Thread Initialized...',3000)
		self.AutoScale = QLabel("AUTOSCALE")
		self.AutoScale.setMinimumSize(self.AutoScale.sizeHint());
		self.AutoScale.setAlignment(Qt.AlignCenter);
		self.statusBar().insertPermanentWidget(0,self.AutoScale)
		self.AutoScale.setText("AUTOSCALE" if Globals.PlotAutoScale else "")
		self.QueueSize = QLabel("")#"  Not Running  ")
		self.QueueSize.setMinimumSize(self.QueueSize.sizeHint());
		self.QueueSize.setAlignment(Qt.AlignCenter);
		self.statusBar().insertPermanentWidget(1,self.QueueSize)
		self.FlushFile = QLabel("")#"  Not Logging  ")
		self.FlushFile.setMinimumSize(self.FlushFile.sizeHint());
		self.FlushFile.setAlignment(Qt.AlignCenter);
		self.statusBar().insertPermanentWidget(2,self.FlushFile)
		self.FileSize = QLabel("")#"  Not Logging  ")
		self.FileSize.setMinimumSize(self.FileSize.sizeHint());
		self.FileSize.setAlignment(Qt.AlignCenter);
		self.statusBar().insertPermanentWidget(3,self.FileSize)
		self.Video = QLabel("")#"  Capture Off  ")
		self.Video.setMinimumSize(self.FlushFile.sizeHint());
		self.Video.setAlignment(Qt.AlignCenter);
		self.statusBar().insertPermanentWidget(4,self.Video)
		self.VideoFileSize = QLabel("")#"  Capture Off  ")
		self.VideoFileSize.setMinimumSize(self.FlushFile.sizeHint());
		self.VideoFileSize.setAlignment(Qt.AlignCenter);
		self.statusBar().insertPermanentWidget(5,self.VideoFileSize)
		'''
		---------------------  GRID LAYOUTS  ---------------------------
		Need to initially layout a 2 x 1 row grid with column 1 expandable
		Column 0 contains the Notebook
		Column 1 contains the Plot, Plot Toolbar, and Plot control buttons
		Column 1 will stretch horizontally to fill the area
		'''
		self.MainWindow = QWidget()        
		self.MainGrid = QGridLayout(self.MainWindow)
		self.MainGrid.setSpacing(0)
		self.MainGrid.setColumnStretch(0,1)
		self.MainGrid.setColumnStretch(1,1000)
		'''
		------------------------MainGrid Column 0-----------------------
		The Notebook. Set minimum width for the Notebook
		'''
		self.NoteBook = QTabWidget()
		self.MainGrid.addWidget(self.NoteBook,0,0)
		self.MainGrid.setColumnMinimumWidth(0,450)	# Adjust if needed

		self.ChannelsTab = BasicControls(self.NoteBook)
		self.ChannelsTab.setStatusTip("Basic data aquisition commands")
		Globals.ChannelsTab = self.ChannelsTab
		self.DisplayTab = Display(self.NoteBook)
		Globals.DisplayTab = self.DisplayTab
		tab1 = self.NoteBook.addTab(self.ChannelsTab,"Channels")
		tab2 = self.NoteBook.addTab(self.DisplayTab,"Display")
		self.NoteBook.setTabIcon(tab1, QIcon('Assets/Prefs1.png')) 
		self.NoteBook.setTabIcon(tab2, QIcon('Assets/display.png')) 
		'''
		---------------------- MainGrid Column 1 -----------------------
		The Plot Windows, Information lines, and Buttons
		'''
		# RightSide of MainGrid contains the Plots, status lines, toolbar and buttons
		self.RightSide = QWidget()
		self.RightGrid = QGridLayout(self.RightSide)   
		self.RightGrid.setHorizontalSpacing(0)
		self.RightGrid.setVerticalSpacing(0)
		
		#-----TopWidget grid contains the Experiment name, MouseXY, Today's date
		Plot.timestamp = time.time()
		f = QFont("Piboto",10)
		Plot.TopWidget = QWidget()
		trgrid = QGridLayout(Plot.TopWidget)
		self.ExpName = SetupLabel(name="No Experiment Selected",align=Qt.AlignLeft|Qt.AlignVCenter,
			grid=trgrid,row=0,col=0,fontname="Piboto",fontsize=14)
		#self.ExpName.setStyleSheet("color: #ff0000;")
		Plot.MouseXY = SetupLabel(align=Qt.AlignCenter|Qt.AlignVCenter,grid=trgrid,row=0,col=1)
		f = QFont()
		f.fromString(Globals.PlotInfo['cursor']['font'])
		Plot.MouseXY.setFont(f)
		self.Date = SetupLabel(align=Qt.AlignRight|Qt.AlignVCenter,grid=trgrid,row=0,col=2,
			fontname="Piboto",fontsize=12)
		self.RightGrid.addWidget(Plot.TopWidget,0,0,1,-1)
		
		#-----Now the plotwindow which contains the plots	
		self.PlotWindow = QWidget()
		Plot.PlotWindow = self.PlotWindow
		Globals.PlotWindow = self.PlotWindow
		self.PlotGrid = QGridLayout(self.PlotWindow)
		self.PlotGrid.setVerticalSpacing(0)
		self.PlotGrid.setHorizontalSpacing(0)
		self.RightGrid.addWidget(self.PlotWindow,1,0,1,-1)
		
		#-----The bottom section is the X-Axis name (any other info to add?)
		Plot.XAxisName = SetupLabel(name="",fixedWidth=None,
			align=Qt.AlignTop|Qt.AlignCenter,helptext="",
			grid=self.RightGrid,row=2,col=0,fontname='Piboto',fontsize=10)
		Plot.SetXAxisName()
		
		#----- Now add the Toolbar below the X-Axis
		self.RightGrid.addWidget(self.captureToolbar,3,0,1,-1)

		#----- Comment input inline on the capture toolbar
		self.CommentInput = QLineEdit()
		self.CommentInput.setPlaceholderText("Add comment, Click OK to add to Notebook")
		self.CommentInput.setEnabled(False)
		self.CommentInput.returnPressed.connect(self.AddCommentClicked)
		self.captureToolbar.addWidget(self.CommentInput)
		self.CommentOK = QPushButton("OK")
		self.CommentOK.setEnabled(False)
		self.CommentOK.clicked.connect(self.AddCommentClicked)
		self.captureToolbar.addWidget(self.CommentOK)

		#-----Now add the Rightside to the maingrid
		self.MainGrid.addWidget(self.RightSide,0,1)
		self.setCentralWidget(self.MainWindow)
		Plot.SetPlotTheme()

		# Static data - used by each plot
		Plot.statusBar = self.statusBar()
		Plot.ScreenshotsPath = Globals.DefaultScreenShotDir
		Plot.ScreenshotName = Globals.DefaultScreenshotName		

		# Hide any selected elements of the GUI
		self.ToggleStatusBar(Globals.Preferences['window']['statusbar'])
		self.ToggleViewControls(Globals.Preferences['window']['maingrid'])
		self.TogglePlotButtons(Globals.Preferences['window']['capturetoolbar'])
		'''
		----------------------  START ME UP   --------------------------
		Note, initially the thread will be blocked because Pause has 
		been previously set to true
		Setup to automatically update status and flush log file
		'''
		self.ClearPlotData = False
		self.FlushFileTime = QDateTime().currentDateTime()
		self.CloseExperiment(None)		# Everything to defaults
		self.AutoFlushFile() 
		#self.ClearPlotClicked(None)  
		Plot.ToggleCursors(Globals.PlotInfo['cursor']['enabled'])
		self.show()
		self.DataThread.start()
		
		self.AcquireDataClicked(True)
		
		Globals.Timer.timeout.connect(self.UpdateGraphs)
		Globals.Timer.start(int(1000.0 / float(Globals.DisplayUpdateRate)))
	'''
	File dropdown menu opening... check what items should be disabled
	'''
	def FilePopupShowing(self,menu):
		# Check for subdirectories under ExperimentsPath
		self.CloseExp.setEnabled(self.NewExperimentPath != None)
	def EditPopupShowing(self,menu):
		pass

	def ViewPopupShowing(self,menu):
		self.ShowPreview.setEnabled(self.CameraThread.type is not None)
		self.PreviewPrefs.setEnabled(self.CameraThread.type == 'picamera')
		self.ShowLab.setEnabled(self.LabNotebook != None)
		if self.LabNotebook:
			self.ShowLab.setChecked(self.LabNotebook.isVisible())
		else: self.ShowLab.setChecked(False)
	
	def CaptureMenuShowing(self,menu):
		en = not self.LoggingData.text() == "Stop &logging"
		self.LoggingOptions.setEnabled(en)
		en = en and self.CameraThread.type is not None
		self.CreateVideo.setEnabled(en)
		self.VideoParams.setEnabled(en)
		
	def plotMenuShowing(self,menu):
		#-- hack to sync this menu state with the common plot option state
		self.ShowCursors.setChecked(Globals.PlotInfo['cursor']['enabled'])
	def viewPlotsMenuShowing(self,menu):
		for i, act in enumerate(self.IndividualPlotOptions):
			act.setEnabled(i in Globals.CurrentPlots)
			act.setText(Globals.PlotInfo['plot']['name'][i])
	'''
	Experiment functions 
	'''
	def CreateNewExperiment(self,state):
		if self.DataLogRunning("creating a new"): return
		self.CloseExperiment(None)
		'''
		Use our own dialog here that lists all of the Experiments and allows
		the user to create a new one, AND provide a description of the 
		experiment if they so desire.
		'''
		dlg = NewExperiment(self.app,self.ExperimentsPath)
		if not dlg.exec_():	return	# Cancel selected
		name, desc = dlg.Results()
		if not name: return
		self.NewExperimentPath = self.ExperimentsPath + "/" + name
		if not os.path.isdir(self.NewExperimentPath): # Create it!
			try:
				os.mkdir(self.NewExperimentPath)
				Globals.ExperimentName = name
			except OSError as err:
				QMessageBox.critical(self,f"Create New Experiment error",
					f"<p>Error creating new Experiment '<b>{self.NewExperimentPath}</b>'!</p><p>Error: '<b>{err}</b>'</p>",
					QMessageBox.Cancel)
				return
		else:
			'''
			We shouldn't be able to 'create' and experiment that already exists
			But just in case...
			'''
			QMessageBox.critical(self,f"Create New Experiment error",
				f"<p>Experiment '<b>{name}</b>' already exists!</p>"
				"<p>Consider using '<b><u>F</u>ile | Open <u>E</u>xperiment...</b>' to open an existing experiment</p>",
				QMessageBox.Cancel)
			return
			
		self.DefaultFilename = name
		descFilename = self.NewExperimentPath + "/Description.txt"
		with open(descFilename, 'w') as descFile:
			descFile.write(desc)
		# Now create remaining subdirectories...
		self.DataLogPath = self.NewExperimentPath + "/DataLogs"
		os.mkdir(self.DataLogPath)
		self.VideoFilesPath = self.NewExperimentPath + "/DataLogs/VideoFiles"
		os.mkdir(self.VideoFilesPath)
		self.ConfigurationFilesPath = self.NewExperimentPath + "/ConfigurationFiles"
		os.mkdir(self.ConfigurationFilesPath)
		self.ScreenshotsPath = self.NewExperimentPath + "/Screenshots"
		Plot.ScreenshotsPath = self.ScreenshotsPath
		Plot.ScreenshotName = name
		os.mkdir(self.ScreenshotsPath)
		self.LabNotebookPath = self.NewExperimentPath + "/LabNotebook"
		os.mkdir(self.LabNotebookPath)
		self.LabNotebookName = self.LabNotebookPath + "/" + name + ".html"
		with open(self.LabNotebookName, 'w') as lab:
			lab.write("")
		self.setWindowTitle(f"{self.title}: Experiment '{name}'")
		self.LabNotebook = LabNotebook(self.app,f"{self.title}: Lab Notebook {name}", #self.LabNotebookName}",
			self.LabNotebookName,self.LabNotebookPath)
		self.LabNotebook.Init(
			f"-----------------------------------------------------------------------\n"
			f"File: '{self.LabNotebookName}'\n"
			f"Created on: {datetime.datetime.now().strftime(Globals.DefaultTimestampFormat)}\n"
			f"{desc}\n"
			"------------------------------------------------------------------------\n"
			)
		self.SavedLoggerSetup = None
		self.CommentInput.setEnabled(True)
		self.CommentOK.setEnabled(True)
	def OpenExperiment(self,state):
		if self.DataLogRunning("opening an"): return
		self.CloseExperiment(None)
		'''
		Use our own dialog here to list the valid experiments. Data such as
		descrption information can be added here.
		'''
		# Check if /Setupfiles exists
		dlg = OpenExperiment(self.app,self.ExperimentsPath)
		if not dlg.exec_(): return
		name = dlg.Results()
		if name is None: return
		Globals.ExperimentName = name
		self.NewExperimentPath = self.ExperimentsPath + "/" + name
		self.DataLogPath = self.NewExperimentPath + "/DataLogs"
		self.VideoFilesPath = self.NewExperimentPath + "/DataLogs/VideoFiles"
		self.ConfigurationFilesPath = self.NewExperimentPath + "/ConfigurationFiles"
		self.ScreenshotsPath = self.NewExperimentPath + "/Screenshots"
		Plot.ScreenshotsPath = self.ScreenshotsPath
		Plot.ScreenshotName = name
		self.LabNotebookPath = self.NewExperimentPath + "/LabNotebook"
		self.LabNotebookName = self.LabNotebookPath + "/" + name + ".html"
		self.DefaultFilename = name
		self.setWindowTitle(f"{self.title}: Experiment '{name}'")
		self.LabNotebook = LabNotebook(self.app,f"{self.title}: Lab Notebook {name}", #self.LabNotebookName}",
			self.LabNotebookName,self.LabNotebookPath)
		self.SavedLoggerSetup = None
		self.CommentInput.setEnabled(True)
		self.CommentOK.setEnabled(True)
	def CloseExperiment(self,state):
		if self.DataLogRunning("closing an"): return
		Globals.ExperimentName = ""
		if self.LabNotebook:
			self.LabNotebook.CloseLabNotebook()
			self.LabNotebook = None
		self.CommentInput.setEnabled(False)
		self.CommentOK.setEnabled(False)
		self.NewExperimentPath = None
		self.SavedLoggerSetup = None
		self.LabNotebookPath = None
		self.LabNotebookName = None
		# Set to defaults found in Preferences...
		self.DefaultFilename = Globals.DefaultFilename
		self.DataLogPath = Globals.DefaultDataLogDir
		self.VideoFilesPath = Globals.DefaultVideoFilesDir
		self.ConfigurationFilesPath = Globals.DefaultConfigurationFilesDir
		self.ScreenshotsPath = Globals.DefaultScreenShotDir
		Plot.ScreenshotsPath = Globals.DefaultScreenShotDir
		Plot.ScreenshotName = Globals.DefaultScreenshotName
		self.setWindowTitle(f"{self.title}{self.NoExperimentSelected}")
	def DataLogRunning(self,txt):
		if self.LoggingData.text() == 'Stop &logging':
			QMessageBox.warning(self,"Data log in progress!",
				f"Stop the data log before {txt} experiment",
				QMessageBox.Ok)
			return True
		return False
	'''
	Functions to open and save microLogger setups. 
	'''
	def OpenLoggerSetup(self,state):
		if self.LoggingData.text() == 'Stop &logging': #.isChecked():
			QMessageBox.warning(self,"Data log in progress!",
				f"Stop the data logging before opening a new configuration file",
				QMessageBox.Ok)
			return
		openas = OpenConfigurationFile(self.app, self.ConfigurationFilesPath, 
			self.DefaultFilename,self.NewExperimentPath is not None)
		if not openas.exec_(): return
		path = openas.Results()
		LoadPreferences(path)
		#-- now reinitialize the GUI and the preview window
		i = self.NoteBook.count()
		for i in range(self.NoteBook.count()):
			self.NoteBook.widget(i).InitControls(False)
		Globals.CameraThread.SetPreview()
		SetGeometry(self)
		#-- SERIOUS ISSUE!! The LabNotebook stuff can be different
		# from one setup to the next even though its the SAME notebook!
		self.SavedLoggerSetup = path
	def SaveLoggerSetup(self,state):
		if self.SavedLoggerSetup is None: self.SaveLoggerSetupAs(None)
		else: SavePreferences(self.SavedLoggerSetup)
	def SaveLoggerSetupAs(self,state):
		saveas = SaveAsSetupFile(self.app,self.ConfigurationFilesPath, 
			self.DefaultFilename,self.NewExperimentPath is not None)
		if not saveas.exec_(): return
		path = saveas.Results()
		self.SavedLoggerSetup = path
		SavePreferences(self.SavedLoggerSetup)
	def OpenVideoFileCLicked(self):
		#Opens the experiment video folder so user can pick a file'''
		try:
		# This opens the Raspberry Pi file manager at the video path
			os.system(f"pcmanfm {self.VideoFilesPath} &")
		except Exception as e:
			print(f"Error opening folder: {e}")
	def BatchConversionCLicked(self):
		#Calls the new VideoConvertor class in Video.py
		try:
		# We renamed this class in Video.py to be more universal
			VideoConvertor(self.VideoFilesPath).exec_()
		except Exception as e:
			print(f"Error starting batch convert: {e}")
	def ShowLabNotebook(self,state):
		if state:	self.LabNotebook.show()
		else:		self.LabNotebook.hide()
	def AddCommentClicked(self):
		if self.LabNotebook is None:
			return
		comment = self.CommentInput.text().strip()
		if not comment:
			return
		timestamp = datetime.datetime.now().strftime('%H:%M:%S')
		self.LabNotebook.PlotStatusHtml(
			f"<b>Comments added at:</b> {timestamp}<br>{html.escape(comment)}<br>")
		self.CommentInput.clear()
	def AutoScaleClicked(self,state):
		Globals.PlotAutoScale = not Globals.PlotAutoScale
		self.AutoScale.setText("AUTOSCALE" if Globals.PlotAutoScale else "")
		for i, p in enumerate(self.PlotWidgets):
			val = Globals.ADCInputs[i]
			p.singleEnded = Globals.SingleEnded[i]
			p.changeScale()
	def plotInRowsClicked(self,state):
		Globals.ArrangePlotsInRows = not Globals.ArrangePlotsInRows
		self.ChannelsTab.SetMuxChanged(True)
		self.UpdateGraphs(True)
	'''
    --------------------------------------------------------------------
            Calibration Stuff
    --------------------------------------------------------------------
	'''
	def DisableCalibration(self,state):
		Globals.msgqueue.put(('calon',0 if state else 1))
	def RunCalibration(self,state):
		QMessageBox.information(self, 'Calibration',
			"Calibration not implemented yet!", QMessageBox.Ok)
	def ShowCalButtonsClicked(self,state):
		self.ChannelsTab.ToggleCalButtons(state)
		
	def UpdateNumberOfPlots(self):
		for widget in self.PlotWidgets:
			widget.clear()
		while True:
			child = self.PlotGrid.takeAt(0)
			if not child == None:
				del child
			else: break
		for widget in self.PlotWidgets:
			try:
				self.PlotGrid.removeWidget(widget)
			except:	print("ERROR")
			widget.hide()
			del widget
		del self.PlotWidgets[:]
		
		for i, plotnum in enumerate(Globals.CurrentPlots):
			widget = Plot(plotnum=plotnum,filename=self.DefaultFilename)
			if Globals.ArrangePlotsInRows:
				self.PlotGrid.addWidget(widget,i,0,1,-1)
			else:
				if i == len(Globals.CurrentPlots) - 1:
					self.PlotGrid.addWidget(widget,i // 2,i % 2,1,-1)
				else:
					self.PlotGrid.addWidget(widget,i // 2,i % 2)
			self.PlotWidgets.append(widget)

		for i in range(len(self.CurrentYData)):
			self.CurrentYData[i] = np.resize(self.CurrentYData[i],0)
		for i in range(len(self.CurrentXData)):
			self.CurrentXData[i] = np.resize(self.CurrentXData[i],0)
		del self.CurrentYData[:]
		del self.CurrentXData[:]
		self.CurrentYData = [self.YData[idx] for idx in Globals.CurrentPlots]
		self.CurrentXData = [self.XData[idx] for idx in Globals.CurrentPlots]
		
		Plot.ToggleCursors(Globals.PlotInfo['cursor']['enabled'])
	def UpdateGraphs(self, oneTime = False):
		if oneTime or self.ClearPlotData or self.AcquireData.text() == "Stop captu&re":
			InputsChanged = False
			if self.ChannelsTab.HaveMuxInputsChanged():
				self.UpdateNumberOfPlots()
				InputsChanged = True

			NumPlots = len(self.PlotWidgets)

			while self.queue.qsize() > 0:
				data = self.queue.get()
				if len(data[1]) == NumPlots:
					for i, yval in enumerate(data[1]):
						self.CurrentXData[i] = np.insert(self.CurrentXData[i],0,data[0])
						self.CurrentYData[i] = np.insert(self.CurrentYData[i],0,yval)

			MaxBufferSize = int(Globals.SavePlotLength * Globals.SampleRate)
			overflow = 100
			for i in range(NumPlots):
				if len(self.CurrentXData[i]) > MaxBufferSize + overflow:
					self.CurrentXData[i] = np.resize(self.CurrentXData[i],MaxBufferSize)
					self.CurrentYData[i] = np.resize(self.CurrentYData[i],MaxBufferSize)

			InputsChanged = InputsChanged or self.ChannelsTab.HasGainChanged()
			if self.ClearPlotData or self.PlotData.text() == 'Pause plotting':
				for i, PlotWidget in enumerate(self.PlotWidgets):
					if InputsChanged:
						PlotWidget.singleEnded = Globals.SingleEnded[i]
						PlotWidget.changeScale()
					PlotWidget.doPlot(self.CurrentXData[i],self.CurrentYData[i])		
			self.ClearPlotData = False
		MouseVal = False
		for PlotWidget in self.PlotWidgets:
			MouseVal = MouseVal or PlotWidget.cursorInsideView	
		if not MouseVal: Plot.MouseXY.setText("")	
	def CopyAllPlotsToClipboard(self):
		QApplication.clipboard().setPixmap(self.PlotWindow.grab())
	def CapturePlotToFileClicked(self):
		self.SavePlotImageToFile(self.PlotWindow)
	def SavePlotImageToFile(self,plot):
		pixmap = plot.grab()
		path = self.ScreenshotsPath + "/" + self.DefaultFilename + "_" + \
			datetime.datetime.now(). \
			strftime(Globals.DefaultTimestampFormat) + \
			"." + Globals.DefaultScreenshotFormat.lower()
		pixmap.save(path,Globals.DefaultScreenshotFormat)
	def ToggleShowCursors(self,state):
		Globals.PlotInfo['cursor']['enabled'] = not Globals.PlotInfo['cursor']['enabled']
		self.ShowCursors.setChecked(Globals.PlotInfo['cursor']['enabled']) 
		Plot.ToggleCursors(self.ShowCursors.isChecked())
	def CommonPlotOptionsClicked(self,state):
		PlotOptionsDialog(self,"Plot options",self,True).exec_()
	def IndividualPlotOptionsClicked(self,plotnum):
		for p in self.PlotWidgets:
			this = p.thisPlot(plotnum)
			if this is not None:
				this.individualPlotOptions()
				return
	def AcquireDataClicked(self,event):
		running = self.AcquireData.text() == 'Start captu&re'
		self.DataThread.Pause(not running)
		Plot.PlotRunning = running and self.PlotData.text() == 'Pause plotting'
		if running:
			Globals.msgqueue.put(('pauserestart',0))
			self.AcquireData.setIcon(QIcon("Assets/stop.png"))
			self.AcquireData.setIconText("Stop capture")
			self.AcquireData.setText("Stop captu&re")
		else:
			self.AcquireData.setIcon(QIcon("Assets/run.png"))
			self.AcquireData.setIconText("Start capture")
			self.AcquireData.setText("Start captu&re")

		self.PlotData.setEnabled(running)
		self.LoggingData.setEnabled(running)
		en = self.LoggingData.text() == 'Stop &logging'
		self.PauseLoggingData.setEnabled(running and en) 
		self.ChannelsTab.DisableMuxChanges(en)

	def BuildLogfileName(self):
		filename = ""
		try:
			timestamp = datetime.datetime.now().strftime(Globals.DefaultTimestampFormat)
			filename = self.DataLogPath + "/" + self.DefaultFilename + "_" 
			if self.LabNotebook != None and Globals.Preferences['logging']['addstartlogentry']:
				b = Globals.Preferences['logging']['addmeasurementsetup']
				self.LabNotebook.PlotStatus(f"--- Data logging started: {timestamp}\n", b)
			if Globals.LoggingTimestamp:
				filename = filename + timestamp
			self.LoggingFilename = filename + ".csv" 
			fp = open(self.LoggingFilename,"w") 
			line = ""
			if Globals.Preferences['logging']['addsetupfilenametoheader'] and self.SavedLoggerSetup is not None:
				line = 'Setup: ' + self.SavedLoggerSetup
			if len(Globals.Preferences['logging']['additionalheaderline']) > 0:
				if len(line) > 0: line = line + " - " 
				line = line + Globals.Preferences['logging']['additionalheaderline']
			if len(line) > 0: 
				fp.write(line + "\n")
			fp.write("Timestamp,Time,")		
			Names = [x for i, x in enumerate(Globals.PlotInfo['plot']['name']) if Globals.ADCInputList[i] < 255]
			fp.write("".join([('%s,' % val) for val in Names]) + "\n") 
			fp.close()
			
			filename = filename = self.VideoFilesPath + "/" + self.DefaultFilename + "_" + timestamp
			Globals.VideoFilename = filename
			self.VideoFilename = filename + "." + Globals.VideoInfo['picamera']['codec']
		except Exception as e:
			QMessageBox.critical(self,f"Logging Error",
				f"<p><span style='color: red'>Unexpected error creating a new logfile.</span></p><p>{e}</p>"
				f"<p>Make sure the Default filename and Timestamp formats are valid. See <b>F</b>ile | <b>P</b>references.</p>")
			self.statusBar().showMessage(f'Logging Error {e}')
			Globals.msgqueue.put(('file',None))
			self.LoggingData.setChecked(False)
			return False
		return True

	def LoggingDataClicked(self,state):
		self.PauseLoggingData.setIcon(QIcon("Assets/pause2.png"))
		self.PauseLoggingData.setIconText("Pause logging")
		self.PauseLoggingData.setText("Pause logging")

		logging = self.LoggingData.text() == 'Start &logging' 
		if logging:
			if self.BuildLogfileName():
				self.ChannelsTab.DisableMuxChanges(True)
				self.LoggingData.setIcon(QIcon("Assets/stop.png"))
				self.LoggingData.setIconText("Stop logging")
				self.LoggingData.setText("Stop &logging")
				self.PauseLoggingData.setEnabled(True)
				Plot.timestamp = time.time()
				self.DataThread.SetLogging(True)
				if self.CreateVideo.isChecked():
					self.CreateVideo.setEnabled(False)
					self.VideoParams.setEnabled(False)
					self.CameraThread.StartRecording(self.VideoFilename)
				Globals.msgqueue.put(('file',self.LoggingFilename))
		else:
			timestamp = datetime.datetime.now().strftime(Globals.DefaultTimestampFormat)
			if self.LabNotebook != None and Globals.Preferences['logging']['addendlogentry']:
				self.LabNotebook.PlotStatus(f"--- Data logging stopped: {timestamp}\n")

			self.DataThread.SetLogging(False)
			self.ChannelsTab.DisableMuxChanges(False)
			self.CreateVideo.setEnabled(True)
			self.VideoParams.setEnabled(True)
			self.LoggingData.setIcon(QIcon("Assets/folders.png"))
			self.LoggingData.setIconText("Start logging")
			self.LoggingData.setText("Start &logging")
			self.PauseLoggingData.setEnabled(False)
			Globals.msgqueue.put(("file",None))
			self.CameraThread.StopRecording()

	def PauseLoggingDataClicked(self,state):
		if self.PauseLoggingData.text() == "Pause logging":
			self.PauseLoggingData.setIcon(QIcon("Assets/folders.png"))
			self.PauseLoggingData.setIconText("Resume logging")
			self.PauseLoggingData.setText("Resume logging")
		else:
			self.PauseLoggingData.setIcon(QIcon("Assets/pause2.png"))
			self.PauseLoggingData.setIconText("Pause logging")
			self.PauseLoggingData.setText("Pause logging")
		self.DataThread.SetLogging(self.PauseLoggingData.text() == 'Pause logging')
	def LoggingPrefsClicked(self,val):
		LoggingPrefsDialog("Logging options").exec()
	def CreateVideoToggled(self,state):
		Globals.VideoInfo['enabled'] = state
	def VideoParamsClicked(self,state):
		Globals.CameraThread.CameraOptions()
	def PlotDataClicked(self,state):
		if self.PlotData.text() == 'Resume plotting':
			self.PlotData.setIcon(QIcon("Assets/pause2.png"))
			self.PlotData.setIconText("Pause plotting")
			self.PlotData.setText("Pause plotting")
		else:
			self.PlotData.setIcon(QIcon("Assets/run.png"))
			self.PlotData.setIconText("Resume plotting")
			self.PlotData.setText("Resume plotting")
		Plot.PlotRunning = self.PlotData.text() == 'Pause plotting' and self.AcquireData.text() == 'Stop captu&re' 
	def ClearPlotClicked(self,state):
		for i in range(len(self.XData)):
			self.XData[i] = np.resize(self.XData[i],0)
		for i in range(len(self.YData)):
			self.YData[i] = np.resize(self.YData[i],0)
			
		size = len(self.CurrentYData)
		for i in range(size):
			self.CurrentYData[i] = np.resize(self.CurrentYData[i],0)
			self.CurrentXData[i] = np.resize(self.CurrentXData[i],0) 
		InPause = self.DataThread.IsPaused()
		if not InPause:
			self.DataThread.TogglePause()
		try:    
			while True:
				self.queue.get(False)
		except: pass
		if not InPause:
			self.DataThread.TogglePause()
		self.ClearPlotData = True
		self.UpdateGraphs()
	def PrefsDialog(self,state):
		PreferencesDialog(self.app,"microLogger System Preferences").exec_()
		self.SetupExperimentsDirectory()
	def SetupExperimentsDirectory(self):
		self.ExperimentsPath = Globals.DefaultExperimentsDirectory + "/Experiments"
		if not os.path.isdir(self.ExperimentsPath):
			os.mkdir(self.ExperimentsPath)	
	def ShowPreviewToggled(self,state):
		Globals.VideoInfo['picamera']['preview']['visible'] = state
		Globals.CameraThread.PreviewVisibility()
	def PreviewPrefsToggled(self,state):
		Globals.CameraThread.PreviewPrefs()
	def ToggleStatusBar(self,state):
		if state:	self.statusBar().show()
		else:		self.statusBar().hide()
		Globals.Preferences['window']['statusbar'] = state
	def ToggleViewControls(self,state):
		if state:
			self.MainGrid.setColumnMinimumWidth(0,400)
			self.NoteBook.show()
		else:
			self.MainGrid.setColumnMinimumWidth(0,0)
			self.NoteBook.hide()
		Globals.Preferences['window']['maingrid'] = state	
	def TogglePlotButtons(self,state):
		if state:	self.captureToolbar.show()
		else:		self.captureToolbar.hide()
		Globals.Preferences['window']['capturetoolbar'] = state
	def HelpSystemClicked(self,state):
		WebHelp('microLogger Help new.html')
	def RPIGPIOConnector(self,state):
		RPIConnectorDialog(self.app,"RPI GPIO Connector").exec_()
	def AboutMicroLogger(self):
		d = AboutDialog(self,"About microLogger")
		d.setWindowModality(Qt.ApplicationModal)
		d.exec_()
	def StatusChanged(self,text):
		if text:
			s = text
			s = s.replace("<b>","")
			s = s.replace("</b>","")
			s = s.replace("<u>","")
			s = s.replace("</u>","")
			self.statusBar().showMessage(s)
	def AutoFlushFile(self):
		# This is the nested helper function
		def GetFileSize(filename):
			try:
				# ONLY proceed if the filename exists on disk
				if filename and os.path.exists(filename):
					ext = "Log" if ".csv" in filename else "Video"
					size = float(os.path.getsize(filename))
					if size > 1073741824.0:
						return f"  {ext} {(size / 1073741824.0):.2f} GiB  "
					elif size > 1048576.0:
						return f"  {ext} {(size / 1048576.0):.2f} MiB  "
					elif size > 1024.0:
						return f"  {ext} {(size / 1024.0):.2f} KiB  "
					else:
						return f"  {ext} {int(size)} Bytes  "
			except Exception:
				pass
			return "" # Return empty if file doesn't exist yet

		# Update the Queue UI
		q_size = self.queue.qsize()
		if q_size > 500:
			self.QueueSize.setStyleSheet("QLabel{background:rgba(255,0,0,255); color:white;}")
		elif q_size > 250:
			self.QueueSize.setStyleSheet("QLabel{background:rgba(255,255,0,255); color:black;}")
		else:
			self.QueueSize.setStyleSheet("QLabel{background:rgba(0,0,0,0); color:black;}")
		self.QueueSize.setText("  Queue: %d  " % q_size)

		# Check logging status
		if self.LoggingData.text() == "Stop &logging":
			if self.PauseLoggingData.text() == 'Resume logging':
				self.FlushFile.setText("Log PAUSED")
				self.FlushFile.setStyleSheet("QLabel{background:Yellow; color:black;}")
			else:
				self.FlushFile.setText("Log ON")
				self.FlushFile.setStyleSheet("QLabel{background:LightGreen; color:black;}")
				self.FileSize.setText(GetFileSize(self.LoggingFilename))

			# Video Status Logic
			if BaseCamera.AnyCamera():
				if Globals.CameraThread.cameraError:
					self.Video.setText("Capture ERR")
					self.Video.setStyleSheet("QLabel{background:Red; color:white;}")
				elif self.CreateVideo.isChecked():
					self.Video.setText("Capture ON")
					self.Video.setStyleSheet("QLabel{background:LightGreen; color:black;}")
					# This line previously caused the crash:
					self.VideoFileSize.setText(GetFileSize(self.VideoFilename))
		else:
			self.FileSize.setText("")
			self.FlushFile.setText("Log OFF")
			self.Video.setText("Capture OFF" if BaseCamera.AnyCamera() else "No Video")
			self.VideoFileSize.setText("")
			self.Video.setStyleSheet("QLabel{background:Transparent; color:black;}")
			self.FlushFile.setStyleSheet("QLabel{background:Transparent; color:black;}")

		self.Date.setText(datetime.datetime.now().strftime('%x'))
		self.ExpName.setText(f"Experiment '{Globals.ExperimentName}'" if len(Globals.ExperimentName) else "No Experiment selected")
		self.ExpName.setStyleSheet("color: #0000ff;")
		
		# Keep the timer running
		QTimer.singleShot(1000, self.AutoFlushFile)
# 	def AutoFlushFile(self):
# 		def GetFileSize(filename):
# 			ext = "Log" if ".csv" in filename else "Video"
# 			size = float(os.path.getsize(filename))
# 			if size > 1073741824.0:
# 				data = f"  {ext} {(size / 1073741824.0):.2f} GiB  "
# 			elif size > 1048576.0:
# 				data = f"  {ext} {(size / 1048576.0):.2f} MiB  "
# 			elif size > 1024.0:
# 				data = f"  {ext} {(size / 1024.0):.2f} KiB  "
# 			else:
# 				data = f"  {ext} {int(size)} Bytes  "
# 			return data		
# 		size = self.queue.qsize()
# 		if size > 500:
# 			self.QueueSize.setStyleSheet("QLabel{background:rgba(255,0,0,255); color:white;}")
# 		elif size > 250:
# 			self.QueueSize.setStyleSheet("QLabel{background:rgba(255,255,0,255); color:black;}")
# 		else:
# 			self.QueueSize.setStyleSheet("QLabel{background:rgba(0,0,0,0); color:black;}")
# 		self.QueueSize.setText("  Queue: %d  " % size)
# 		if self.LoggingData.text() == "Stop &logging":
# 			if self.PauseLoggingData.text() == 'Resume logging':
# 				self.FlushFile.setText("Log PAUSED")
# 				self.FlushFile.setStyleSheet("QLabel{background:Yellow; color:black;}")
# 			else:
# 				self.FlushFile.setText("Log ON")
# 				self.FlushFile.setStyleSheet("QLabel{background:LightGreen; color:black;}")
# 				self.FileSize.setText(GetFileSize(self.LoggingFilename))
# 			if BaseCamera.AnyCamera():
# 				if Globals.CameraThread.cameraError:
# 					self.Video.setText("Capture ERR")
# 					self.Video.setStyleSheet("QLabel{background:Red; color:white;}")
# 				elif self.CreateVideo.isChecked():
# 					self.Video.setText("Capture ON")
# 					self.Video.setStyleSheet("QLabel{background:LightGreen; color:black;}")
# 					self.VideoFileSize.setText(GetFileSize(self.VideoFilename))
# 					
# 					print (VideoFileSize, VideoFilename)
# 					
# 		else:
# 			self.FileSize.setText("")
# 			self.FlushFile.setText("Log OFF")
# 			self.Video.setText("Capture OFF" if BaseCamera.AnyCamera() else "No Video")
# 			self.VideoFileSize.setText("")
# 			self.Video.setStyleSheet("QLabel{background:Transparent; color:black;}")
# 			self.FlushFile.setStyleSheet("QLabel{background:Transparent; color:black;}")
# 		self.Date.setText(datetime.datetime.now().strftime('%x'))
# 		self.ExpName.setText(Globals.ExperimentName if len(Globals.ExperimentName) else "No Experiment created or selected")
# 		self.ExpName.setStyleSheet("color: #0000ff;")
# 		QTimer.singleShot(1000, self.AutoFlushFile)
	def closeEvent(self, event):
		if QMessageBox.question(self, 'Exit',
			"Exit %s?" % self.title, QMessageBox.Yes | 
			QMessageBox.No, QMessageBox.Yes) == QMessageBox.Yes:
			try:
				self.DataThread.Pause(False)
				self.CameraThread.Shutdown()
				Globals.msgqueue.put(("shutdown",0))
				self.DataThread.join()
			except Exception as e: print(e)
			if self.LabNotebook:
				self.LabNotebook.CloseLabNotebook()
			Globals.Preferences['window']['geometry'] = self.saveGeometry().data().decode('latin1')
			Globals.Preferences['window']['state'] = self.saveState().data().decode('latin1')
			if self.SavedLoggerSetup is not None:
				SavePreferences(self.SavedLoggerSetup)
			SaveCalibration(Globals.CALfile)
			SavePreferences(self.INIfile)	# Last thing to do!
			event.accept()
		else:
			event.ignore()  

if __name__ == '__main__':
	print("starting microLogger app...")
	val = -1
	Globals.app = QApplication(sys.argv)
	ex = App('microLogger', Globals.app)
	val = Globals.app.exec_()
	print("shutdown complete...")
	sys.exit(val)
