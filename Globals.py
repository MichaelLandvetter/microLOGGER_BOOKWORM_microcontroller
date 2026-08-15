#!/usr/bin/env python
# -*- coding: utf-8 -*-
'''
Globals.py - a data logging application written in Python3 and PyQt5
  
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

from	PyQt5.QtCore		import *
from	PyQt5.QtGui			import *
from	PyQt5.QtWidgets		import *

from 	pyqtgraph import PlotWidget, plot, ViewBox
import	pyqtgraph.exporters
import 	pyqtgraph as pg

class Globals:
	'''
	--------------------------------------------------------------------
	These are NOT stored in the INI file
	'''
	# Added for h264 to mp4 conversions
	VideoFilename = None
	ConvertH264ToMp4 = False
	AskBeforeConversion = True
	
	# Source Code AllowedVersion <= ConfigFile Version <= Source Code ReleaseVersion
	ReleaseVersion = 0.85 	# Latest version we allow for config file 
	AllowedVersion = 0.7	# Earliest version we allow for config file
	
	ConfigurationNotes = ""	# Write at top of config file before variables....
	app = None				# the main QApplication
	mainWindow = None
	Timer = None			# Main display timer
	'''
	The data acqusition process. The msgqueue allows us to pass variably
	sized data lists to the data acq process thru a queue
	'''
	DataThread = None		# The separate process for data acq
	msgqueue = None			# multiprocessing.Queue() for passing messages		
	CameraThread = None		# Video capture class
							# Either a PiCameraThread or WebcamThread or NullCamera
	'''
	Plotting the graphs in the main window
	'''
	PlotWindow = None		# Widget holding all of the PlotWidgets
	PlotWidgets = []		# List of plots from main
	PlotLines = []			# Access to all of the plot lines
	
	CurrentTimestamp = None	# Used to sync logging data to Lab Notebook
	
	ChannelsTab = None		# The channels tab on the main control pane
	DisplayTab = None		# The display tab on the main control pane

	ExperimentName = ""
	ExperimentNameInVideo = ""
	
	CALfile = None
	InputList = ["A1-1","GND",1]
	'''
	--------------------------------------------------------------------
	'''
	'''
	Used everywhere. Unless otherwise specified, ALL of these are stored
	in the INI file. See ConfigFile.py
	'''
	# Globals.AllowedVersion <= Globals.Version <= Globals.ReleaseVersion
	Version = 0.1				# Read from INI file 
	'''
	--- Plot information (i.e., the eight possible channel plots) ------
	'''
	PlotInfo = { 
		'theme' : 'light',
		'title' : {'font' : 'PibotoLt,12,-1,5,75,0,0,0,0,0,Bold', 'color' : '#ff7d7d7d', 
					'smallcaps' : False, 'inside' : False, 'alpha' : 128 },
		'axis' : {'font' : 'PibotoLt,8,-1,5,75,0,0,0,0,0,Bold', 'color' : '#ff9e9e9e'},
		'cursor' : {'enabled' : False, 'color' : '#80FF0000', 'font' : 'Piboto,10,-1,5,75,0,0,0,0,0,Bold', 
					'postextclr' : '#FF0000FF', 'negtextclr' : '#FFFF0000',
					'showtext' : False, 'linestyle' : Qt.DotLine, 'width' : 1}, 
		'grid' : {'color' : '#ffbebebe', 'alpha' : 100},
		'yaxisprec' : {'auto' : 3, 'fixed' : 4},
		'timeformat' : 0,	# 0 = 24 hr time, 1 = 12 hr time AM/PM, 3 = deltatime sec, 4 = deltatime H:M:S
		'plot' : 
			{ 'name'  : ['CHANNEL 1', 'CHANNEL 2','CHANNEL 3','CHANNEL 4',
						'CHANNEL 5','CHANNEL 6','CHANNEL 7','CHANNEL 8'],
			'gains' : [1,1,1,1,1,1,1,1],
			'yaxis' : [ {'text' : 'Volts', 'units' : 'V'},
						{'text' : 'Volts', 'units' : 'V'}, 
						{'text' : 'Volts', 'units' : 'V'}, 
						{'text' : 'Volts', 'units' : 'V'}, 
						{'text' : 'Volts', 'units' : 'V'}, 
						{'text' : 'Volts', 'units' : 'V'}, 
						{'text' : 'Volts', 'units' : 'V'}, 
						{'text' : 'Volts', 'units' : 'V'}],
			# [min,max] range - If not None, fix range to these numbers 
			'range' : [None,None,None,None,None,None,None,None], 
			'linecolor' : ['#FF0000', '#0000FF', '#FF00FF', '#55aa7f',
						   '#ffaa00', '#000000', '#800080', '#0080FF' ], 
			'linestyle' : [Qt.SolidLine,Qt.SolidLine,Qt.SolidLine,Qt.SolidLine,
						   Qt.SolidLine,Qt.SolidLine,Qt.SolidLine,Qt.SolidLine], 
			'linewidth' : [1,1,1,1,1,1,1,1],
			'symbol' : [None,None,None,None,None,None,None,None],
			'symbolsize' : [15,15,15,15,15,15,15,15], 
			'symbolcolor' : [None,None,None,None,None,None,None,None],
			'grids' : [[True,True],[True,True],[True,True],[True,True],[True,True],[True,True],[True,True],[True,True]],
			'autovisibleonly' : [True,True,True,True,True,True,True,True],
			'math' : {
				#-- Do we have a plot line for the AVG and RMS plots?
				'filter' : [("",5),("",5),("",5),("",5),("",5),("",5),("",5),("",5)],
				'min' : { 'enabled' : [False,False,False,False,False,False,False,False],
						  'peninfo' : { 'color' : 'gray', 'width' : 1, 'style' : Qt.SolidLine }
						},
				'max' : { 'enabled' : [False,False,False,False,False,False,False,False],
						  'peninfo' : { 'color' : 'gray', 'width' : 1, 'style' : Qt.SolidLine }
						},
				'avg' : { 'enabled' : [False,False,False,False,False,False,False,False],
						  'peninfo' : { 'color' : 'gray', 'width' : 1, 'style' : Qt.SolidLine }
						},
				'rms' : { 'enabled' : [False,False,False,False,False,False,False,False],
						  'peninfo' : { 'color' : 'gray', 'width' : 1, 'style' : Qt.SolidLine }
						},
				},
			}
		}
	'''
	-------------------- Video related stuff --------------------
	'''		
	VideoInfo = { 
		'camera' : 'picamera',		# 'picamera', 'webcam', or None
									# Note that this will be ignored if video not available
									# i.e. neither Picamera or Webcam are found
		'enabled' : True,			# Capture video when data logging
									# Menu item is disabled if no video sources or no video source selected
		'picamera' : 
			{
			'vflip' : False,
			'hflip' : False,
			'meteringmode' : 'average',
			'exposuremode' : 'auto',
			'size' : 'VGA: (640x480)', 
			'fps' : 30,
			'brightness' : 50, 		# 0 - 100		
			'contrast' : 0,			# -100 - 100	
			'saturation' : 0,
			'sharpness' : 0,
			'codec' : 'h264',		# default codec or 'mjpeg'
			'h264' : 
				{
				'profile' : 'high',
				'level' : '4',
				'intraperiod' : None,	
				'intrarefresh' : None,
				'inlineheaders' : True,
				'sei' : False,
				'spstiming' : False,
				'motionoutput' : None,	# or a filename to contain motion data
				'bitrate' : 17000000,	# based on quality, level, etc...
				'quality' : 25,			# minval and maxval are 10 - 40  --- 10 best? 20-25 is usual
										# 0 is special case for a 'reasonable' quality	
				},
			'mjpeg' : 
				{
				'bitrate' : 10000000,	# Based on codec type, quality, level, etc...
				'quality' : 60,			# minval and maxval are 1 - 100 ---- where 100 is best?	
										# 0 is special case for a 'reasonable' quality	
				},
			'preview' : 
				{
				# This is the video overlay for picamera
				'visible' : True,
				'location' : 'top left',
				'maxwidth' : 300,
				'alpha' : 100,
				},
			},
		'webcam':
			{
			# what can go here??
			'requestedsize' : 'VGA: (640x480)',
			'requestedfps' : 30,
			'preview' : 
				{
				'visible' : True,
				# This would be VERY slow if shown while recording...
				'showwhilerecording' : False,
				},			
			},
		'annotation' :
			{
			# make this at higher level for Webcam and picamera
			# only textsize is affected...
			'visible' : True,
			'textcolor' : 255,
			'textsize' : 30,
			'textsizewebcam' : 16,		# point size??
			'textbackground' : None,	# rgb ... '#00FF00'
			'timer' : True,
			'timerformat' : "0.2f",
			'framenumbers' : False,
			'experimentname' : False,
			'filename' : False,
			'wallclock' : False,		# overlay wall-clock time from companion timestamps CSV
			'text' : "",
			'initaltext' : [],			# array of text lines to show before data collection starts
			'showeachtextfor' : 3		# delay on each initialtext line
			},		
		}	
	'''
	-------------------- Plot Display related stuff --------------------
	'''
	PlotAutoScale = True
	ArrangePlotsInRows = True
	ScrollRightToLeft = True
	DisplayUpdateRate = 20
	SavePlotLength = 60.0		# seconds
	XAxisTimePeriod = 15		# seconds
	'''
	-------------------- Basic Controls Related Stuff ------------------
	'''
	SampleRate = 50
	'''
	The programmed gain value for each channel (default is 1)
	'''
	ChannelGains = [1, 1, 1, 1, 1, 1, 1, 1]
	'''
	The valid gain values for each channel that are displayed in the dropdown list
	'''
	ADCValidGains = ['1', '2', '4', '8', '16', '32', '64']
	CommonADCGain = False   # The same gain is applied to all channels
	
	'''
	--------------------------------------------------------------------
				TODO - FUTURE ENHANCEMENT
				
	Allow the user to elect an ADC board module and dynamically load it.
	The module would handle ALL of the data acqusition and add the data
	to the queue for plotting.
	
	Funtions:
	getADCBoardInfo		getter only
		Property that returns an ADCBoardInfo dictionary
		Format of a standard ADCBoardInfo dictionary returned from the module
		contains information for setting up the user interface
		
	setChannelInfo 		getter and setter
		Gets or sets the ADCChannelInfo dictionary
		
	pause				getter or setter
		If True, then pause the module data acqusition thread
		if False, the thread is running
	'''
	ADCBoardInfo = { 'name':'Name of the board', 'pn':'Part number',
        'modulename':'Name of python module', 'version':'version string',
        'gains': [1,2,4,8,16,32,64], 'defaultgain' : 1, 'CommonGains':False,
        'defaultoff':'None',	# Value in list that denotes a 'not selected / ignore' value
        'defaultlo':'GND',		# Will always select this item when HI = DefaultOFF value
        'delays' : { 'muxsettle' : 1, 'syncpwrdwn' : 1, 'adccslow' : 1 },
        # If length of list is < 8, then dont add those to the screen
        'channels' : [ {'ID':0, 'HI': ['None','IN0','IN1','IN2','IN3','IN4','IN5','IN6','IN7','GND'],
                        'LO': ['IN0','IN1','IN2','IN3','IN4','IN5','IN6','IN7','GND'], },
                       {'ID':1, 'HI': ['None','IN0','IN1','IN2','IN3','IN4','IN5','IN6','IN7','GND'],
                        'LO': ['IN0','IN1','IN2','IN3','IN4','IN5','IN6','IN7','GND'], },
                       {'ID':2, 'HI': ['None','IN0','IN1','IN2','IN3','IN4','IN5','IN6','IN7','GND'],
                        'LO': ['IN0','IN1','IN2','IN3','IN4','IN5','IN6','IN7','GND'], },
                       {'ID':3, 'HI': ['None','IN0','IN1','IN2','IN3','IN4','IN5','IN6','IN7','GND'],
                        'LO': ['IN0','IN1','IN2','IN3','IN4','IN5','IN6','IN7','GND'], },
					   {'ID':4, 'HI': ['None','IN0','IN1','IN2','IN3','IN4','IN5','IN6','IN7','GND'],
                        'LO': ['IN0','IN1','IN2','IN3','IN4','IN5','IN6','IN7','GND'], },
                       {'ID':5, 'HI': ['None','IN0','IN1','IN2','IN3','IN4','IN5','IN6','IN7','GND'],
                        'LO': ['IN0','IN1','IN2','IN3','IN4','IN5','IN6','IN7','GND'], },
                       {'ID':6, 'HI': ['None','IN0','IN1','IN2','IN3','IN4','IN5','IN6','IN7','GND'],
                        'LO': ['IN0','IN1','IN2','IN3','IN4','IN5','IN6','IN7','GND'], },
                       {'ID':7, 'HI': ['None','IN0','IN1','IN2','IN3','IN4','IN5','IN6','IN7','GND'],
                        'LO': ['IN0','IN1','IN2','IN3','IN4','IN5','IN6','IN7','GND'], },                        
                    ],
        'samplerates': [1,2,5,10,20,25,50,100,200] # Valid samples per second
        }
	# Structure passed back to module about what channels are to be read
	ADCChannelInfo = [ {'ID':1, 'HI':'IN0', 'LO':'GND', 'Gain':1, },
                       {'ID':4, 'HI':'IN2', 'LO':'IN1', 'Gain':2, },
                       {'ID':5, 'HI':'GND', 'LO':'IN7', 'Gain':16, },
                       # All unused channels are not read - or are ignored when
                       # passing the data back to the main program for
                       # plotting (i.e., using the queue)
                     ]        
	ADCChannelIDs = ['CH0', 'CH1', 'CH2', 'CH3', 'CH4', 'CH5', 'CH6', 'CH7']
					 
	'''
	This shows the assignment of the channels
	0xFF (255) = not used.  TODO: 0xC0 = Disabled - need to implement
	This MUST be written to the INI file
	Default Channel 0 to GND (0x8)
	'''
	ADCInputList = [8, 255, 255, 255, 255, 255, 255, 255]
	'''
	--------------------------------------------------------------------
	These next three don't really have to be written to the INI file
	since they can be built based on ADCInputList and ADCNames
	
	ADCInputs is the list of MUX inputs sent to the Thread
	Build by: BasicControls.ADCInputs = [x for x in BasicControls.ADCInputList if x < 255]
	'''
	ADCInputs = []
	SingleEnded = []
	'''
	List of MUX Channel names written to the log file
	Build by: BasicControls.ADCInputNames = [x for i, x in enumerate(BasicControls.ADCNames) if BasicControls.ADCInputList[i] < 255]
	'''
	ADCInputNames = []
	'''
	Finally, the plots that are active can be obtained by:
	plots = [i for i, val in enumerate(BasicControls.ADCInputList) if val < 255]
	'''
	CurrentPlots = []
	'''
	------------------------- Preferences Stuff ------------------------
	'''
	Preferences = {
		'window' : {
			'geometry' : None,
			'state' : None,
			'statusbar' : True,
			'maingrid' : True,
			'capturetoolbar' : True,
			'simpleview' : True,		# NEW
		},
		'experiments' : {
			'newexperimentpath' : None,
		},
		'default' : {
			'experimentsdir' : "/home/pi/Documents",	# all experiments stored under here
			'configurationfilesdir' : "/home/pi/Documents",		# if NO experiment is selected
			'datalogdir' : "/home/pi/Documents",		# if NO experiment is selected
			'videofilesdir' : "/home/pi/Documents",
			'screenshotdir' : "/home/pi/Pictures",		# if NO experiment is selected
			'screenshotname' : "microLogger",
			'screenshotformat' : "PNG",
			'filename' : "microLogger",
			'labnotebookname' : "microLogger",
			'timestampformat' : "&Y-&m-&d_&H-&M-&S",		# Need to format for ConfigFile
															# replace & with % when using to format
			'filemodifiedtimestamp' : '&d/&m/&Y &H:&M:&S',
			'screenshottimestamp' : True,					# ALWAYS WILL BE TRUE
			'loggingtimestamp' : True,
			'autocreatenewlogfile' : True,		# NOT NEEDED? - If exists, user prompted for new filename
			'theme' : 'qt5ct-style',
		},
		'plotting' : {
			'plotautoscale' : True,
			'arrangeplotsinrows' : True,
			'scrollrighttoleft' : True,
			'displayupdaterate' : 20,
			'saveplotlength' : 60.0,	# seconds
			'xaxistimeperiod' : 15,		# seconds
			'samplerate' : 50.0,
		},
		'logging' : {
			'additionalheaderline' : "",
			'addsetupfilenametoheader' : False,
			'autosaverate' : 10.0,				# in seconds - NEW FOR VERSION 0.2
			'addstartlogentry' : True,			# in seconds - NEW FOR VERSION 0.2
			'addmeasurementsetup' : False,
			'addendlogentry' : True,			# in seconds - NEW FOR VERSION 0.2
		},
		'editor' : {
			'tabstopsize' : 30,			# in pixels
			'savefilerate' : 10,		# in seconds
			'customdateformat' : "&Y-&m-&d-&H:&M:&S",	# Need to format for ConfigFile
		},
	}
	
	# Create an 'Experiments' folder underneath this...
	DefaultExperimentsDirectory = "/home/pi/Documents"
	DefaultConfigurationFilesDir = "/home/pi/Documents"
	DefaultDataLogDir = "/home/pi/Documents"
	DefaultVideoFilesDir = "/home/pi/Documents"
	DefaultScreenShotDir = "/home/pi/Pictures"
	DefaultScreenshotName = "microLogger"
	DefaultScreenshotFormat = "PNG"
	DefaultFilename = "microLogger"
	DefaultLabNotebookName = "microLogger"
	DefaultTimestampFormat = "%Y-%m-%d_%H-%M-%S"	# Need to format for ConfigFile
	ScreenshotTimestamp = True		# ALWAYS WILL BE TRUE
	LoggingTimestamp = True
	AutoCreateNewLogFile = True		# NOT NEEDED? - If exists, user prompted for new filename
	DefaultTheme = 'qt5ct-style'
	AddEndLogEntry = False			# in seconds - NEW FOR VERSION 0.2
	'''
	--------------------- Hardware specific stuff ----------------------
	ADC type(s), SPI - CS, etc, I2C address, etc
	Number of bits, min/max input range, numbr of channels, etc.
	Calibration stuff
	'''
	# Hardware related
	# MaxInputsOnADC = 8		# Duplicate...???
	# MAX_ADC_INPUTS	= 8
	# Vref = 2.5				# The current VRef value obtained thru calibration
	# UsesSPI = True
	# UsesI2C = False
	# I2CAddress = None
