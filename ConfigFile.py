#!/usr/bin/env python
# -*- coding: utf-8 -*-
'''
ConfigFiles.py - a data logging application written in Python3 and PyQt5
  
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
import 	os
import 	subprocess
import 	sys
import 	json
import 	configparser as ConfigParser

from	Globals	import *

def LoadPreferences ( filename ):
	print(f"loading configuration file...\n   -> {filename}")
	config = ConfigParser.ConfigParser()
	config.read(filename)

	if len(config.sections()) == 0:
		print ("   " + filename + " does not exist - creating file")
		SavePreferences(filename)	# Create default values
		return
		
	'''
	Version control on the INI file data
	Once the version is read, it can be used to set defaults for any new
	values that are not in the current version
	'''
	section = 'Version'
	try: Globals.Version = json.loads(config[section]['Version'])
	except: Globals.Version = None
	try:
		if Globals.Version is None or Globals.AllowedVersion > Globals.Version or Globals.Version > Globals.ReleaseVersion:
			raise Exception(f"Configuration file version {Globals.Version} does not match expected version {Globals.ReleaseVersion}.")
			
		def JSONload(configItem,default,UseDefaultOnVersionMismatch=False):
			if UseDefaultOnVersionMismatch and (Globals.AllowedVersion > Globals.Version or Globals.Version > Globals.ReleaseVersion):
				print(f"   Version mismatch on configuration item {section}[{configItem}]...using default value: {default}")  
				return default
			try:	val = json.loads(config[section][configItem])
			except:	
				print(f"   Error loading configuration item {section}[{configItem}]...using default value: {default}")  
				val = default
			return val
			
		section = 'Preferences'
		Globals.Preferences = json.loads(config[section]['Preferences'])
		
		# Globals.DefaultExperimentsDirectory = JSONload('DefaultExperimentsDirectory',Globals.DefaultExperimentsDirectory)
		Globals.DefaultExperimentsDirectory = json.loads(config[section]['DefaultExperimentsDirectory'])
		Globals.DefaultExperimentsDirectory = json.loads(config[section]['DefaultExperimentsDirectory'])
		Globals.DefaultScreenShotDir = json.loads(config[section]['DefaultScreenShotDir'])
		Globals.DefaultConfigurationFilesDir = json.loads(config[section]['DefaultConfigurationFilesDir'])
		Globals.DefaultDataLogDir = json.loads(config[section]['DefaultDataLogDir'])
		Globals.DefaultVideoFilesDir = json.loads(config[section]['DefaultVideoFilesDir'])
		
		Globals.DefaultScreenshotName = json.loads(config[section]['DefaultScreenshotName'])
		Globals.DefaultScreenshotFormat = json.loads(config[section]['DefaultScreenshotFormat'])
		Globals.DefaultFilename = json.loads(config[section]['DefaultFilename'])
		Globals.DefaultLabNotebookName = json.loads(config[section]['DefaultLabNotebookName'])
		
		Globals.DefaultTimestampFormat = json.loads(config[section]['DefaultTimestampFormat']).replace("&","%")
		Globals.ScreenshotTimestamp = json.loads(config[section]['ScreenshotTimestamp'])
		Globals.LoggingTimestamp = json.loads(config[section]['LoggingTimestamp'])
		Globals.AutoCreateNewLogFile = json.loads(config[section]['AutoCreateNewLogFile'])
		Globals.DefaultTheme = json.loads(config[section]['DefaultTheme'])
		
		section = "Display"
		
		Globals.PlotInfo = json.loads(config[section]['PlotInfo'])
		Globals.PlotAutoScale = json.loads(config[section]['PlotAutoScale'])    
		Globals.ArrangePlotsInRows = json.loads(config[section]['ArrangePlotsInRows']) 
		Globals.ScrollRightToLeft = json.loads(config[section]['ScrollRightToLeft']) 
		Globals.DisplayUpdateRate = json.loads(config[section]['DisplayUpdateRate']) 
		Globals.SavePlotLength = json.loads(config[section]['SavePlotLength']) 
		Globals.XAxisTimePeriod = json.loads(config[section]['XAxisTimePeriod']) 
		
		section = "BasicControls"
		
		Globals.ChannelGains = json.loads(config[section]['ChannelGains']) 
		Globals.ADCChannelNames = json.loads(config[section]['ADCChannelNames']) 
		Globals.ADCInputList = json.loads(config[section]['ADCInputList']) 
		Globals.SampleRate = json.loads(config[section]['SampleRate']) 

		section = "Calibration"

		Globals.Vref = json.loads(config[section]['Vref']) 
		
		section = "Video"
		Globals.VideoInfo = json.loads(config[section]['VideoInfo'])
		
		print("   -> complete")
	except (KeyError, Exception) as ex:
		QMessageBox.critical(None,"Configuration File Error",
				f"<p><span style='color: red'><b>Exception reading configuration file.</b></span></p>"
				f"<p>Exception: {ex}</p><p>Overwriting the configuration file with default values</p",QMessageBox.Ok)
		if os.path.exists(filename): os.remove(filename)
		SavePreferences(filename)	# Create default values

def SavePreferences ( filename ):
	config = ConfigParser.ConfigParser()
	config.read(filename)

	if len(config.sections()) == 0:
		config['Version'] = {}
		config['Preferences'] = {}
		config['Display'] = {}
		config["BasicControls"] = {}
		config["Calibration"] = {}
		config["Video"] = {}

	section = 'Version'
	config[section]['Version'] = json.dumps(Globals.ReleaseVersion)

	section = 'Preferences'
	
	config[section]['Preferences'] = json.dumps(Globals.Preferences,indent=3)
	config[section]['DefaultExperimentsDirectory'] = json.dumps(Globals.DefaultExperimentsDirectory)
	config[section]['DefaultScreenShotDir'] = json.dumps(Globals.DefaultScreenShotDir)
	config[section]['DefaultConfigurationFilesDir'] = json.dumps(Globals.DefaultConfigurationFilesDir)
	config[section]['DefaultDataLogDir'] = json.dumps(Globals.DefaultDataLogDir)
	config[section]['DefaultVideoFilesDir'] = json.dumps(Globals.DefaultVideoFilesDir)
	
	config[section]['DefaultScreenshotName'] = json.dumps(Globals.DefaultScreenshotName)
	config[section]['DefaultScreenshotFormat'] = json.dumps(Globals.DefaultScreenshotFormat)
	config[section]['DefaultFilename'] = json.dumps(Globals.DefaultFilename)
	config[section]['DefaultLabNotebookName'] = json.dumps(Globals.DefaultLabNotebookName)
	
	config[section]['DefaultTimestampFormat'] = json.dumps(Globals.DefaultTimestampFormat.replace("%","&"))
	config[section]['ScreenshotTimestamp'] = json.dumps(Globals.ScreenshotTimestamp)
	config[section]['LoggingTimestamp'] = json.dumps(Globals.LoggingTimestamp)
	config[section]['AutoCreateNewLogFile'] = json.dumps(Globals.AutoCreateNewLogFile)
	config[section]['DefaultTheme'] = json.dumps(Globals.DefaultTheme)
	
	section = "Display"

	config[section]['PlotInfo'] = json.dumps(Globals.PlotInfo,indent=3)
	config[section]['PlotAutoScale'] = json.dumps(Globals.PlotAutoScale)
	config[section]['ArrangePlotsInRows'] = json.dumps(Globals.ArrangePlotsInRows)
	config[section]['ScrollRightToLeft'] = json.dumps(Globals.ScrollRightToLeft)
	config[section]['DisplayUpdateRate'] = json.dumps(Globals.DisplayUpdateRate)
	config[section]['SavePlotLength'] = json.dumps(Globals.SavePlotLength)
	config[section]['XAxisTimePeriod'] = json.dumps(Globals.XAxisTimePeriod)
	
	section = "BasicControls"
	
	config[section]['ChannelGains'] = json.dumps(Globals.ChannelGains)
	config[section]['ADCChannelNames'] = json.dumps(Globals.ADCChannelNames)
	config[section]['ADCInputList'] = json.dumps(Globals.ADCInputList)
	config[section]['SampleRate'] = json.dumps(Globals.SampleRate)

	section = "Calibration"

	config[section]['Vref'] = json.dumps(Globals.Vref)
	
	section = "Video"
	config[section]['VideoInfo'] = json.dumps(Globals.VideoInfo,indent=3)

	SaveConfigFile(filename, config )

def SaveConfigFile ( filename, config ):
	print(f"writing configuration file...")
	print(f"   -> {filename}")
	try:
		with open(filename, 'w+') as configfile:
			config.write(configfile)
		'''
		Now change its permissions so it can be edited by anyone
			sudo chmod a+w microLogger.INI
		If we're saving a setup, then the Path is already there
		'''
		if len(os.path.dirname(filename)) == 0:	# microLogger.INI file
			path = os.path.dirname(os.path.abspath(__file__)) + '/' + filename
		else:
			path = filename
		print(f"   -> setting configuration file permissions to (a+w)")
		path = "'" + path + "'"	# just in case there are spaces in the path
		os.system(f'sudo chmod a+w {path}')
	except Exception as ex: 
		QMessageBox.critical(None,"Exception",
				f"<p><span style='color: red'><b>Exception saving configuration file.</b></span></p>"
				f"<p>Exception: {ex}</p><p>Configuration file not saved",QMessageBox.Ok)		
		print(f"   -> Exception: {ex}")
