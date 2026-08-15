#!/usr/bin/env python
# -*- coding: utf-8 -*-
'''
AboutDialog.py - a data logging application written in Python/tkinter
  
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

class TimeStampDialog ( QDialog ):
	'''
	Main Dialog Handler for the TimeStamp Dialog
	'''
	def __init__(self, parent, title, CurrentTimeStamp ):
		QDialog.__init__(self,flags=Qt.Dialog)
		self.parent = parent
		self.title = title
		self.setWindowTitle(title)
		self.resize(450,200)
		self.CurrentTimeStamp = CurrentTimeStamp

		self.FormatError = False
		
		self.MainGrid = QGridLayout(self)
		
		gb = QGroupBox("Set the Date-Time format")
		
		layout = QFormLayout(gb)
		self.TimeStamp = QLineEdit(self.CurrentTimeStamp)
		self.TimeStamp.textChanged.connect(self.Changed)
		s = "Edit the Time Stamp format"
		self.TimeStamp.setStatusTip(s)
		self.TimeStamp.setToolTip(s)
		layout.addRow(QLabel("Timestamp format:"),self.TimeStamp)

		self.TimestampLabel = QLabel(datetime.datetime.now(). \
				   strftime(self.CurrentTimeStamp))
		self.TimestampLabel.setStyleSheet("QLabel{color:blue;}")
		layout.addRow(QLabel("Resulting Date-Time:"),self.TimestampLabel)
		
		self.MainGrid.addWidget(gb,0,0,1,-1)

		self.MainGrid.addWidget(HorzLine(),9,0)
		self.MainGrid.setRowStretch(9,1000)
        
		bbox = QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Help)
		AddHelpIcon(bbox)
		bbox.accepted.connect(self.checkAccept)
		bbox.clicked.connect(self.Clicked)
		self.MainGrid.addWidget(bbox,10,0,1,-1)
				
		self.UpdateTimestamp()
	def Clicked(self,button):
		if button.text() == "Help":
			WebHelp('Set file timestamp.html')
	def Changed(self,text):
		try:
			if len(text) == 0: raise
			self.TimestampLabel.setText(datetime.datetime.now().strftime(text))
			self.TimestampLabel.setStyleSheet("QLabel{color:blue;}")
			self.TimeStamp.setStyleSheet("QLineEdit{color:black; background:transparent;}")
			self.CurrentTimeStamp = text
			self.FormatError = False
		except:
			self.TimestampLabel.setText("Error in Format")
			self.TimeStamp.setStyleSheet("QLineEdit{color:white; background:red;}")
			self.TimestampLabel.setStyleSheet("QLabel{color:red;}")
			self.FormatError = True
	def UpdateTimestamp ( self ):
		self.Changed(self.TimeStamp.text())
		QTimer.singleShot(1000,self.UpdateTimestamp)
	def checkAccept(self):
		if not self.FormatError: self.accept() 
