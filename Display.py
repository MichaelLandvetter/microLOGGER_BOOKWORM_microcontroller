#!/usr/bin/env python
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
'''

from	PyQt5.QtCore		import *
from	PyQt5.QtGui			import *
from	PyQt5.QtWidgets		import *

from	Globals				import *

class Display ( QWidget ):
	def __init__(self, parent ):
		super().__init__()
		self.parent = parent
		self.initUI()
	def initUI(self):
		self.MainGrid = QGridLayout()
		
		self.MainGrid.addWidget(QLabel("Display Update Rate and Plot Retention"),0,0,1,-1)
		self.MainGrid.addWidget(QLabel("Display Update Rate:"),1,0)
		self.UpdateRate = QComboBox()
		self.UpdateRate.addItems(['1', '2', '5', '10', '20'])
		self.UpdateRate.currentIndexChanged.connect(self.UpdateRateChanged)
		s = "Change <b>Display Update</b> rate"
		self.UpdateRate.setStatusTip(s)
		self.UpdateRate.setToolTip(s)
		self.MainGrid.addWidget(self.UpdateRate,1,1)
		self.MainGrid.addWidget(QLabel("updates per second"),1,2)
		s = "NOTE: The actual display update rate will be affected by the number" \
			" of plot lines, the amount of data being plotted, and the screen size."
		l = QLabel(s)
		l.setStyleSheet("border: 1px solid gray; border-radius: 4px; color: blue");
		l.setWordWrap(True)
		l.setFont(QFont("Arial", 10))
		self.MainGrid.addWidget(l,2,0,1,-1)
		
		self.MainGrid.addWidget(QLabel("Length of Plot Data:"),3,0)
		self.SavePlotLength = QComboBox()
		self.SavePlotLength.addItems(['30.0', '40.0', '50.0', '60.0', '70.0', '80.0', 
			'90.0', '100.0', '120.0', '140.0', '160.0', '180.0', '200.0', '220.0', '240.0'])
		self.SavePlotLength.currentIndexChanged.connect(self.SavePlotLengthChanged)
		s = "Change the amount of <b>data to retain</b> for plotting"
		self.SavePlotLength.setStatusTip(s)
		self.SavePlotLength.setToolTip(s)
		self.MainGrid.addWidget(self.SavePlotLength,3,1)
		self.MainGrid.addWidget(QLabel("seconds of data"),3,2)
		s = "This value determines the number of seconds of plot data that is saved " \
			"and available for plotting. Note that a larger number consumes more memory " \
			"and may slow down the plot updates."		
		l = QLabel(s)
		l.setStyleSheet("border: 1px solid gray; border-radius: 4px; color: blue");
		l.setWordWrap(True)
		l.setFont(QFont("Arial", 10))
		self.MainGrid.addWidget(l,4,0,1,-1)
		
		self.MainGrid.addWidget(QLabel("X Axis Time Range"),5,0)
		self.XAxisRange = QComboBox()
		self.XAxisRange.addItems(['5', '10', '15', '20', '25', '30', 
			'35', '40', '45', '50', '55', '60', '70', '80', '90'])
		self.XAxisRange.currentIndexChanged.connect(self.XAxisRangeChanged)
		s = "Change the <b>X axis range</b> for plotting"
		self.XAxisRange.setStatusTip(s)
		self.XAxisRange.setToolTip(s)
		self.MainGrid.addWidget(self.XAxisRange,5,1)
		self.MainGrid.addWidget(QLabel("seconds"),5,2)
		#-----
		self.MainGrid.addWidget(QLabel("Plot Scroll direction"),6,0)
		self.ScrollRight = QRadioButton("Left to Right")
		s = "<b>Left</b> to <b>Right</b> scrolling"
		self.ScrollRight.setStatusTip(s)
		self.ScrollRight.setToolTip(s)
		self.ScrollRight.toggled.connect(self.ScrollDirectionChanged)
		self.ScrollLeft = QRadioButton("Right to Left")
		s = "<b>Right</b> to <b>Left</b> scrolling"
		self.ScrollLeft.setStatusTip(s)
		self.ScrollLeft.setToolTip(s)
		self.ScrollLeft.toggled.connect(self.ScrollDirectionChanged)
		self.MainGrid.addWidget(self.ScrollRight,6,1)
		self.MainGrid.addWidget(self.ScrollLeft,6,2)
		
		# self.MainGrid.addWidget(QLabel("Plot Title"),7,0)
		# e = QLineEdit(Globals.PlotTitle)
		# e.textChanged.connect(self.TitleChanged)
		# s = "Change <b>Plot Title</b> displayed on Plots and (optionally) in the Log File"
		# e.setStatusTip(s)
		# e.setToolTip(s)
		# self.MainGrid.addWidget(e,7,1,1,-1)

		# Label(f1,text="Plot Title:",anchor=E).grid(column=0,row=0,sticky='E')
		# self.var1 = MyStringVar(Globals.PlotTitle)
		# vcmd = (self.register(self.PlotTitleChanged),'%P')
		# e = ttk.Entry(f1,textvariable=self.var1,validate="key",validatecommand=vcmd)
		# e.grid(row=0,column=1,sticky='NSEW',padx=5,pady=2)
		# b = ttk.Button(f1,image=self.AdjustImage)
		# b.grid(row=0,column=2,sticky='NSEW',pady=2)

		self.MainGrid.addWidget(QWidget(),20,0,1,-1)
		self.MainGrid.setRowStretch(20,1000)

		self.setLayout(self.MainGrid)
            
		self.InitControls(True)
	def InitControls(self,FirstTime):
		self.UpdateRate.setCurrentText(str(Globals.DisplayUpdateRate))
		self.SavePlotLength.setCurrentText(str(Globals.SavePlotLength))
		self.XAxisRange.setCurrentText(str(Globals.XAxisTimePeriod)) 
		if Globals.ScrollRightToLeft: self.ScrollLeft.click()
		else:  self.ScrollRight.click()
		if FirstTime:
			self.UpdateLoop()
	def UpdateLoop(self):
		pass	# Nothing required here...
	def UpdateRateChanged(self,val):
		Globals.DisplayUpdateRate = int(self.UpdateRate.currentText())
		Globals.Timer.stop()
		Globals.Timer.start(int(1000.0 / float(Globals.DisplayUpdateRate)))
	def SavePlotLengthChanged(self,val):
		Globals.SavePlotLength = float(self.SavePlotLength.currentText())
	def XAxisRangeChanged(self,val):
		Globals.XAxisTimePeriod = int(self.XAxisRange.currentText())
	def ScrollDirectionChanged(self):
		Globals.ScrollRightToLeft = self.ScrollLeft.isChecked()
	def TitleChanged(self,text):
		pass
