#!/usr/bin/env python
# -*- coding: utf-8 -*-
'''
RPI Connectors.py - a data logging application written in Python/tkinter
  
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

class RPIConnectorDialog ( QDialog ):
	'''
	Main Dialog Handler for the TimeStamp Dialog
	'''
	def __init__(self, parent, title ):
		QDialog.__init__(self,flags=Qt.Dialog)
		self.parent = parent
		self.title = title
		self.setWindowTitle(title)
		self.initUI()
	def initUI(self):
		self.resize(400,500)
		self.MainGrid = QGridLayout()
		l = QLabel("")
		l.setToolTip("RPI GPIO Connector")
		self.MainGrid.addWidget(l,0,0,1,-1)
		self.MainGrid.setRowStretch(0,1000)
		scaledPM = QPixmap('Assets/Header.jpg').scaled(l.size(),Qt.KeepAspectRatio)
		l.setPixmap(scaledPM)
		#
		#-----
		bbox = QDialogButtonBox(QDialogButtonBox.Ok)
		bbox.accepted.connect(self.accept)
		self.MainGrid.addWidget(bbox,11,0)

		self.setLayout(self.MainGrid)
