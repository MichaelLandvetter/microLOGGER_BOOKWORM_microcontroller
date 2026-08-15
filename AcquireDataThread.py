#!/usr/bin/env python
# -*- coding: utf-8 -*-
'''
microLogger.py - a data logging application written in Python/tkinter
  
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

import	datetime
import  ctypes
from    ctypes import *
from    random import *
import	multiprocessing
from 	multiprocessing.sharedctypes import Value, Array
import  time
import  math

from	PyQt5.QtCore		import *
from	PyQt5.QtGui			import *
from	PyQt5.QtWidgets		import *

from	Globals				import *

class ReadDataThread(multiprocessing.Process):
	'''
	This separate process does the majority of the heavy listing for the data logging.
	Note that much of the ADC code is written in C++ in the shared
	library ADCReadData.so
	'''
	
	def __init__(self, DataQueue, MsgQueue, CalQueue, MuxInputs, SampleRate, ADC_CS, ADC_RDY, SYNC_PWRDN):
		multiprocessing.Process.__init__(self)
		
		print("start ReadDataThread process...")
		
		self.FromDict = { 'None' : 0xF0, 
						  'A1-1' : 0x00, 'A1-2' : 0x10, 'A1-3' : 0x20, 'A1-4' : 0x30,
						  'A1-5' : 0x40, 'A1-6' : 0x50, 'A1-7' : 0x60, 'A1-8' : 0x70, 
						   'GND' : 0x80 } 
		self.ToDict = { 'A1-1' : 0x00, 'A1-2' : 0x01, 'A1-3' : 0x02, 'A1-4' : 0x03,
						'A1-5' : 0x04, 'A1-6' : 0x05, 'A1-7' : 0x06, 'A1-8' : 0x07, 
						 'GND' : 0x08 } 
		self.CurrentInputs = []

		# --- Multiprocessing shared variables
		self.DataDone = Value('b',False)
		self.pause = Value('b',False)
		self.Logging = Value('b',False)
		self.FlushTime = Value(c_double,10.0)

		#-- queues
		self.DataQueue = DataQueue
		self.MsgQueue = MsgQueue
		self.CalQueue = CalQueue

		#-- main event signal to stop
		self.stop = multiprocessing.Event()
		self.Fail = False
		try:
			self.ADCLib = 'Library/ADCReadData.so'
			# Open shared CPP library:
			self.cpplib = CDLL(self.ADCLib)
			self.cppobj = self.cpplib.CPPClass_py()
		
			self.SetLibChannelGains = self.cpplib.SetChannelGains
			self.SetLibChannelGains.argtypes = [c_void_p,c_char,c_char,c_char,c_char,c_char,c_char,c_char,c_char]
			self.SetLibMuxChannels = self.cpplib.SetMuxChannels
			self.SetLibCalibration = self.cpplib.SetCalibration
			self.SetLibCalibration.argtypes = [c_void_p,c_char,c_double,c_double,c_double,c_double]
			self.ReadLibData = self.cpplib.ReadData
			self.SetLibRestart = self.cpplib.SetRestart
			self.SetLibVRef = self.cpplib.SetVRef
			self.SetLibVRef.argtypes = [c_void_p,c_double] # (all defined by ctypes)
			self.SetLibMuxSettleTime = self.cpplib.SetMuxSettleTime
			self.SetLibMuxSettleTime.argtypes = [c_void_p,c_int] 
			self.GetLibReading = self.cpplib.GetReading
			self.SetLibSampleTime = self.cpplib.SetSampleTime
			self.SetLibSampleTime.argtypes = [c_void_p,c_double]
			self.GetLibReading.restype = ctypes.c_double
			self.GetLibRealDelay = self.cpplib.GetRealDelay
			self.GetLibRealDelay.restype = ctypes.c_double   
			self.GetLibUpdateTime = self.cpplib.GetUpdateTime
			self.GetLibUpdateTime.restype = ctypes.c_double  
			self.LibOffsetAndGainCal = self.cpplib.OffsetAndGainCal 
			self.LibReturnADCFactoryID = self.cpplib.ReturnADCFactoryID 
			self.LibReturnRPIBoardNumber = self.cpplib.ReturnRPIBoardNumber
			self.SetLibCalOn = self.cpplib.SetCalOn 

			self.NumMuxInputs = len(MuxInputs)
			self.ADC_CS = ADC_CS
			self.ADC_RDY = ADC_RDY
			self.SYNC_PWRDN = SYNC_PWRDN  
			
			if self.cpplib.Init(self.cppobj) == 0:
				raise Exception("ERROR initializng cpplib")
	
			self.SetADCInputs(self.CurrentInputs)
			self.RealDelay = Value(ctypes.c_double,1.0 / SampleRate)
			self.SetLibSampleTime(self.cppobj,self.RealDelay.value)  
			
		except Exception as ex:
			print(f"Exception: {ex}")
			QMessageBox.critical(None, 'Exception',
				f"<p>Exception during ReadDataThread init</p><p>{ex}</p>"
				"<p>Read data process will be terminated</p>", QMessageBox.Ok)
			self.Fail = True
			
			
	@property
	def DefaultSetup(self):
		return 50, [("A1-1","GND",1),("None","GND",1),("None","GND",1),("None","GND",1),
					("None","GND",1),("None","GND",1),("None","GND",1),("None","GND",1)]
	@property
	def Gains(self): return [1,2,4,8,16,32,64]
	@property
	def DefaultGain(self): return 1
	@property
	def NumChannels(self):	return 8 # MAX IS EIGHT!!!!!
	@property
	def IsDifferential(self):	return True
	@property
	def SampleRates(self):	return [1, 2, 5, 10, 20, 50, 100, 200]
	@property
	def HasSimpleInterface(self): return True
	def GetChannelNames(self,useSimpleInterface=False):
		froms = list(self.FromDict.keys())
		if useSimpleInterface:
			del froms[9]
			return [froms], None
		return [froms], [list(self.ToDict.keys())]
	def Calibration (self):
		pass 
	def GetADCFactoryID(self):
		return self.LibReturnADCFactoryID(self.cppobj)      
	def GetRPIBoardNumber(self):
		return self.LibReturnRPIBoardNumber(self.cppobj) 
	def SetLogging(self, logging):
		self.Logging.value = logging
	def OffsetAndGainCal ( self):
		self.LibOffsetAndGainCal(self.cppobj) 
	def RestartCapture(self):
		self.SetLibRestart(self.cppobj); 
	def SetSampleRate(self,SampleRate):
		Globals.msgqueue.put(("rate",SampleRate)) 
	def _SetSampleRate(self,SampleRate):
		self.SetLibSampleTime(self.cppobj,1.0 / SampleRate)
	def SetVref(self, Vref):
		self.SetLibVRef(self.cppobj,Vref)
	def GetMaxVoltage(self,From,To,Gain):
		return 5.0 / Gain 
	def GetMinVoltage(self,From,To,Gain):
		if From == 'GND' or To == 'GND':
			return 0.0
		return -5.0 / Gain
	def SetMuxSettleTime(self,DelayUsec):
		self.SetLibMuxSettleTime(self.cppobj,DelayUsec)

	def UpdateCalibration(self,Inputs,CalTable):
		for i, path in enumerate(Inputs):
			fnd = False
			caldata = ()
			for cal in CalTable['paths']:
				if ( path[0] == cal[0] and 
				     path[1] == cal[1] and
				     path[2] == cal[2] ):
					fnd = True
					caldata = (i,cal[3],cal[4],cal[5],cal[6])
					break
			if not fnd:
				caldata = (i,1,1,0,0)
			self.MsgQueue.put(("updatecal",caldata))

	def _SetCalibration(self, MuxCalPath):
		self.SetLibCalibration(self.cppobj, MuxCalPath[0], MuxCalPath[1], 
											MuxCalPath[2], MuxCalPath[3], MuxCalPath[4])

	def SetCalOn(self,SetOn):
		self.SetLibCalOn(self.cppobj,SetOn)

	def _SetADCInputs(self,Inputs):
		self.CurrentInputs = Inputs

	def SetADCInputs(self,Inputs):
		muxes = []
		gains = []
		for i in range(self.NumChannels):
			gains.append(1)
		for i, vals in enumerate(Inputs):
			muxes.append(self.FromDict[vals[0]] | self.ToDict[vals[1]])
			gains[i] = int(vals[2])
		self.MsgQueue.put(("muxes",muxes))
		self.MsgQueue.put(("gains",gains))

	def SetMuxInputs(self,M):
		self.MsgQueue.put(('muxes',M))

	def _SetMuxInputs(self,M):
		self.MuxInputs = M
		self.NumMuxInputs = len(M)
		if self.NumMuxInputs == 1:
			self.SetLibMuxChannels(self.cppobj,M[0], 0xFF, 0, 0, 0, 0, 0, 0);
		elif self.NumMuxInputs == 2:
			self.SetLibMuxChannels(self.cppobj,M[0], M[1], 0xFF, 0, 0, 0, 0, 0);
		elif self.NumMuxInputs == 3:
			self.SetLibMuxChannels(self.cppobj,M[0], M[1], M[2], 0xFF, 0, 0, 0, 0);
		elif self.NumMuxInputs == 4:
			self.SetLibMuxChannels(self.cppobj,M[0], M[1], M[2], M[3], 0xFF, 0, 0, 0);
		elif self.NumMuxInputs == 5:
			self.SetLibMuxChannels(self.cppobj,M[0], M[1], M[2], M[3], M[4], 0xFF, 0, 0);
		elif self.NumMuxInputs == 6:
			self.SetLibMuxChannels(self.cppobj,M[0], M[1], M[2], M[3], M[4], M[5], 0xFF, 0);
		elif self.NumMuxInputs == 7:
			self.SetLibMuxChannels(self.cppobj,M[0], M[1], M[2], M[3], M[4], M[5], M[6], 0xFF);
		elif self.NumMuxInputs == 8:
			self.SetLibMuxChannels(self.cppobj,M[0], M[1], M[2], M[3], M[4], M[5], M[6], M[7]);
		else:
			self.SetLibMuxChannels(self.cppobj,0x08, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF);
	def SetChannelGains(self,GainValues):
		self.MsgQueue.put(('gains',GainValues))
	def _SetChannelGains(self,GainValues):
		G = GainValues
		self.SetLibChannelGains(self.cppobj,G[0], G[1], G[2], G[3], G[4], G[5], G[6], G[7]);	
	def IsPaused(self): return self.pause.value == 1
	def Pause(self,pause): self.pause.value = pause   
	def TogglePause(self):
		self.pause.value = not self.pause.value
		return self.pause.value == 1
	def SetFlushTime(self,val):
		self.FlushTime.value = val	# float/double
	def Shutdown(self):
		self.stop.set()

	def _CalAvg(self, channel_index, seconds):
		"""
		Compute average for one channel INSIDE this acquisition process for 'seconds'.
		Returns (avg, count). Assumes calibration is set appropriately by caller.
		"""
		end_time = time.time() + float(seconds)
		count = 0
		sumv = 0.0

		while time.time() < end_time and not self.stop.is_set():
			self.ReadLibData(self.cppobj)
			v = float(self.GetLibReading(self.cppobj, int(channel_index)))
			sumv += v
			count += 1

			delay = float(self.GetLibRealDelay(self.cppobj))
			if delay > 0:
				time.sleep(delay)

		if count == 0:
			return None, 0
		return (sumv / float(count)), count

	def run(self):	
		if self.Fail:
			print("Fail set in ReadDataThread. Exiting...") 
			return
		self.File = None	
		print("ReadDataThread running...")
		first = True
		
		starttime = time.time()	
		self.RestartCapture()
		while not self.stop.wait(self.GetLibRealDelay(self.cppobj)):
			self.GetLibUpdateTime(self.cppobj)	
			if not first:			
				if not self.pause.value:	
					self.ReadLibData(self.cppobj)
					update = time.time()	
					dtval =  datetime.datetime.fromtimestamp(update)
					s = dtval.strftime('%x %H:%M:%S.%f')[:-3]
					vals = [self.GetLibReading(self.cppobj,i) for i in range(0,self.NumMuxInputs)]
					if self.Logging.value and self.File != None:
						self.File.write(str.format("%f, " % update) + s + "," + 
						"".join(['%0.12e,' % val for val in vals]) + "\n")

					self.DataQueue.put([update,vals])	# Add to list of items to plot...

				if time.time() - starttime > self.FlushTime.value: 
					if not self.pause.value and self.Logging.value and self.File:
						self.File.flush()
					starttime = time.time()
			first = False

			# How we actually 'talk' to this process - via messages
			while self.MsgQueue.qsize() > 0:
				fn = self.MsgQueue.get()
				if fn[0] == 'rate':
					self._SetSampleRate(fn[1])
				elif fn[0] == 'cal':
					self.OffsetAndGainCal()
				elif fn[0] == 'calon':		# toggle return readings with calibration added
					self.SetCalOn(fn[1])
				elif fn[0] == 'updatecal':
					self._SetCalibration(fn[1])
				elif fn[0] == 'gains':
					self._SetChannelGains(fn[1])
				elif fn[0] == 'muxes' :
					self._SetMuxInputs(fn[1])
				elif fn[0] == 'inputs' :
					self._SetADCInputs(fn[1])
				elif fn[0] == 'settle':
					self.SetMuxSettleTime(fn[1])
				elif fn[0] == 'restartcapture' :
					self.RestartCapture()
				elif fn[0] == 'shutdown':
					self.stop.set()
				elif fn[0] == 'file':
					if fn[1] is None:
						if self.File is not None:
							self.File.flush()
							self.File.close()
						self.File = None
					else: 
						self.File = open(fn[1],"a")	# assume filename is ok
						self.RestartCapture()

				# NEW: calibration average request
				elif fn[0] == 'calavg':
					# fn = ("calavg", channel_index, seconds, cal_was_on)
					ch = int(fn[1])
					seconds = float(fn[2])
					cal_was_on = int(fn[3]) if len(fn) > 3 else 1

					# Force RAW readings during averaging
					self.SetCalOn(0)
					avg, n = self._CalAvg(ch, seconds)
					# Restore previous cal state
					self.SetCalOn(cal_was_on)

					# Return result to GUI
					self.CalQueue.put(("calavg_result", ch, avg, n))
			
		if self.File is not None:
			self.File.flush()
			self.File.close()
			
		print("ReadDataThread process shutting down...")