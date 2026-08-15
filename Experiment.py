#!/usr/bin/env python
# -*- coding: utf-8 -*-
'''
Experiment.py - a data logging application written in Python/tkinter
  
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
from	os					import *
from	io					import *
from	datetime			import *
from	functools 			import partial	# works better than lambda functions


from	PyQt5.QtCore		import *
from	PyQt5.QtGui			import *
from	PyQt5.QtWidgets		import *

from	Globals				import *
from 	ConfigFile			import *
from	LabNotebook			import *
from	Plot				import *

# class Experiment():
	# def __init__(self, parent=None, experiments = None):
		# self.parent = parent
		# self.experiments = experiments	# /home/pi/media/usb
		# self.experimentName = None		# MyExperiment
		# self.experimentPath = None
		# self.labNotebook = None
	# def setExperimentPath(self,path):
		# self.experimentPath = path
	# def newExperiment(self): 
		# #-- Open dialog, get new experiment name, then create all subdirectories 
		# return  self.experimentName if self.experimentName else "No experiment selected"
	# def isOpened(self):
		# return self.experimentName != None
	# def openExperiment(self):
		# self.closeExperiment()
		# '''
		# Use our own dialog here to list the valid experiments. Data such as
		# descrption information can be added here.
		# '''
		# # Check if /Setupfiles exists
		# dlg = OpenExperiment(self.parent,self.experimentPath)
		# if not dlg.exec_(): return
		# self.experimentName = dlg.Results()
		# if self.experimentName is None: return
		# Globals.ExperimentName = name
		# self.experimentPath = self.experiments + "/" + self.experimentName
		# self.dataLogPath = self.experimentPath + "/DataLogs"
		# self.configurationFilesPath = self.experimentPath + "/ConfigurationFiles"
		# self.screenshotsPath = self.experimentPath + "/Screenshots"
		# Plot.ScreenshotsPath = self.ScreenshotsPath
		# Plot.ScreenshotName = name
		# self.labNotebookPath = self.experimentPath + "/LabNotebook"
		# self.labNotebookName = self.labNotebookPath + "/" + self.experimentName + ".html"
		# self.defaultFilename = name
		# self.setWindowTitle(f"{self.title}: Experiment '{self.experimentName}'")
		# self.labNotebook = LabNotebook(self.app,f"Lab Notebook {self.experimentName}", 
			# self.labNotebookName,self.labNotebookPath)
		# self.SavedLoggerSetup = None
	# def closeExperiment(self):
		# Globals.ExperimentName = ""
		# if self.labNotebook:
			# self.labNotebook.CloseLabNotebook()
			# self.labNotebook = None
		# self.newExperimentPath = None
		# self.savedLoggerSetup = None
		# self.labNotebookPath = None
		# self.labNotebookName = None
		# # Set to defaults found in Preferences...
		# self.defaultFilename = Globals.DefaultFilename
		# self.dataLogPath = Globals.DefaultDataLogDir
		# self.configurationFilesPath = Globals.DefaultConfigurationFilesDir
		# self.screenshotsPath = Globals.DefaultScreenShotDir
		# Plot.ScreenshotsPath = Globals.DefaultScreenShotDir
		# Plot.ScreenshotName = Globals.DefaultScreenshotName
		# #self.parent.setWindowTitle(f"{self.title}{self.NoExperimentSelected}")
		# self.experimentName = None
	# def removeExperiment(self):
		# pass
	# def name(self):
		# return self.experimentName

'''
Dialogs to handle creating and selecting Experiments.
'''
'''
Override the editing functionality for the QTableWidget
'''
class ReadOnlyDelegate(QStyledItemDelegate):
	def createEditor(self, parent, option, index):
		return 
'''
Create a QTableWidget and do initial setups - meant for file and directory lists
'''	
class FilesTable(QTableWidget):
	def __init__(self, changed=None, dblClick = None, descHeader=True, helptext=None):
		super().__init__(0,3 if descHeader else 2)
		numcols = 3 if descHeader else 2
		header = ['Name','Last Modified']
		if descHeader: header.append("Description")
		self.setHorizontalHeaderLabels(header)
		self.horizontalHeader().setSectionResizeMode(numcols-1,QHeaderView.Stretch)
		self.horizontalHeader().setStretchLastSection(True) 
		self.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
		self.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
		self.setSelectionBehavior(QAbstractItemView.SelectRows)
		if helptext:
			self.setStatusTip(helptext)
			self.setToolTip(helptext)
		if changed: self.currentCellChanged.connect(changed)
		if dblClick: self.cellDoubleClicked.connect(dblClick)
		self.setAlternatingRowColors(True);
		self.setStyleSheet("alternate-background-color: white;background-color: aliceblue;")
		self.setFont(QFont("Piboto Light",11))
	def getName(self):
		row = self.currentRow()
		return None if row < 0 else self.item(row,0).text()
'''
Load configuration file lists under the experimentpath into the provided table
'''	
def LoadFilesIntoTable(self,table,experimentpath):
	lists = next(os.walk(experimentpath))[2]
	listsort = caseinsensitive_sort(lists)
	delegate = ReadOnlyDelegate(self)
	row = 0
	for name in listsort:
		fn, ext = os.path.splitext(name)
		if ext.lower() != ".msf": continue	# sanity check only.
		path = experimentpath + "/" + name
		try:
			dt = os.path.getmtime(path)
			datemod = datetime.datetime.fromtimestamp(dt).strftime(TimeStamp('filemodifiedtimestamp')) #'%m/%d/%Y %H:%M:%S')
		except OSError as err: datemod = ""
		table.insertRow(row)
		table.setItemDelegateForRow(row, delegate)	# NO EDITING!
		table.setItem(row, 0, QTableWidgetItem(name))
		table.setItem(row, 1, QTableWidgetItem(datemod))
		row = row + 1
	table.resizeColumnsToContents()	

class SaveAsSetupFile(QDialog):
	def __init__(self, parent, configurationfilepath, expName, expActive=True ):
		super().__init__()
		self.parent = parent
		self.configurationfilepath = configurationfilepath
		self.expName = expName

		maingrid = QGridLayout(self)
		maingrid.setColumnStretch(1,1000)
		self.resize(500, 400)
		if expActive:
			self.setWindowTitle(f"Save configuration file for experiment '{expName}'")
		else:
			self.setWindowTitle(f"Save configuration file - no experiment selected")

		maingrid.addWidget(QLabel("Looking in:"),0,0)	
		le = QLineEdit("")	
		if expActive:	le.setText(expName + "/ConfigurationFiles")
		else: le.setText(configurationfilepath)
		le.setReadOnly(True)
		maingrid.addWidget(le,0,1,1,-1)
		
		maingrid.addWidget(QLabel("Configuration filename:"),1,0)
		self.Name = SetupEdit(text="",callback=self.CheckEntry,helptext="Enter new configuration filename",
			grid=maingrid,row=1,col=1,width=-1,height=1)
		self.Name.setFocus()
		l = QLabel("No extension is necessary. A .msf extension will be automatically appended")
		l.setStyleSheet("color: blue");
		l.setWordWrap(True)
		l.setFont(QFont("Arial", 8))
		maingrid.addWidget(l,2,0,1,-1)
		
		maingrid.addWidget(QLabel("Existing configuration files:"),3,0,1,-1)
		self.table = FilesTable(changed=None, dblClick=self.DblClick,
			descHeader=False,helptext="<p>Existing <b>Configuration files</b></p><p><u>Mouse Dbl-Clk</u> to select filename")
		LoadFilesIntoTable(self,self.table,self.configurationfilepath)
		maingrid.addWidget(self.table,4,0,1,-1)

		self.bbox = QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel|QDialogButtonBox.Help) 
		AddHelpIcon(self.bbox)
		self.bbox.accepted.connect(self.accept)
		self.bbox.rejected.connect(self.reject)
		self.bbox.button(QDialogButtonBox.Help).clicked.connect(partial(WebHelp,"New Configuration.html"))
		self.bbox.button(QDialogButtonBox.Ok).setEnabled(False)
		maingrid.addWidget(self.bbox,11,0,1,-1)
	def accept(self):
		if os.path.exists(self.Results()):
			if QMessageBox.question(self, 'Overwrite configuration file',
				"Overwrite existing configuration file with new data?",
				QMessageBox.Yes|QMessageBox.No) == QMessageBox.Yes:
					super().accept()
		else: super().accept()
	#-----What about a click event?
	def DblClick(self,row,col):
		self.Name.setText(self.table.item(row,0).text())
		#-----Do they want to overwrite an existing file?
		self.accept()
	def CheckEntry(self,val):
		en = len(val) > 0 # and not os.path.isdir(self.experimentpath + "/" + val)
		self.bbox.button(QDialogButtonBox.Ok).setEnabled(en)
	def Results(self):
		filename, file_extension = os.path.splitext(self.Name.text())
		return self.configurationfilepath + "/" + filename + ".msf"

class OpenConfigurationFile(QDialog):
	def __init__(self, parent, configurationfilepath, expName, expActive=True ):
		super().__init__()
		self.parent = parent
		self.configurationfilepath = configurationfilepath
		self.experimentName = expName
		maingrid = QGridLayout(self)
		maingrid.setColumnStretch(1,1000)
		self.resize(500, 400)
		if expActive:
			self.setWindowTitle(f"Open configuration file for experiment '{expName}'")
		else:
			self.setWindowTitle(f"Open configuration file - no experiment selected")
		
		le = QLineEdit("")
		if expActive:	le.setText(expName + "/ConfigurationFiles")
		else: le.setText(configurationfilepath)
		le.setReadOnly(True)
		maingrid.addWidget(QLabel("Looking in:"),0,0)
		maingrid.addWidget(le,0,1,1,-1)
		
		maingrid.addWidget(QLabel("Select configuration file:"),1,0,1,-1)
		self.table = FilesTable(changed=self.Changed, dblClick=self.DblClick,
			descHeader=False,helptext="Configuration file list")
		LoadFilesIntoTable(self,self.table,self.configurationfilepath)
		maingrid.addWidget(self.table,2,0,1,-1)

		self.bbox = QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel|QDialogButtonBox.Help)
		AddHelpIcon(self.bbox)
		self.bbox.button(QDialogButtonBox.Ok).setEnabled(False)
		self.bbox.accepted.connect(self.accept)
		self.bbox.rejected.connect(self.reject)
		self.bbox.button(QDialogButtonBox.Help).clicked.connect(partial(WebHelp,"Open Configuration.html"))
		maingrid.addWidget(self.bbox,11,0,1,-1)
		
		self.table.selectRow(0)
	def Changed(self,row,col,prevrow,prevcol):
		self.bbox.button(QDialogButtonBox.Ok).setEnabled(True)
	def DblClick(self,row,col):		
		self.accept()
	def Results(self):
		row = self.table.currentRow()
		if row < 0: return None
		return self.configurationfilepath + "/" + self.table.item(row,0).text()

class NewExperiment ( QDialog ):
	def __init__(self, parent, experimentpath ):
		super().__init__()
		self.parent = parent
		self.experimentpath = experimentpath
		self.resize(500, 500)
		self.setWindowTitle("Create a New Experiment")

		grid = QGridLayout(self)
		grid.setRowStretch(5,200)
		grid.setRowStretch(7,1000)
		
		grid.addWidget(QLabel("Experiments located under:"),0,0)
		SetupEdit(text=self.experimentpath,helptext="Current experiment directory",
			grid=grid,row=0,col=1,width=-1,height=1,readonly=True)
		
		grid.addWidget(QLabel("Name of the new experiment:"),1,0,1,-1)	
		self.Name = SetupEdit(text="",callback=self.CheckEntry,helptext="Enter new (unique) experiment name",
			grid=grid,row=2,col=0,width=-1,height=1)
		self.Name.setFocus()
		txt = "This name will be used to create the directory where " \
			 "the Lab Notebook is stored and it " \
			 "will be used as the base filename for the Lab Notebook, DataLogs and Screenshots."
		l = QLabel(txt)
		l.setWordWrap(True)
		l.setStyleSheet("QLabel {font:'Arial'; font-size:10pt;}")
		grid.addWidget(l,3,0,1,-1)
		
		grid.addWidget(QLabel("Optional short description of the new experiment:"),4,0,1,-1)
		self.Description = SetupTextEdit(text="",helptext="(Optional) Enter a short description of the experiment",
			grid=grid,row=5,col=0,width=-1,height=1)

		grid.addWidget(QLabel("Existing experiments"),6,0,1,-1)	
		self.table = FilesTable(changed=None, dblClick=self.DblClick,descHeader=True,
			helptext="<p>Existing Experiments.</p><p><u>Mouse Dbl-Clk</u> to select experiment name and description</p>")
		LoadFoldersIntoTable(self,self.table,experimentpath)
		grid.addWidget(self.table,7,0,1,-1)
		
		self.bbox = QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel|QDialogButtonBox.Help)
		AddHelpIcon(self.bbox)
		self.bbox.accepted.connect(self.accept)
		self.bbox.rejected.connect(self.reject)
		self.bbox.button(QDialogButtonBox.Help).clicked.connect(partial(WebHelp,"New Experiment.html"))
		grid.addWidget(self.bbox,11,0,1,-1)
		self.CheckEntry("")
	def CheckEntry(self,val):
		en = len(val) > 0 and not os.path.isdir(self.experimentpath + "/" + val)
		self.bbox.button(QDialogButtonBox.Ok).setEnabled(en)
	def DblClick(self,row,col):
		txt = self.table.item(row,0).text()
		self.Name.setText(txt)
		self.CheckEntry(txt)
		self.Description.setText(self.table.item(row,2).text())
	def Results(self):
		return self.Name.text(), self.Description.toPlainText()
'''
Load directory lists under the experimentpath into the provided table
'''	
def LoadFoldersIntoTable(self,table,experimentpath):
	#--- Read list of valid experiment folders and put in table
	lists = next(os.walk(experimentpath))[1]
	listsort = caseinsensitive_sort(lists)
	delegate = ReadOnlyDelegate(self)
	i = 0
	for name in listsort:
		path = experimentpath + "/" + name
		try:
			dt = max(os.path.getmtime(root) for root,_,_ in os.walk(path))
			datemod = datetime.datetime.fromtimestamp(dt).strftime(TimeStamp('filemodifiedtimestamp')) #'%m/%d/%Y %H:%M:%S')
		except OSError as err: datemod = ""
		#--- Make sure this is a real Experiment - has the file and folders
		try:
			with open(path + "/Description.txt", 'r') as descFile:
				desc = descFile.read()
		except: continue # file not there! Ignore this path
		fnd = True
		for folder in ['LabNotebook', 'DataLogs', 'DataLogs/VideoFiles', 'Screenshots', 'ConfigurationFiles']:
			folder = path + "/" + folder
			fnd = fnd and os.path.exists(folder)
		if fnd:
			#--- seems ok, insert it into the table
			table.insertRow(i)
			table.setItemDelegateForRow(i, delegate)	# NO EDITING!
			table.setItem(i, 0, QTableWidgetItem(name))
			table.setItem(i, 1, QTableWidgetItem(datemod))
			table.setItem(i, 2, QTableWidgetItem(desc))
			i = i + 1
	table.resizeColumnsToContents()		

class OpenExperiment ( QDialog ):
	def __init__(self, parent, experimentpath ):
		super().__init__()
		self.parent = parent
		self.resize(650, 550)
		self.setWindowTitle("Open Experiment")
		self.experimentpath = experimentpath

		maingrid = QGridLayout(self)
		maingrid.setRowStretch(2,1000)
		maingrid.setRowStretch(4,300)
			
		maingrid.addWidget(QLabel("Experiments located under:"),0,0)
		SetupEdit(text=self.experimentpath,helptext="Current experiment directory",
			grid=maingrid,row=0,col=1,width=-1,height=1,readonly=True)
		
		maingrid.addWidget(QLabel("Select Experiment:"),1,0,1,-1)
		
		self.table = FilesTable(self.Changed,self.DblClick,True,
			helptext="<p>Experiment list</p><p><u>Mouse Dbl-Clk</u> to select experiment</p>")
		LoadFoldersIntoTable(self,self.table,self.experimentpath)
		maingrid.addWidget(self.table,2,0,1,-1)
		
		maingrid.addWidget(QLabel("Description:"),3,0,1,-1)
		self.Description = SetupTextEdit(text="",helptext="Short description of the experiment",
			grid=maingrid,row=4,col=0,width=-1,height=1,readonly=True)
		
		self.bbox = QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel|QDialogButtonBox.Help)
		AddHelpIcon(self.bbox)
		self.bbox.accepted.connect(self.accept)
		self.bbox.rejected.connect(self.reject)
		self.bbox.button(QDialogButtonBox.Help).clicked.connect(partial(WebHelp,"Open Experiment.html"))
		self.bbox.button(QDialogButtonBox.Ok).setEnabled(False)
		maingrid.addWidget(self.bbox,11,0,1,-1)
		
		self.table.selectRow(0)
	def Changed(self,row,col,prevrow,prevcol):
		self.Description.clear()
		name = self.table.item(row,0).text()
		self.Description.append(self.table.item(row,2).text())
		self.bbox.button(QDialogButtonBox.Ok).setEnabled(True)
	def DblClick(self,row,col):
		self.accept()
	def Results(self):
		row = self.table.currentRow()
		return None if row < 0 else self.table.item(row,0).text()
