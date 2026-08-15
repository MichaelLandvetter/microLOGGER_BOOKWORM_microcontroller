#!/usr/bin/env python
# -*- coding: utf-8 -*-
'''
Calibration.py - a data logging application written in Python3 and PyQt5
  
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
import	datetime
import	numpy as np
import	time
import 	math

from	PyQt5.QtCore		import *
from	PyQt5.QtGui			import *
from	PyQt5.QtWidgets		import *

from 	pyqtgraph import PlotWidget, plot, ViewBox
import 	pyqtgraph as pg

from Utils      import *
from Globals    import *


class Calibration:
    Data = {
        'notes' : 'Add any notes here about this calibration',
        'paths' : [
            # [From, To, Gain, CalHigh, VoltsHigh, CalLow, VoltsLow,Axis Name,Unit,CalDate]
            ['A1-1', 'GND', 1.0, 5.0, 5.0, 0.0, 0.0,'Resistivity','Ohms',None],
            ['A1-2', 'GND', 1.0, 5.0, 5.0, 0.0, 0.0,'Body temp','C',None],
            ['A1-3', 'GND', 1.0, 5.0, 5.0, 0.0, 0.0,'Pressure','Pa',None],
            ['A1-4', 'GND', 1.0, 5.0, 5.0, 0.0, 0.0,'PulseOx','%%',None],
            ]
        }

        
class CalibrateChannel( QDialog ):
	'''
	Calibration dialog for two-point calibration with ADC data acquisition.
	Raw voltage averaging is requested from the acquisition PROCESS so it
	is independent of GUI queue draining / display update rate.
	'''
	def __init__(self,PlotNumber,From,To,Gain):
		QDialog.__init__(self,flags=Qt.Dialog)
		self.setMinimumSize(700,700)
		self.resize(700, 700)
		mainGrid = QGridLayout(self)
		self.setWindowTitle("Calibrate Channel")

		self.PlotNumber = PlotNumber
		self.From = From
		self.To = To
		self.Gain = Gain

		# How long each point acquisition should take
		self.CalAcquireSeconds = 4.0

		# Find which channel index this is in Globals.InputList
		self.ChannelIndex = 0
		for i, input_tuple in enumerate(Globals.InputList):
			if input_tuple[0] == From and input_tuple[1] == To and input_tuple[2] == Gain:
				self.ChannelIndex = i
				break

		# See if its in the cal table, if not, create a default value 
		fnd = False
		self.CalPathIndex = -1
		for i, path in enumerate(Calibration.Data['paths']):
			if ( path[0] == From and path[1] == To and
				 path[2] == Gain ):
				self.CalPathIndex = i
				fnd = True
				break

		# Determine the default limits for this...
		self.maxV = Globals.DataThread.GetMaxVoltage(From,To,Gain)
		self.minV = Globals.DataThread.GetMinVoltage(From,To,Gain)
		if not fnd:
			path = [From, To, Gain, self.maxV, self.maxV, self.minV, self.minV,'Volts','V',None]
			Calibration.Data['paths'].append(path)
			self.CalPathIndex = len(Calibration.Data['paths']) - 1

		gb = QGroupBox(f"Calibrate channel")
		grid = QFormLayout() 
		s = '<span style="color: blue">'
		e = '</span>'
		l = QLabel(f"From {s}{From}{e} to {s}{To}{e} (Gain = {s}{Gain}{e})")
		l.setAlignment(Qt.AlignHCenter)
		l.setFont(QFont("Arial", 14))
		grid.addRow(l)
		l = QLabel(f"<u>Maximum</u> ADC voltage reading can be {s}{self.maxV}{e} volts")
		l.setAlignment(Qt.AlignHCenter)
		grid.addRow(l)
		l = QLabel(f"<u>Minimum</u> ADC voltage reading can be {s}{self.minV}{e} volts")
		l.setAlignment(Qt.AlignHCenter)
		grid.addRow(l)
		l = QLabel(f'<p>{s}Note:{e} for the best calibration results, ' \
			'the calibrated minimum and maximum ADC values should be as close as possible to the ' \
			'values shown above.</p>')
		l.setFont(QFont("Arial", 10))
		l.setWordWrap(True)
		grid.addRow(l)
		grid.addRow(HorzLine())
		gb.setLayout(grid)        
		mainGrid.addWidget(gb,0,0,1,-1)

		# easier access to the path data
		path = Calibration.Data['paths'][self.CalPathIndex]
		if path[9] == None:
			dt = '**NEVER UPDATED**'
		else:
			dt = "last updated: " + path[9]
		gb = QGroupBox(f"Calibration points: ({dt})")
		g = QGridLayout()
		l = QLabel(f'<p><span style="color: blue">Note:</span> this is a two-point calibration.</p>')
		l.setFont(QFont("Arial", 10))       
		g.addWidget(l,0,0,1,-1)

		# Point 1 Row
		g.addWidget(QLabel("Point 1:"),1,0)

		# Wider button so "Acquiring" / "Done" fits
		self.ArrowBtn1 = QPushButton("→")
		self.ArrowBtn1.setMinimumWidth(110)
		self.ArrowBtn1.setMaximumWidth(140)
		self.ArrowBtn1.setToolTip("Click to acquire and average ADC data for Point 1")
		self.ArrowBtn1.clicked.connect(self.AcquireADC1)
		# Force text to remain black even when disabled
		self.ArrowBtn1.setStyleSheet("QPushButton { color: black; } QPushButton:disabled { color: black; }")
		g.addWidget(self.ArrowBtn1,1,1)

		#g.addWidget(QLabel("Average voltage:"),1,2)
		self.GetAvgVoltage1 = QLineEdit()
		self.GetAvgVoltage1.setReadOnly(True)
		self.GetAvgVoltage1.setPlaceholderText("Click → to acquire")
		self.GetAvgVoltage1.setText("")
		self.GetAvgVoltage1.setToolTip("Displays measured average voltage")
		g.addWidget(self.GetAvgVoltage1,1,3)

		g.addWidget(QLabel("="),1,4, Qt.AlignHCenter)
		g.addWidget(QLabel("Type in the calibration value:"),1,5)
		self.Cal1 = SetupNumberEdit(number=path[3],minval=-math.inf,maxval=math.inf,
			callback=self.PointChanged,grid=g,row=1,col=6,
			helptext="Enter the real-world value that corresponds to Point 1 voltage")

		# Point 2 Row
		g.addWidget(QLabel("Point 2:"),2,0)

		self.ArrowBtn2 = QPushButton("→")
		self.ArrowBtn2.setMinimumWidth(110)
		self.ArrowBtn2.setMaximumWidth(140)
		self.ArrowBtn2.setToolTip("Click to acquire and average ADC data for Point 2")
		self.ArrowBtn2.clicked.connect(self.AcquireADC2)
		self.ArrowBtn2.setStyleSheet("QPushButton { color: black; } QPushButton:disabled { color: black; }")
		g.addWidget(self.ArrowBtn2,2,1)

		#g.addWidget(QLabel("Average voltage:"),2,2)
		
		self.GetAvgVoltage2 = QLineEdit()
		self.GetAvgVoltage2.setReadOnly(True)
		self.GetAvgVoltage2.setPlaceholderText("Click → to acquire")
		self.GetAvgVoltage2.setText("")
		self.GetAvgVoltage2.setToolTip("Displays measured average voltage")
		g.addWidget(self.GetAvgVoltage2,2,3)

		g.addWidget(QLabel("="),2,4, Qt.AlignHCenter)
		g.addWidget(QLabel("Type in the calibration value:"),2,5)
		self.Cal2 = SetupNumberEdit(number=path[5],minval=-math.inf,maxval=math.inf,
			callback=self.PointChanged,grid=g,row=2,col=6,
			helptext="Enter the real-world value that corresponds to Point 2 voltage")

		# Store voltage values separately for saving
		self.ADC1Value = path[4]
		self.ADC2Value = path[6]

		gb.setLayout(g)
		mainGrid.addWidget(gb,1,0,1,-1)

		# Axis name and unit
		gb = QGroupBox(f"Axis name and unit:")
		g = QGridLayout()
		g.addWidget(QLabel("Axis name:"),0,0)
		self.AxisName = SetupEdit(text=path[7].replace("`","%"),callback=self.AxisNameChanged,helptext="",
			grid=g,row=0,col=1)
		g.addWidget(QLabel("Unit:"),0,2)
		self.Unit = SetupEdit(text=path[8].replace("`","%"),callback=self.UnitChanged,helptext="",
			grid=g,row=0,col=3)
		SetupButton(icon=QIcon("Assets/help.png"),callback=self.AxisUnitsHelpClicked,
			helptext="Select calibration units",grid=g,row=0,col=4)
		g.addWidget(QLabel("Notes (common for all calibration paths)"),1,0,1,-1)

		self.Notes = SetupTextEdit(text=Calibration.Data['notes'].replace("`","%"),callback=self.NotesChanged,
			helptext="Add any comments on the calibration data")
		g.addWidget(self.Notes,2,0,1,-1)
		g.setColumnStretch(1,1000)
		g.setColumnStretch(3,600)
		gb.setLayout(g)
		mainGrid.addWidget(gb,2,0,1,-1)

		mainGrid.addWidget(HorzLine(),20,0)

		bbox = QDialogButtonBox(QDialogButtonBox.Help)
		AddHelpIcon(bbox)
		self.ok = bbox.addButton(QDialogButtonBox.Ok)
		self.cancel = bbox.addButton(QDialogButtonBox.Cancel)
		bbox.accepted.connect(self.AcceptChanges)
		bbox.rejected.connect(self.reject)
		bbox.clicked.connect(self.Clicked)
		mainGrid.addWidget(bbox,21,0)

	def _RequestCalAvg(self, seconds=4.0):
		if not hasattr(Globals, "msgqueue"):
			raise RuntimeError("Globals.msgqueue not found")
		if not hasattr(Globals, "calqueue"):
			raise RuntimeError("Globals.calqueue not found")
		Globals.msgqueue.put(("calavg", int(self.ChannelIndex), float(seconds), 1))

	def _WaitCalAvgResult(self, timeout=25.0):
		start = time.time()
		while (time.time() - start) < timeout:
			try:
				msg = Globals.calqueue.get(timeout=0.1)
				if isinstance(msg, (list, tuple)) and len(msg) >= 4 and msg[0] == "calavg_result":
					ch = int(msg[1])
					avg = msg[2]
					n = int(msg[3])
					if ch == int(self.ChannelIndex):
						return avg, n
			except:
				pass
			QApplication.processEvents()
		return None, 0

	def _SetAcquireButtonState(self, btn, state):
		if state == "idle":
			btn.setEnabled(True)
			btn.setText("→")
		elif state == "acquiring":
			btn.setEnabled(False)
			btn.setText("Acquiring")
		elif state == "done":
			btn.setEnabled(False)
			btn.setText("Done")

	def _FinishAcquireButtonAfterDelay(self, btn, msec=600):
		self._SetAcquireButtonState(btn, "done")
		QApplication.processEvents()
		QTimer.singleShot(msec, lambda: self._SetAcquireButtonState(btn, "idle"))

	def AcquireADC1(self):
		self._SetAcquireButtonState(self.ArrowBtn1, "acquiring")
		QApplication.processEvents()
		try:
			self._RequestCalAvg(seconds=self.CalAcquireSeconds)
			avg, n = self._WaitCalAvgResult(timeout=max(10.0, self.CalAcquireSeconds * 6.0))
			if avg is None or n < 1:
				QMessageBox.warning(None, "ADC Acquisition Failed", f"Only {n} samples collected.")
				self._SetAcquireButtonState(self.ArrowBtn1, "idle")
				return

			self.ADC1Value = float(avg)
			self.GetAvgVoltage1.setText(f"{self.ADC1Value:.6f}")

			QMessageBox.information(None, "Point 1 complete",
				f"Collected {n} samples\nAverage Voltage: {self.ADC1Value:.6f} V (raw)")

			print(f"Point 1: {n} samples, Average: {self.ADC1Value:.6f}V (raw)")
			self._FinishAcquireButtonAfterDelay(self.ArrowBtn1, msec=700)
		except Exception as ex:
			print(f"Exception in AcquireADC1: {ex}")
			QMessageBox.critical(None, "ADC Acquisition Error", str(ex))
			self._SetAcquireButtonState(self.ArrowBtn1, "idle")

	def AcquireADC2(self):
		self._SetAcquireButtonState(self.ArrowBtn2, "acquiring")
		QApplication.processEvents()
		try:
			self._RequestCalAvg(seconds=self.CalAcquireSeconds)
			avg, n = self._WaitCalAvgResult(timeout=max(10.0, self.CalAcquireSeconds * 6.0))
			if avg is None or n < 1:
				QMessageBox.warning(None, "ADC Acquisition Failed", f"Only {n} samples collected.")
				self._SetAcquireButtonState(self.ArrowBtn2, "idle")
				return

			self.ADC2Value = float(avg)
			self.GetAvgVoltage2.setText(f"{self.ADC2Value:.6f}")

			QMessageBox.information(None, "Point 2 complete",
				f"Collected {n} samples\nAverage Voltage: {self.ADC2Value:.6f} V (raw)")

			print(f"Point 2: {n} samples, Average: {self.ADC2Value:.6f}V (raw)")
			self._FinishAcquireButtonAfterDelay(self.ArrowBtn2, msec=700)
		except Exception as ex:
			print(f"Exception in AcquireADC2: {ex}")
			QMessageBox.critical(None, "ADC Acquisition Error", str(ex))
			self._SetAcquireButtonState(self.ArrowBtn2, "idle")

	def AcceptChanges(self):
		Calibration.Data['notes'] = self.Notes.toPlainText().replace("%","`")
		path = Calibration.Data['paths'][self.CalPathIndex]

		def err(msg):
			QMessageBox.critical(None,"Error",
				f"<p><span style='color: red'>ERROR:</span> {msg}</p>",QMessageBox.Ok)
		if self.Cal1.Value == self.Cal2.Value:
			err("Calibration points cannot be the same!")
			return
		if self.ADC1Value == self.ADC2Value:
			err("ADC voltage points cannot be the same!")
			return

		path[3] = self.Cal1.Value
		path[4] = self.ADC1Value
		path[5] = self.Cal2.Value
		path[6] = self.ADC2Value
		path[7] = self.AxisName.text().replace("%","`")
		path[8] = self.Unit.text().replace("%","`")
		path[9] = datetime.datetime.now().strftime(Globals.DefaultTimestampFormat)
		SaveCalibration(Globals.CALfile)

		print("Applying new calibration values...")
		Globals.DataThread.UpdateCalibration(Globals.InputList, Calibration.Data)

		Globals.PlotWidgets[self.PlotNumber].setYAxisInfo(path[7],path[8])
		self.accept()

	def Clicked(self,button):
		if button.text() == "Help":
			WebHelp('No Help.html')
	def PointChanged(self,val):
		self.ok.setEnabled(not self.Cal1.Error and not self.Cal2.Error)
	def NotesChanged(self):
		pass
	def AxisNameChanged(self,val):
		pass
	def UnitChanged(self,val):
		pass
	def AxisUnitsHelpClicked(self,val):
		dlg = UnitInformation()
		if dlg.exec_():
			pass


class UnitInformation( QDialog ):
	def __init__(self):
		QDialog.__init__(self,flags=Qt.Dialog)
		self.setMinimumSize(500,600)
		self.resize(500, 600)
		mainGrid = QGridLayout(self)
		self.setWindowTitle("Calibration Units")

		s = "<p>Select units for this axis. Units should generally be given " \
			"without any scaling prefix (eg, 'V' or 'A' instead of 'mV' or 'uA'). " \
			"The scaling prefix will be automatically prepended based on " \
			"the range of data displayed.</p><p>Thanks to <u>https://pyqtgraph.readthedocs.io" \
			"/en/latest/graphicsItems/axisitem.html</u>.</p>"
		l = QLabel(s)
		l.setWordWrap(True)
		mainGrid.addWidget(l,0,0,1,-1)

		self.units = None
		try:
			with open("Units.json", encoding='utf-8') as units_file:
				self.units = json.load(units_file)
		except FileNotFoundError:
			QMessageBox.warning(None, "Units File Not Found",
				"Units.json file not found.")
			self.units = {}

		self.UnitList = QListWidget()
		mainGrid.addWidget(self.UnitList,1,0,1,-1)
		mainGrid.setRowStretch(1,1000)
		for key in self.units.keys():
			s = f"{key}\t\t{self.units[key]}"
			self.UnitList.addItem(s)
		self.UnitList.setCurrentRow(0)

		mainGrid.addWidget(HorzLine(),20,0)

		bbox = QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Help)
		AddHelpIcon(bbox)
		bbox.addButton("Copy",QDialogButtonBox.ActionRole)
		bbox.accepted.connect(self.Accept)
		bbox.rejected.connect(self.reject)
		bbox.clicked.connect(self.Clicked)
		mainGrid.addWidget(bbox,21,0)

	def Clicked(self,button):
		if button.text() == "Help":
			WebHelp('No Help.html')
		elif button.text() == "Copy":
			current_item = self.UnitList.currentItem()
			if current_item:
				full_text = current_item.text()
				parts = full_text.split('\t')
				if len(parts) >= 2:
					unit_symbol = parts[-1].strip()
					if unit_symbol:
						CopyTextToClipboard(unit_symbol)
						QMessageBox.information(None, "Copied", f"Unit '{unit_symbol}' copied")
	def Accept(self):
		self.accept()


def LoadCalibration ( filename : str ):
	print(f"loading calibration file...\n   -> {filename}")
	config = ConfigParser.ConfigParser()
	config.read(filename)

	if len(config.sections()) == 0:
		print ("   " + filename + " does not exist - creating file")
		SaveCalibration(filename)
		return

	section = 'Calibration'
	try:
		Calibration.Data = json.loads(config[section]['Data'])
	except (KeyError, json.JSONDecodeError) as ex:
		print(f"Error loading calibration data: {ex}")


def SaveCalibration ( filename ):
	config = ConfigParser.ConfigParser()
	config.read(filename)

	if len(config.sections()) == 0:
		config['Calibration'] = {}

	section = 'Calibration'
	try:
		config[section]['Data'] = json.dumps(Calibration.Data,indent=3)
		SaveCalibrationFile(filename, config )
	except Exception as ex:
		QMessageBox.critical(None,"Exception",
				f"<p><span style='color: red'><b>Exception saving calibration file.</b></span></p>"
				f"<p>Exception: {ex}</p>")


def SaveCalibrationFile ( filename, config ):
	print(f"writing calibration file...")
	print(f"   -> {filename}")
	try:
		with open(filename, 'w+') as configfile:
			config.write(configfile)
		if len(os.path.dirname(filename)) == 0:
			path = os.path.dirname(os.path.abspath(__file__)) + '/' + filename
		else:
			path = filename
		print(f"   -> setting calibration file permissions to (a+w)")
		path = "'" + path + "'"
		os.system(f'sudo chmod a+w {path}')
		print("   -> complete")
	except Exception as ex:
		QMessageBox.critical(None,"Exception",
				f"<p><span style='color: red'><b>Exception saving calibration file.</b></span></p>"
				f"<p>Exception: {ex}</p>")