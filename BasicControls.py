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
from	functools import partial		# works better than lambda functions
from	time import *

from	PyQt5.QtCore		import *
from	PyQt5.QtGui			import *
from	PyQt5.QtWidgets		import *

from	Utils				import *
from	Globals				import *
from	Calibration			import *

class BasicControls ( QWidget ):
	def __init__(self, parent ):
		super().__init__()
		self.parent = parent
		scroll = QWidget()
		self.MainGrid = QGridLayout(scroll)
		# for i in range(6):
			# self.MainGrid.setRowStretch(i,1)
		self.MainGrid.setRowStretch(5,1000)
		
		self.MainGrid.addWidget(QLabel("Aquisition rate in samples per second:"),0,0)
		self.AcquireRate = SetupCombo(items=[str(x) for x in Globals.DataThread.SampleRates],
			callback=self.AcquireRateChanged,helptext="Change data capture rate",
			val=None,grid=self.MainGrid,row=0,col=1)
		'''
		----------------- Now create the MUX inputs --------------------
		'''
		MuxFrame = QGridLayout()
		self.MainGrid.addLayout(MuxFrame,1,0,1,-1)
		
		#--- From, To, and Gains displayed in dropdown lists
		#--- This returns a list of lists where each list defines all possible 
		#--- channels for each From / To path. If the list length is 1
		#--- then use the same list for all dropdowns	
		self.FromNames, self.ToNames = Globals.DataThread.GetChannelNames(False)
		
		MuxFrame.addWidget(QLabel("Select inputs to Log and Plot"),0,0,1,-1)
		self.FromLabel = QLabel("From")
		self.FromLabel.setAlignment(Qt.AlignCenter)
		MuxFrame.addWidget(self.FromLabel,1,1)
		self.ToLabel = QLabel("To")
		self.ToLabel.setAlignment(Qt.AlignCenter)
		MuxFrame.addWidget(self.ToLabel,1,3)
		l = QLabel("Plot title")
		l.setAlignment(Qt.AlignCenter)
		MuxFrame.addWidget(l,1,4)
		self.GainLabel = QLabel("Gain")
		self.GainLabel.setAlignment(Qt.AlignCenter)
		MuxFrame.addWidget(self.GainLabel,1,5)
		self.CalLabel = QLabel("Cal")
		self.CalLabel.setAlignment(Qt.AlignCenter)
		MuxFrame.addWidget(self.CalLabel,1,6)
		self.Muxes = []
		self.Gains = []
		self.Cals = []
		self.NameEntry = []
		self.NameVars = []
		self.Options = []
		self.Dashes = []
		self.Labels = []
		self.Mux1Dict = [ 0xF0, 0x00, 0x10, 0x20, 0x30,
						  0x40, 0x50, 0x60, 0x70, 0x80 ] # ADDED GND to first +IN
		self.Mux2Dict = [ 0x00, 0x01, 0x02, 0x03,
						  0x04, 0x05, 0x06, 0x07, 0x08 ]
		'''
		---------------- Build MUX and Channel Names ------------------
		e.g: ADCInputList = [0x67,255,255,0x58,255,255,0x45,255]
		'''
		RowOffset = 2		# In case we add more rows above later
		for i in range(Globals.DataThread.NumChannels):
			#-----Assume we're always starting in complex mode			
			c = QComboBox()
			c.blockSignals(True)
			c.currentIndexChanged.connect(self.InputChanged)
			s = "Select <b>'From'</b> Channel (High Side)"
			c.setStatusTip(s)
			c.setToolTip(s)
			if len(self.FromNames) == 1:
				c.addItems(self.FromNames[0])
			else: c.addItems(self.FromNames[i])
			MuxFrame.addWidget(c,RowOffset,1)
			self.Muxes.append(c)
			
			l = QLabel("-")
			self.Dashes.append(l)
			MuxFrame.addWidget(l,RowOffset,2)
			
			c = QComboBox()
			c.blockSignals(True)
			c.currentIndexChanged.connect(self.InputChanged)
			s = "Select <b>'To'</b> Channel (Low Side)"
			c.setStatusTip(s)
			c.setToolTip(s)
			if len(self.ToNames) == 1:
				c.addItems(self.ToNames[0])
			else: c.addItems(self.ToNames[i])
			MuxFrame.addWidget(c,RowOffset,3)
			self.Muxes.append(c)
			
			e = QLineEdit("")
			e.blockSignals(True)
			e.textChanged.connect(partial(self.InputChanged,""))
			s = "Change <b>Channel Name</b> displayed on Plots and in the Log File"
			e.setStatusTip(s)
			e.setToolTip(s)
			MuxFrame.addWidget(e,RowOffset,4)
			self.NameEntry.append(e)
			
			c = QComboBox()
			c.blockSignals(True)
			c.currentIndexChanged.connect(partial(self.GainsChanged,i))
			s = "Change the <b>Internal Gain</b> of the A/D Converter for this Channel"
			c.setStatusTip(s)
			c.setToolTip(s)
			c.addItems([str(x) for x in Globals.ADCBoardInfo['gains']])
			c.setCurrentText(str(Globals.ADCBoardInfo['defaultgain']))
			MuxFrame.addWidget(c,RowOffset,5)
			self.Gains.append(c)
			
			c = SetupButton(icon=QIcon("Assets/cal.png"),
				callback=partial(self.CalPushed,i),helptext="Set the <b>Calibration</b> for this Channel")
			MuxFrame.addWidget(c,RowOffset,6)
			self.Cals.append(c)
			
			RowOffset = RowOffset + 2

		self.Confirm = SetupButton(name="Confirm Changes",
			icon=self.style().standardIcon(getattr(QStyle, "SP_DialogApplyButton")),
			callback=self.ConfirmMuxChanges,helptext="<b>Confirm Changes</b> to the Channel assignments")
		self.MainGrid.addWidget(self.Confirm,4,0,1,-1)

		ScrollArea = QScrollArea()
		ScrollArea.setWidgetResizable(True)
		ScrollArea.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
		ScrollArea.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
		ScrollArea.setWidget(scroll)
		hb = QHBoxLayout()
		hb.addWidget(ScrollArea)
		self.setLayout(hb)
            
		self.InitControls(True)
	def InitControls(self,FirstTime):
		self.AcquireRate.setCurrentText(str(Globals.SampleRate))
		Globals.DataThread.SetSampleRate(Globals.SampleRate)
		for i in range(8):
			self.NameEntry[i].blockSignals(True)
			self.NameEntry[i].setText(Globals.PlotInfo['plot']['name'][i])
			self.Gains[i].blockSignals(True)
		for m in self.Muxes:
			m.blockSignals(True)

		for i, Input in enumerate(Globals.ADCInputList):
			self.FindMux(self.Mux1Dict,Input & 0xF0,self.Muxes[i*2],True)
			self.FindMux(self.Mux2Dict,Input & 0x0F,self.Muxes[i*2+1],False)

		for i in range(8):
			self.NameEntry[i].blockSignals(False)
			self.Gains[i].blockSignals(False)
		for m in self.Muxes:
			m.blockSignals(False)
		
		if Globals.Preferences['window']['simpleview']:
			self.SimpleView()
		else:
			self.InputChanged(None)
			self.ConfirmMuxChanges()
			self.GainChanged = True
	def SimpleView(self):
		for gain in self.Gains:
			gain.setCurrentIndex(0) # Set to gain=1
			gain.hide()
		for i, mux in enumerate(self.Muxes):
			if i % 2 != 0:
				mux.setCurrentText("GND")
				mux.hide()
			else:	#-----Remove GND from 'From' Mux
				mux.removeItem(mux.count()-1)
				s = "Select input"
				mux.setStatusTip(s)
				mux.setToolTip(s)
		for dash in self.Dashes:
			dash.hide()
		for l in self.Labels:
			l.hide()
		self.FromLabel.setText("Input to GND")
		self.ToLabel.hide()
		self.GainLabel.hide()
		#----
		self.InputChanged(None)
		self.ConfirmMuxChanges()
		self.GainChanged = True
	def ComplexView(self):
		for gain in self.Gains:
			gain.show()
		for i, mux in enumerate(self.Muxes):
			if i % 2 != 0:
				mux.show()
			else:	#-----Add GND back to 'From' Mux
				mux.addItem("GND")
				s = "Select <b>'From'</b> Channel (High Side)"
				mux.setStatusTip(s)
				mux.setToolTip(s)
		for dash in self.Dashes:
			dash.show()
		for l in self.Labels:
			l.show()
		self.FromLabel.setText("From")
		self.ToLabel.show()
		self.GainLabel.show()
		#-----
		self.InputChanged(None)
		self.ConfirmMuxChanges()
		self.GainChanged = True
	def FindMux(self,MuxDict,muxVal,c,first):
		for i, val in enumerate(MuxDict):
			if val == muxVal:
				c.setCurrentIndex(i)
				return
		if first:
			c.setCurrentIndex(0)
		else:
			c.setCurrentText('GND')	# No match - set to last en
	def SetConfirm(self,enable):
		self.Confirm.setEnabled(enable)
		for cal in self.Cals:
			cal.setEnabled(not enable)
	def InputChanged(self,val):
		self.SetConfirm(True)
		k = 0
		for i, c in enumerate(self.Muxes):
			if i % 2 == 0:
				On = not c.currentIndex() == 0
				self.Muxes[i+1].setEnabled(On)
				self.NameEntry[k].setEnabled(On)
				self.Gains[k].setEnabled(On)
				k = k + 1
	def ConfirmMuxChanges(self):
		'''
		This section has to be completely reworked. In the future, we are just passing
		back a list of channel FROM-TOs and the loaded module handles all work
		related to talking to/programming the ADC
		'''
		Error = True
		for i, c in enumerate(self.Muxes):
			if i % 2 == 0 and not c.currentIndex() == 0:
				Error = False
				break
		if Error:
			QMessageBox.critical(self,f"Channel error",
					f"At least one Mux input must be selected",
					QMessageBox.Ok)
			return

		# Check the same by shifting MUX1 val >> 4 and comparing to MUX 2
		for i, c in enumerate(self.Muxes):
			if i % 2 == 0 and c.currentIndex() > 0:
				if c.currentIndex() - 1 == self.Muxes[i+1].currentIndex():
					QMessageBox.critical(self,f"Channel error",
						f"Mux1 input MUST NOT equal Mux2 input",
						QMessageBox.Ok)
					return
		
		# Rebuild ADCInputList... MUST WRITE TO INI
		self.singleEnded = []
		Globals.ADCInputList = []
		Globals.InputList = []
		for i, mux in enumerate(self.Muxes):
			if i % 2 == 0:
				if mux.currentIndex() == 0:
					Globals.ADCInputList.append(255)
					self.singleEnded.append(False)
				else:
					self.singleEnded.append((self.Mux1Dict[mux.currentIndex()] == 0x80) or
						(self.Mux2Dict[self.Muxes[i+1].currentIndex()] == 0x08))
					val = self.Mux1Dict[mux.currentIndex()] | self.Mux2Dict[self.Muxes[i+1].currentIndex()]
					Globals.InputList.append(
						[ self.Muxes[i].currentText(), 
						  self.Muxes[i+1].currentText(),
						  float(self.Gains[i // 2].currentText()) ] )	  
					Globals.ADCInputList.append(val)
		
		# isEnabled on Button..... 
		# Rebuild ADCNames ... MUST WRITE TO INI
		for i, name in enumerate(self.NameEntry):
			Globals.PlotInfo['plot']['name'][i] = name.text()
		
		self.BuildPlotData()
		Globals.DataThread.SetADCInputs(Globals.InputList)
		# THIS IS BAD!  REWRITE SO INPUTS AND CALIBRATION ARE ALL DONE ON ONE
		# CALL TO AVOID RACE CONDITIONS
		sleep(0.1)
		Globals.DataThread.UpdateCalibration(Globals.InputList,Calibration.Data)
		
		# Now need to update the plots!!
		for plot in Globals.PlotWidgets:
			plot.setYAxisInfo("Bill",'B')
			
		# NOW ENABLE START/STOP BUTTON ON MAIN FORM.....
		self.MuxInputsChanged = True 
		self.SetConfirm(False)
	def HaveMuxInputsChanged(self):
		try:
			changed = self.MuxInputsChanged
			self.MuxInputsChanged = False
			return changed
		except: return True
	def SetMuxChanged(self,Changed):
		try: self.MuxInputsChanged = Changed
		except: pass
	def DisableMuxChanges(self,Disable):
		self.DisableAllOnPage(self,Disable)
		if not Disable:
			self.InputChanged(None)
		self.SetConfirm(False)
	def DisableAllOnPage(self,startWidget,Disable):
		for child in startWidget.findChildren(QWidget):
			child.setEnabled(not Disable)
			self.DisableAllOnPage(child,Disable)	# Recursion ahead
	def BuildPlotData(self):
		'''
		This section has to be completely reworked. In the future, we are just passing
		back a list of channel FROM-TOs and the loaded module handles all work
		related to talking to/programming the ADC
		'''
		Globals.SingleEnded = [x for i, x in enumerate(self.singleEnded) if Globals.ADCInputList[i] < 255]
		Globals.CurrentPlots = [i for i, val in enumerate(Globals.ADCInputList) if val < 255]
		Globals.ADCInputs = [x for x in Globals.ADCInputList if x < 255]
		Globals.ADCInputNames = [x for i, x in enumerate(Globals.PlotInfo['plot']['name']) if Globals.ADCInputList[i] < 255]
	def AcquireRateChanged(self,index):
		Globals.SampleRate = int(self.AcquireRate.currentText())
		Globals.DataThread.SetSampleRate(Globals.SampleRate)
	def HasGainChanged ( self ):
		changed = self.GainChanged
		self.GainChanged = False
		return changed
	def GainsChanged(self,GainIndex,index):
		'''
		Send new Gains to the DataThread
		Again, we just pass the data back to the module. It talks to the 
		ADC for setting gains.
		'''
		self.GainChanged = True
		Globals.ChannelGains[GainIndex] = int(self.Gains[GainIndex].currentText())
		self.UpdateDataThread()
		# Now need to update the plots!!
		for plot in Globals.PlotWidgets:
			plot.setYAxisInfo("Bill",'B')
	def UpdateDataThread(self):
		Globals.InputList = []
		for i, mux in enumerate(self.Muxes):
			if i % 2 == 0 and mux.currentIndex() != 0:		
				Globals.InputList.append(
					[ self.Muxes[i].currentText(), 
					  self.Muxes[i+1].currentText(),
					  float(self.Gains[i // 2].currentText()) ] )
		Globals.DataThread.SetADCInputs(Globals.InputList)
		sleep(0.1)
		Globals.DataThread.UpdateCalibration(Globals.InputList,Calibration.Data)		
	def GetMeasurementSetup(self):
		'''
		Return a text string containing the measurement setup
		'''
		setup = ''
		return setup
	def CalPushed(self,i):
		Globals.CurrentPlots = [j for j, val in enumerate(Globals.ADCInputList) if val < 255]
		if self.Muxes[i*2].currentText() == 'None':
			return
		CalibrateChannel(i,self.Muxes[i*2].currentText(),self.Muxes[i*2+1].currentText(),
			float(self.Gains[i].currentText())).exec()
	def ToggleCalButtons(self,state):
		self.CalLabel.hide() if not state else self.CalLabel.show()
		for cal in self.Cals:
			cal.hide() if not state else cal.show()

