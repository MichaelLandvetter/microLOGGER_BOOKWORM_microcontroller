#!/usr/bin/env python
# -*- coding: utf-8 -*-
'''
Plot.py - a data logging application written in Python3 and PyQt5
  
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
import	numpy as np
import	time

from	PyQt5.QtCore		import *
from	PyQt5.QtGui			import *
from	PyQt5.QtWidgets		import *

from 	pyqtgraph import PlotWidget, plot, ViewBox
import 	pyqtgraph as pg

from 	Globals			import *
from	Utils			import *
from 	Calibration 	import *

'''
---------------------- Axis Display Classes ----------------------------
'''

def OtherTextFormat(font):
	bi = ""
	if font.bold(): bi = "<b>"
	if font.italic(): bi = bi + "<i>"
	if font.underline(): bi = bi + "<u>"
	if font.strikeOut(): bi = bi + "<span style='text-decoration:line-through';>"
	return bi
	
def BuildFontandColorHtml(font,color):
	return ""

def FormatTimeStr (s, AsDecimal=False):
	dt = datetime.datetime.fromtimestamp(s)
	if Globals.PlotInfo['timeformat'] == 0:
		return dt.strftime('%H:%M:%S.%f')[:-3]
	elif Globals.PlotInfo['timeformat'] == 1:
		s = dt.strftime('%I:%M:%S.%f')[:-3]
		s = s + dt.strftime(' %p')
		return s
	else:
		delta = s - Plot.timestamp
		if Globals.PlotInfo['timeformat'] == 2:
			return f'{delta:0.3f}'
		total = int(delta)
		h = int(delta // 3600)
		s = delta % 3600
		m = int(delta // 60)
		s = delta % 60
		return f'{h:02d}:{m:02d}:{s:6.3f}' #f'{h:02d}H:{m:02d}M:{s:5.2f}S'

class FmtAxisItem(pg.AxisItem):
	def __init__(self, *args, **kwargs):
		self.setScales(False,4,2)
		super().__init__(*args, **kwargs)
	def setScales(self,units,fixedScale,autoScale):
		self.fixedScale = fixedScale
		self.autoScale = autoScale
		self.units = units
	def tickStrings(self, values, scale, spacing):
		if Globals.PlotAutoScale: # or self.units:
			return [f'{v * scale:.{self.autoScale}f}' for v in values]
		else:
			return [f'{v * scale:.{self.fixedScale}f}' for v in values]

class FmtTimeAxis(pg.AxisItem):
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
	def tickStrings(self, secondList, scale, spacing):
		FormattedTimeData = []
		for sec in secondList:
			FormattedTimeData.append(FormatTimeStr(sec))
		return FormattedTimeData
'''
------------------------- PlotItem Class -------------------------------
This is the main class for plotting data.
'''
class Plot (PlotWidget):
	timestamp = time.time()
	ScreenshotsPath = None
	ScreenshotName = None
	PlotRunning = False
	PlotPaused = False
	PlotWindow = None			# Container widget for plots
	MouseXY = None				# Mouse XY data widget
	XAxisName = None			# X Axis name widget
	TopWidget = None
	@staticmethod
	def SetXAxisName():
		if Globals.PlotInfo['timeformat'] == 0:
			Plot.XAxisName.setText("X-Axis: Time in 24-hr format Hr:Min:Sec")
		elif Globals.PlotInfo['timeformat'] == 1:
			Plot.XAxisName.setText("X-Axis: Time in 12-hr format Hr:Min:Sec AM/PM")
		elif Globals.PlotInfo['timeformat'] == 2:
			Plot.XAxisName.setText("X-Axis: Delta time in seconds")
		else:
			Plot.XAxisName.setText("X-Axis: Delta time in Hr:Min:Sec")
	@staticmethod
	def ToggleCursors(state):
		for plot in Globals.PlotWidgets:
			if state:
				plot.addItem(plot.vLine, ignoreBounds=True)
				plot.addItem(plot.hLine, ignoreBounds=True)
			else:
				plot.removeItem(plot.vLine)
				plot.removeItem(plot.hLine)
	@staticmethod
	def SetPlotTheme():
		clrs = Plot.GetThemeColors()
		style = f"QWidget{{background:{clrs[1]};color:{clrs[0]}}}"
		Plot.TopWidget.setStyleSheet(style)
		Plot.PlotWindow.setStyleSheet(style)
		Plot.XAxisName.setStyleSheet(style)
		for plot in Globals.PlotWidgets: plot.setupPlot()
	@staticmethod
	def GetThemeColors():
		alpha = Globals.PlotInfo['title']['alpha']
		# text color, back color, brush color for plot interiosr text
		# if Logging - Light Green
		# if Logging paused - Light Yellow
		# If Queue too large - Light Red
		# If Plotting paused - blink background?
		if Globals.PlotInfo['theme'] == 'dark':
			return ('#ff7d7d7d', 'black', f'#{alpha:02x}000000') 
		else:
			return ('#ff7d7d7d', 'white', f'#{alpha:02x}FFFFFF')
	def __init__(self,parent=None, background='default', plotItem=None, plotnum=0, **kargs):
		super().__init__(parent=None, background='default', plotItem=None, **kargs)
		
		#-----self.showButtons()
		
		self.CalOffset = -115.0
		self.CalGain = 25.0
		self.XData = []
		self.singleEnded = True
		self.Minimum = 0.0
		self.Maximum = 0.0
		self.Average = 0.0
		self.cursorInsideView = False
		self.setMouseEnabled(not Plot.PlotRunning, y=True)
		self.setTitle("")
		self.background = background
		self.plotnum = plotnum
		#----- Legend - normally, create before plot data item (PDI)
		self.Legend = self.addLegend(offset=(2,2))
		#----- The actual plot data item (PDI) - all other options set later
		self.PDI = self.plot([1,2],[1,2])
		#----- Axis setups
		self.YaxisFormatter = FmtAxisItem(orientation='left')
		self.setAxisItems({'bottom' : FmtTimeAxis(orientation='bottom')})
		self.setAxisItems({'left' : self.YaxisFormatter})
		#----- Cursors
		self.vLine = pg.InfiniteLine(angle=90, movable=False, label="")
		self.hLine = pg.InfiniteLine(angle=0, movable=False, label="") 
		#----- Special marker lines (avg, rms, min, max, etc)
		self.avgLine = pg.InfiniteLine(angle=0, movable=False, label="")
		self.rmsLine = pg.InfiniteLine(angle=0, movable=False, label="")
		self.test = pg.PlotDataItem(pen='y')
		self.Legend.addItem(self.test, "maximum value")
		#----- Hide pyqtgraph buttons/popup menu.  Looks bad on RPi
		self.hideButtons()
		self.setMenuEnabled(False)
		self.PDI.getViewBox().setBorder(color=(192,192,192,128))
		self.PDI.getViewBox().setAutoVisible(y=True,x=True)
		self.PDI.scene().sigMouseMoved.connect(self.mouseMoved)
		self.PDI.scene().sigMouseClicked.connect(self.mouseClicked)
		#---- setupPlot is called once and then called after any dialog changes
		self.setupPlot()
		#----- Yes - this is duplicating the menu across all plots. But its easier this way
		self.popupMenu = QMenu()
		SetupAction(self,None,'Zoom to an area using Ctrl + Left Mouse drag',
            'Zoom to an area using Ctrl + Left Mouse drag',None,self.popupMenu) 
		#self.autoscaleToVisible = self.popupMenu.addAction('Set autoscaling to visible data only'
		self.autoscaleToVisible = SetupAction(self,None,'Set autoscaling to visible data only',
            'Set autoscaling for all data or only visible data',
            self.toggleAutoVisibleOnly,self.popupMenu,checkable=True,checked=True) 
		SetupAction(self,None,'Reset plot scaling',
            'Reset plot scaling to normal',
            self.resetPlotScaling,self.popupMenu) 
		self.popupMenu.addSeparator()
		self.saveImageToFile = SetupAction(self,None,'Save plot image to file',
			'Save the plot image under the cursor to a file',
            self.savePlotToFile,self.popupMenu,shortcut=f"Ctrl+Shift+{self.plotnum}")  
		self.copyImageToClipboard = SetupAction(self,None,'Copy plot image to clipboard',
			'Save the plot image under the cursor to the clipboard',
            self.copyPlotToClipboard,self.popupMenu,shortcut="Ctrl+1")
		self.popupMenu.addSeparator()
		SetupAction(self,None,'Options...','Options specific to this plot',
            self.individualPlotOptions,self.popupMenu)
		self.popupMenu.aboutToShow.connect(self.popupMenuShowing)
		self.popupMenu.aboutToHide.connect(self.popupMenuHiding)
	def thisPlot(self,plot): return self if plot == self.plotnum else None
	def setupPlot(self):
		'''
		The main function to format all of the plot items to display
		Only called when some format item changed. This function is NOT
		called with every plot draw update
		'''
		#----- Calibration
		#----- Theme
		clrs = Plot.GetThemeColors()
		self.foreground = QColor(clrs[0])
		self.background = QColor(clrs[1])
		self.brushcolor = clrs[2]
		self.setBackground(self.background)
		self.setFrameShape(QFrame.NoFrame)
		bg = self.background
		bg.setAlpha(120)
		self.bgColorHtml = f"<span style='background:{bg.name(QColor.HexArgb)}'>"
		#----- PDI
		color = Globals.PlotInfo["plot"]["linecolor"][self.plotnum]
		width = Globals.PlotInfo["plot"]["linewidth"][self.plotnum]
		style = Globals.PlotInfo["plot"]["linestyle"][self.plotnum]
		self.plotPen = pg.mkPen(color,width=width,style=style)
		self.PDI.setPen(self.plotPen)
		self.PDI.setSymbol(Globals.PlotInfo["plot"]["symbol"][self.plotnum])
		self.PDI.setSymbolSize(Globals.PlotInfo["plot"]["symbolsize"][self.plotnum])
		if Globals.PlotInfo["plot"]["symbolcolor"][self.plotnum] is None:
			self.symbolBrushColor = QColor("Transparent")
		else:
			self.symbolBrushColor = QColor(Globals.PlotInfo["plot"]["symbolcolor"][self.plotnum])
		self.PDI.setSymbolBrush(self.symbolBrushColor)
		#----- Gridlines (see below to set color of gridlines)
		XY = Globals.PlotInfo["plot"]["grids"][self.plotnum]
		self.showGrid(x=XY[0],y=XY[1],alpha=Globals.PlotInfo['grid']['alpha']/100.0)
		#----- Axis setups
		self.setYAxisInfo("Volts","V")
		# axis = Globals.PlotInfo["plot"]["yaxis"][self.plotnum]
		# self.YaxisFormatter.setScales(len(axis['units']) > 0,
			# Globals.PlotInfo['yaxisprec']['fixed'],Globals.PlotInfo['yaxisprec']['auto'])
		# axisFont = QFont()
		# axisFont.fromString(Globals.PlotInfo['axis']['font'])
		# pt = f'{axisFont.pointSize()}pt'
		#----- yaxis
		# yaxis = self.getAxis("left")
		# # MUST set before setting label style, else color get applied to the label text
		# yaxis.setPen(QColor(Globals.PlotInfo['grid']['color']))  # GRIDLINE PEN
		# weight = 'bold' if axisFont.bold() else 'normal'
		# style = 'italic' if axisFont.italic() else 'normal'
		# decor = ""
		# if axisFont.underline(): decor = 'underline'
		# if axisFont.strikeOut(): decor = decor + ' line-through'
		# if len(decor) == 0: decor = 'normal'
		# labelStyle = {'font-family' : axisFont.family(), 'font-size': pt,
					  # 'font-weight' : weight, 'font-style' : style, 
					  # 'text-decoration' : decor,
					  # 'color':Globals.PlotInfo['axis']['color']}
		# yaxis.setLabel(text=axis['text'],units=axis['units'],**labelStyle) 
		# textfilllimits =  [	(0, 0.95), 		# Never fill more than 95% of the axis
								# (4, 0.8), 	# If we already have 4 ticks with text,
											# # fill no more than 80% of the axis
								# (6, 0.6), 	# If we already have 6 ticks with text,
											# # fill no more than 60% of the axis
								# (8, 0.4),	# If we already have 8 ticks with text,
											# # fill no more than 40% of the axis)
								# (10, 0.2)]	# If we already have 10 ticks with text,
											# # fill no more than 20% of the axis)
		# yaxis.setStyle(tickFont=axisFont, textFillLimits=textfilllimits)
		# yaxis.setTextPen(QColor(Globals.PlotInfo['axis']['color']))
		#----- xaxis
		# xaxis = self.getAxis("bottom")
		# xaxis.setTextPen(QColor(Globals.PlotInfo['axis']['color']))
		# #xaxis.setTickSpacing(x=[None,None,None],y=[None,None,None])#4,1)
		# xaxis.setPen(QColor(Globals.PlotInfo['grid']['color']))  # GRIDLINE PEN
		# xaxis.setStyle(tickFont=axisFont, textFillLimits=textfilllimits)
		#----- Cursors
		self.cursorPen = pg.mkPen(QColor(Globals.PlotInfo['cursor']['color']),
			style=Globals.PlotInfo['cursor']['linestyle'],width=Globals.PlotInfo['cursor']['width'])
		self.vLine.setPen(self.cursorPen)
		self.hLine.setPen(self.cursorPen)
		#----- Avg, rms, min, max lines...
		peninfo = Globals.PlotInfo["plot"]['math']['avg']['peninfo']
		self.avgLine.setPen(pg.mkPen(QColor(peninfo['color']),width=peninfo['width'],style=peninfo['style']))
		self.removeItem(self.avgLine)
		if Globals.PlotInfo["plot"]["math"]['avg']['enabled'][self.plotnum]:
			self.addItem(self.avgLine)
		peninfo = Globals.PlotInfo["plot"]['math']['rms']['peninfo']
		self.rmsLine.setPen(pg.mkPen(QColor(peninfo['color']),width=peninfo['width'],style=peninfo['style']))
		self.removeItem(self.rmsLine)
		if Globals.PlotInfo["plot"]["math"]['rms']['enabled'][self.plotnum]:
			self.addItem(self.rmsLine)
		#----- Plot Title and Plot Data Item (PDI)
		channelname = Globals.PlotInfo["plot"]["name"][self.plotnum]
		clr = Globals.PlotInfo["title"]["color"]
		f = QFont()
		f.fromString(Globals.PlotInfo['title']['font'])
		bi = OtherTextFormat(f)
		txtvar = 'small-caps' if Globals.PlotInfo['title']['smallcaps'] else 'none'
		title = f"<span style='font-variant:{txtvar}'><span style='color:{clr}'><span style='font-family:{f.family()}'><span style='font-size:{f.pointSize()}pt'>{bi}{channelname}"	
		#----- Legend versus Title - must account for themes for background  
		self.Legend.clear()	# Remove any lines... add back in those that are enabled
		#----- Set brush for any legend that may be drawn
		if (Globals.PlotInfo['title']['inside'] or Globals.PlotInfo["plot"]["math"]['min'] or
		    Globals.PlotInfo["plot"]["math"]['max'] or Globals.PlotInfo["plot"]["math"]['avg'] or
		    Globals.PlotInfo["plot"]["math"]['rms']):
			alpha = Globals.PlotInfo['title']['alpha']
			if Globals.PlotInfo['theme'] == 'dark':
				clr = QColor(f'#{alpha:02x}000000')
			else: clr = QColor(f'#{alpha:02x}FFFFFF')
			self.Legend.setBrush(clr)
		else:
			self.Legend.setBrush(QColor(f'#00000000'))	#-- no background!
		#----- Add lines that are in the legend	
		if Globals.PlotInfo['title']['inside']:
			self.setTitle("")
			self.Legend.addItem(item=self.PDI,name=title)
		else:
			self.setTitle(title)
	def setYAxisInfo(self,AxisName,unit):
		self.unit = unit 
		self.axisName = AxisName
		axis = Globals.PlotInfo["plot"]["yaxis"][self.plotnum]
		self.YaxisFormatter.setScales(len(unit) > 0,
			Globals.PlotInfo['yaxisprec']['fixed'],Globals.PlotInfo['yaxisprec']['auto'])
		axisFont = QFont()
		axisFont.fromString(Globals.PlotInfo['axis']['font'])
		pt = f'{axisFont.pointSize()}pt'
		yaxis = self.getAxis("left")
		# MUST set before setting label style, else color get applied to the label text
		yaxis.setPen(QColor(Globals.PlotInfo['grid']['color']))  # GRIDLINE PEN
		axisFont = QFont()
		axisFont.fromString(Globals.PlotInfo['axis']['font'])
		pt = f'{axisFont.pointSize()}pt'
		weight = 'bold' if axisFont.bold() else 'normal'
		style = 'italic' if axisFont.italic() else 'normal'
		decor = ""
		if axisFont.underline(): decor = 'underline'
		if axisFont.strikeOut(): decor = decor + ' line-through'
		if len(decor) == 0: decor = 'normal'
		labelStyle = {'font-family' : axisFont.family(), 'font-size': pt,
					  'font-weight' : weight, 'font-style' : style, 
					  'text-decoration' : decor,
					  'color':Globals.PlotInfo['axis']['color']}
		#yaxis.setLabel(text=axis['text'],units=axis['units'],**labelStyle) 
		yaxis.setLabel(text=AxisName,units=unit,**labelStyle) 
		textfilllimits =  [	(0, 0.95), 		# Never fill more than 95% of the axis
								(4, 0.8), 	# If we already have 4 ticks with text,
											# fill no more than 80% of the axis
								(6, 0.6), 	# If we already have 6 ticks with text,
											# fill no more than 60% of the axis
								(8, 0.4),	# If we already have 8 ticks with text,
											# fill no more than 40% of the axis)
								(10, 0.2)]	# If we already have 10 ticks with text,
											# fill no more than 20% of the axis)
		yaxis.setStyle(tickFont=axisFont, textFillLimits=textfilllimits)
		yaxis.setTextPen(QColor(Globals.PlotInfo['axis']['color']))
		#----- xaxis
		xaxis = self.getAxis("bottom")
		xaxis.setTextPen(QColor(Globals.PlotInfo['axis']['color']))
		#xaxis.setTickSpacing(x=[None,None,None],y=[None,None,None])#4,1)
		xaxis.setPen(QColor(Globals.PlotInfo['grid']['color']))  # GRIDLINE PEN
		xaxis.setStyle(tickFont=axisFont, textFillLimits=textfilllimits)		
	def returnColor(self,val):
		if val >= 0:	return Globals.PlotInfo['cursortextcolorpos']
		else:			return Globals.PlotInfo['cursortextcolorneg']
	def changeScale(self):
		'''
		Only called if Autoscale is toggled, AutoScaletoVisibleItems is toggled
		or the user changed the fixed scale values
		'''
		minmax = Globals.PlotInfo["plot"]["range"][self.plotnum]
		if minmax is not None:
			self.setYRange(minmax[1],minmax[0])
		else:
			if Globals.PlotAutoScale:
				self.enableAutoRange(ViewBox.YAxis,True)
			else:
				self.enableAutoRange(ViewBox.YAxis,False)
				#if gainChanged:	# Need a PlotAutoToggleState to know when to redo scale!!
				maxVal = 2.0 * Globals.Vref / float(Globals.ChannelGains[self.plotnum])
				#-----NEW if either From or To Mux is GND, then minval is ALWAYS 0.0
				if self.singleEnded: self.setYRange(maxVal,0.0)
				else: self.setYRange(maxVal,-maxVal)
		if len(self.XData) > 0:
			self.setXRange(self.XData[0]-int(Globals.XAxisTimePeriod),self.XData[0])
		else:
			self.setXRange(-int(Globals.XAxisTimePeriod),0.0)
	def window_rms(self,a, window_size):
		if len(a) > window_size:
			a2 = np.power(a,2)
			fill = np.zeros((window_size-1,))
			for i in range(window_size-1):
				fill[i] = a2[len(a2)-i-1]
			window = np.ones(window_size) / float(window_size)
			data = np.convolve(a2, window, 'valid')
			data = np.insert(data,len(data)-1,fill)
			return np.sqrt(data)
		return a
	def moving_average(self,x,window_size):
		# x shape is (nn,)
		if len(x) > window_size:
			fill = np.zeros((window_size-1,))
			for i in range(window_size-1):
				fill[i] = x[len(x)-i-1]
			data = np.convolve(x, np.ones(window_size), 'valid') / float(window_size)
			data = np.insert(data,len(data)-1,fill)
			return data
		return x
		#----- now insert w-1 values at beginning = x[0]
	def doPlot(self,XData,YData):
		'''
		The actual plot update occurs here.
		TODO: The XRange should be set based on whether the user has
		zoomed in/out or not.
		'''
		self.XData = XData
		if len(XData) > 0:
			if Globals.PlotInfo["plot"]["math"]['filter'][self.plotnum][0] == "":
				self.PDI.setData(XData,YData)
			elif Globals.PlotInfo["plot"]["math"]['filter'][self.plotnum][0] == "avg": 
				self.PDI.setData(XData,self.moving_average(YData,Globals.PlotInfo["plot"]["math"]['filter'][self.plotnum][1]))
			else:
				self.PDI.setData(XData,self.window_rms(YData,Globals.PlotInfo["plot"]["math"]['filter'][self.plotnum][1]))
			self.setXRange(XData[0]-int(Globals.XAxisTimePeriod),XData[0])
			#----- Min/max marker lines
			if Globals.PlotInfo["plot"]["math"]['min']['enabled'][self.plotnum]:
				self.Minimum = np.min(YData)
			if Globals.PlotInfo["plot"]["math"]['max']['enabled'][self.plotnum]:
				self.Maximum = np.max(YData)
			if Globals.PlotInfo["plot"]["math"]['avg']['enabled'][self.plotnum]:
				self.Average = np.average(YData)
				self.avgLine.setPos(self.Average)
				if self.unit != '':
					self.avgstr = f"<span style='color:black;background:{self.brushcolor};font-size:8pt;'>AVG: {pg.siFormat(self.Average, precision=5, suffix=self.unit)}</span>"
				else: 
					self.avgstr = f"A<span style='color:black;background:{self.brushcolor};font-size:8pt;'>AVG: {self.Average:.{Globals.PlotInfo['yaxisprec']['fixed']}}</span>"
				self.avgLine.label.setHtml(self.avgstr)
			if Globals.PlotInfo["plot"]["math"]['rms']['enabled'][self.plotnum]:
				self.rms = np.sqrt(np.mean(YData**2))
				self.rmsLine.setPos(self.rms)
				if self.unit != '':
					self.rmsstr = f"<span style='color:black;background:{self.brushcolor};font-size:8pt;'>RMS: {pg.siFormat(self.rms, precision=5, suffix=self.unit)}</span>"
				else: 
					self.rmsstr = f"A<span style='color:black;background:{self.brushcolor};font-size:8pt;'>RMS: {self.rms:.{Globals.PlotInfo['yaxisprec']['fixed']}}</span>"
				self.rmsLine.label.setHtml(self.rmsstr)
		else:
			self.setXRange(-int(Globals.XAxisTimePeriod),0.0)
		self.invertX(not Globals.ScrollRightToLeft)
		self.mouseMoved(self.mapFromGlobal(QCursor.pos()))
	def mouseMoved(self,evt):
		self.setMouseEnabled(x=not Plot.PlotRunning, y=True)
		pos = self.getViewBox().mapSceneToView(evt)
		if self.viewRect().contains(pos):
			if self.unit != '':
				ystr = pg.siFormat(pos.y(), precision=5, suffix=self.unit)
			else: ystr = f"{pos.y():.{Globals.PlotInfo['yaxisprec']['fixed']}}"
			timestr = FormatTimeStr(pos.x(),True)
			
			def mclr(n): 
				return Globals.PlotInfo['cursor']['negtextclr'] if n < 0 \
						else Globals.PlotInfo['cursor']['postextclr']						
			Plot.MouseXY.setText(
				f"<span style='color:{self.foreground}'>{Globals.PlotInfo['plot']['name'][self.plotnum]} "
				f"X: </span><span style='color:{mclr(pos.x())}'>{timestr}</span>"
				f"<span style='color:{self.foreground}'> Y: </span><span style='color:{mclr(pos.y())}'>{ystr:s}")
			if Globals.PlotInfo['cursor']['enabled']:
				self.vLine.setPos(pos.x())
				self.hLine.setPos(pos.y())
				if Globals.PlotInfo['cursor']['showtext']:
					f = f"<span style='background:{self.brushcolor}; color:"
					self.hLine.label.setHtml(f"{f}{mclr(pos.y())};font-size:8pt;'>{ystr:s}</span>")
					self.vLine.label.setHtml(f"{f}{mclr(pos.x())};font-size:8pt;'>{timestr}</span>")
			self.cursorInsideView = True
		else:
			if Globals.PlotInfo['cursor']['enabled']:
				if not Plot.PlotRunning: Plot.MouseXY.setText("")
				self.vLine.setPos(-10.0e10)
				self.hLine.setPos(-10.0e10)
			self.cursorInsideView = False
	def mousePressEvent(self,evt):
		if evt.button() == 1:	# left mouse down:
			modifiers = QApplication.keyboardModifiers()
			if modifiers == Qt.ControlModifier:	# zoom box
				self.getViewBox().setMouseMode(ViewBox.RectMode)
			else:	# pan
				self.getViewBox().setMouseMode(ViewBox.PanMode)
		super().mousePressEvent(evt)
	def mouseClicked(self,evt):
		if evt.button() == 2:	# right mouse click
			self.popupMenu.exec_(QCursor.pos())
	def popupMenuShowing(self):
		self.autoscaleToVisible.setEnabled(Globals.PlotAutoScale)
	def popupMenuHiding(self):
		pass
	def toggleAutoVisibleOnly(self):
		state = self.getViewBox().getState()
		self.getViewBox().setAutoVisible(y=not state['autoVisibleOnly'][1]) 
		self.changeScale()
	def resetPlotScaling(self):
		#----- ALL OF THIS NEEDS REWORK!!
		self.changeScale()
	def copyPlotToClipboard(self):
		QApplication.clipboard().setPixmap(self.grab())
	def savePlotToFile(self):
		path = Plot.ScreenshotsPath + "/" + Plot.ScreenshotName + "_" + \
			datetime.datetime.now(). \
			strftime(Globals.DefaultTimestampFormat) + \
			"." + Globals.DefaultScreenshotFormat.lower()    
		pixmap = self.grab()
		pixmap.save(path,Globals.DefaultScreenshotFormat)
	def individualPlotOptions(self):
		PlotOptionsDialog(self,"Plot options",self).exec_()
		
class PlotOptionsDialog ( QDialog ):
	def __init__(self, parent, title, plot, commonOnly = False ):
		QDialog.__init__(self,flags=Qt.Dialog)
		self.parent = parent
		self.title = title
		self.setWindowTitle(title)
		self.plot = plot
		#self.resize(500, 500)
		MainGrid = QGridLayout(self)
		#MainGrid.setColumnMinimumWidth(0,400)

		self.NoteBook = QTabWidget()
		MainGrid.addWidget(self.NoteBook,0,0)
		if not commonOnly:
			tab = PlotPage(self.NoteBook,self.parent,self.plot)
			self.NoteBook.addTab(tab,"Plot")
		tab = CommonPlotOptionsPage(self.NoteBook,self.parent)
		self.NoteBook.addTab(tab,"Common")
		
		bbox = QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Apply|QDialogButtonBox.Help|QDialogButtonBox.Reset)
		AddResetIcon(bbox)  
		AddHelpIcon(bbox)
		bbox.clicked.connect(self.Clicked)
		MainGrid.addWidget(bbox,11,0)
	def Clicked(self,button):
		if button.text() == "Help":
			WebHelp('Plot Options.html')
		elif button.text() == "Reset":
			QMessageBox.information(self,"ON MY TODO LIST","Reset to default values not implemented yet!",QMessageBox.Ok)
		else:	# Apply or OK
			ok = True
			for i in range(self.NoteBook.count()):
				ok = ok and self.NoteBook.widget(i).ApplyChanges()
			if ok:
				for plot in Globals.PlotWidgets: plot.setupPlot()
				if button.text() =="OK": self.close()

class PlotPage ( QWidget ):
	def __init__(self, parent, app, plot):
		super().__init__()
		self.parent = parent
		self.app = app
		self.plot = plot
		self.initUI()
	def initUI(self):
		self.Stack = QStackedWidget(self)
		
		self.leftlist = QListWidget ()
		self.leftlist.currentRowChanged.connect(self.display)

		self.leftlist.addItem ('Lines')
		stack = QWidget()
		layout = QFormLayout(stack)
		clrButton = SetupButton(name="Color",icon=QIcon("Assets/color-picker.png"),
			callback=self.PenColorClicked,helptext="Pick a plot line color")
		layout.addRow(QLabel("Color:"),clrButton)
		self.PenWidth = SetupSpinBox(minval=1,maxval=10,val=Globals.PlotInfo['plot']['linewidth'][self.plot.plotnum],
			callback=self.PenWidthChanged,helptext="Set width of plot pen")
		layout.addRow(QLabel("Width:"),self.PenWidth)
		self.styles = [Qt.SolidLine,Qt.DashLine,Qt.DotLine,Qt.DashDotLine,Qt.DashDotDotLine]
		self.linestyle = SetupCombo(items=['Solid','Dashed','Dotted','DashDot','DashDotDot'],
			callback=self.StylesChanged,helptext="Select style of plot markers")
		style = Globals.PlotInfo['plot']['linestyle'][self.plot.plotnum]
		self.linestyle.setCurrentIndex(self.styles.index(style))
		layout.addRow(QLabel("Style"),self.linestyle)
		self.antialias = SetupCheckbox(text="Anti-aliasing (can impact plot performance)",callback=self.ToggleAntiAlias,
			helptext="Apply anti-aliasing to this plot",checked=self.plot.PDI.opts['antialias'])
		layout.addRow(self.antialias)
		self.Stack.addWidget(stack)
		
		self.leftlist.addItem('Markers')
		stack = QWidget()
		layout = QFormLayout(stack)
		l = QLabel('<p><span style="font-size:12pt"><span style="color: blue"><b>Note:</b></span> '
			'Using markers with multiple plots will impact plotting performance.</span></p>')
		l.setWordWrap(True)
		layout.addRow(l)
		self.markers = SetupCombo(items=['No Marker','Circle','Square','DownTriangle','Diamond','Cross'],
			callback=self.MarkersChanged,helptext="Select style of plot markers")
		sym = Globals.PlotInfo['plot']['symbol'][self.plot.plotnum]
		if sym is None: sym = '?'
		self.markers.setCurrentIndex(['?','o', 's', 't', 'd', '+'].index(sym))
		layout.addRow(QLabel("Type:"),self.markers)
		self.MarkerSize = SetupSpinBox(minval=4,maxval=20,val=Globals.PlotInfo['plot']['symbolsize'][self.plot.plotnum],
			callback=self.MarkerSizeChanged,helptext="Set size of the marker")
		layout.addRow(QLabel("Size:"),self.MarkerSize)
		hl = QHBoxLayout()
		self.markerfillcolor = Globals.PlotInfo['plot']['symbolcolor'][self.plot.plotnum]
		self.NoFill = SetupCheckbox(text="No fill color",callback=self.NoFillClicked,
			helptext="No fill color on markers",checked=self.markerfillcolor is None)
		if self.markerfillcolor is None:
			self.markerfillcolor = Globals.PlotInfo['plot']['linecolor'][self.plot.plotnum]
		hl.addWidget(self.NoFill)
		self.markerfillbutton = SetupButton(name="Color",icon=QIcon("Assets/color-picker.png"),
			callback=self.MarkerFillColorClicked,helptext="Pick a marker fill color")
		hl.addWidget(self.markerfillbutton)
		layout.addRow(QLabel("Fill color:"),hl)
		self.Stack.addWidget(stack)
		
		self.leftlist.addItem('Gridlines')
		stack = QWidget()
		layout = QFormLayout(stack)
		vl = QVBoxLayout()
		self.HGrids = SetupCheckbox(text="Horizontal gridlines",callback=self.GridlinesChecked,
			helptext="Show Horizontal gridlines",checked=Globals.PlotInfo["plot"]["grids"][self.plot.plotnum][1])
		self.VGrids = SetupCheckbox(text="Vertical gridlines",callback=self.GridlinesChecked,
			helptext="Show Vertical gridlines",checked=Globals.PlotInfo["plot"]["grids"][self.plot.plotnum][0])
		vl.addWidget(self.HGrids)
		vl.addWidget(self.VGrids)
		vl.addStretch(1000)
		layout.addRow(vl)
		self.Stack.addWidget(stack)
		
		self.leftlist.addItem('Y Axis')
		stack = QWidget()
		layout = QFormLayout(stack)
		layout.addRow(QLabel("Y Axis name and units are now set in Calibration!"))
		self.YAxisName = SetupEdit(text=Globals.PlotInfo['plot']['yaxis'][self.plot.plotnum]['text'],
			callback=self.YAxisNameChanged,helptext="Enter YAxis name")
		self.YAxisName.setEnabled(False)
		layout.addRow("Axis name:",self.YAxisName)
		hl = QHBoxLayout()
		self.YAxisUnits = SetupEdit(text=Globals.PlotInfo['plot']['yaxis'][self.plot.plotnum]['units'],
			callback=self.YAxisUnitsChanged,helptext="Enter optional units for YAxis")
		self.YAxisUnits.setEnabled(False)
		hl.addWidget(self.YAxisUnits)
		b = SetupButton(name="",icon=QIcon("Assets/help.png"),
			callback=self.AxisUnitsHelpClicked,helptext="Explain what <b>Axis Units</b> are!")
		b.setEnabled(False)
		hl.addWidget(b)
		layout.addRow("Axis units:",hl)
		#---- Min Max limits on plot --- overrides Autoscale
		layout.addRow(HorzLine())
		layout.addRow(QLabel("Manually set Min/Max Y-axis limits on this plot"))
		grid = QHBoxLayout()
		self.ManualLimits = SetupRadio(text="Manually",callback=self.setYAxisLimitsChanged,
			helptext="Manually set Y-Axis min/max limits")
		grid.addWidget(self.ManualLimits)
		self.AutoLimits = SetupRadio(text="Automatically",callback=self.setYAxisLimitsChanged,
			helptext="Let microLogger set the Y-Axis min/max limits")
		grid.addWidget(self.AutoLimits)
		layout.addRow(QLabel("Limits set:"),grid)
		self.ranges = Globals.PlotInfo['plot']['range'][self.plot.plotnum]
		if self.ranges is None:
			self.ranges = [-5.0,5.0] 
		self.minVal = SetupNumberEdit(number=float(self.ranges[0]),
			callback=self.minValChanged,helptext="Enter minimum value for the plot")
		layout.addRow(QLabel("Minimum value:"),self.minVal)
		self.maxVal = SetupNumberEdit(number=float(self.ranges[1]),
			callback=self.maxValChanged,helptext="Enter maximum value for the plot")
		layout.addRow(QLabel("Maximum value:"),self.maxVal)
		self.Stack.addWidget(stack)
		
		self.leftlist.addItem('Math')
		stack = QWidget()
		layout = QFormLayout(stack)
		
		gb = QGroupBox("Plot data filters")
		l = QFormLayout(gb)
		hbox = QHBoxLayout()
		self.NoFilter = SetupRadio(text="None",callback=self.PlotFilterChanged,
			helptext="No filter applied to the data")
		hbox.addWidget(self.NoFilter)
		self.MovingAverage = SetupRadio(text="Moving average",callback=self.PlotFilterChanged,
			helptext="Apply a moving average filter to the data")
		hbox.addWidget(self.MovingAverage)
		self.MovingRMS = SetupRadio(text="Moving RMS",callback=self.PlotFilterChanged,
			helptext="Apply a moving average filter to the data")
		hbox.addWidget(self.MovingRMS)
		l.addRow(hbox)
		l.addRow(QLabel("       Window width"),SetupSlider(minval=2,maxval=200,
			val=Globals.PlotInfo["plot"]["math"]['filter'][self.plot.plotnum][1],
			callback=self.MvgAvgWindowChanged,helptext="Set window width for the moving average"))
		layout.addRow(gb)
		if Globals.PlotInfo["plot"]["math"]['filter'][self.plot.plotnum][0] == "":
			self.NoFilter.setChecked(True)
		elif Globals.PlotInfo["plot"]["math"]['filter'][self.plot.plotnum][0] == "avg":
			self.MovingAverage.setChecked(True)
		else: self.MovingRMS.setChecked(True)

		gb = QGroupBox("Display data")
		l = QFormLayout(gb)
		math = Globals.PlotInfo["plot"]["math"]
		l.addRow(SetupCheckbox(text="Calculate/display average of the plot data",callback=self.AverageChecked,
			helptext="Toggle calculating the average of the plot data",checked=math['avg']['enabled'][self.plot.plotnum]))
		l.addRow(SetupCheckbox(text="Calculate/display rms of the plot data",callback=self.RMSChecked,
			helptext="Toggle calculating the rms value of the plot data",checked=math['rms']['enabled'][self.plot.plotnum]))
		l.addRow(SetupCheckbox(text="Display minimum of the plot data",callback=self.MinimumChecked,
			helptext="Toggle displaying minimum of the plot data",checked=math['min']['enabled'][self.plot.plotnum]))
		l.addRow(SetupCheckbox(text="Display maximum of plot data",callback=self.MaximumChecked,
			helptext="Toggle displaying maximum of the plot data",checked=math['max']['enabled'][self.plot.plotnum]))
		layout.addRow(gb)
		self.Stack.addWidget(stack)

		hbox = QHBoxLayout(self)
		hbox.addWidget(self.leftlist)
		vb = QVBoxLayout()
		self.commonLabel = QLabel("")
		self.commonLabel.setAlignment(Qt.AlignCenter)
		self.commonLabel.setFont(QFont("Arial",12))
		vb.addWidget(self.commonLabel)
		vb.addWidget(self.Stack)
		hbox.addLayout(vb)

		self.setLayout(hbox)
		
		#--- Initialize
		self.NoFillClicked(None)
		self.leftlist.setCurrentRow(0)
		if self.ranges is None:
			self.AutoLimits.click()
		else: 
			self.ManualLimits.click()
	def display(self,i):
		self.Stack.setCurrentIndex(i)
		self.commonLabel.setText(f"<p>Channel {self.plot.plotnum+1} {self.leftlist.currentItem().text()} options</p><p>'{Globals.PlotInfo['plot']['name'][self.plot.plotnum]}'</p>")
	def ApplyChanges(self):
		OK = True
		if self.ManualLimits.isChecked(): 
			OK = self.minVal.Value != None and self.maxVal.Value != None
			OK = OK and self.minVal.Value < self.maxVal.Value
			if not OK:
				QMessageBox.critical(self,"Error in YAxis limits!",
					f"YAxis limits are incorrect!",QMessageBox.Ok)
		return OK
	def PenColorClicked(self):
		clr = Globals.PlotInfo['plot']['linecolor'][self.plot.plotnum]
		clr = QColorDialog.getColor(QColor(clr),
			self,"Select plot cursor color color") #,QColorDialog.ShowAlphaChannel)
		if clr.isValid():
			Globals.PlotInfo['plot']['linecolor'][self.plot.plotnum] = clr.name() #QColor.HexArgb)
	def PenWidthChanged(self,val):
		Globals.PlotInfo['plot']['linewidth'][self.plot.plotnum] = val
	def ToggleAntiAlias(self,val):
		self.plot.PDI.opts['antialias'] = self.antialias.isChecked()
	def StylesChanged(self,val):
		style = self.styles[self.linestyle.currentIndex()]
		Globals.PlotInfo['plot']['linestyle'][self.plot.plotnum] = style
	def MarkersChanged(self,val):
		if self.markers.currentIndex() == 0: sym = None
		else: sym = ['?','o', 's', 't', 'd', '+'][self.markers.currentIndex()]
		Globals.PlotInfo['plot']['symbol'][self.plot.plotnum] = sym
	def MarkerSizeChanged(self,val):
		Globals.PlotInfo['plot']['symbolsize'][self.plot.plotnum] = val
	def NoFillClicked(self,val):
		self.markerfillbutton.setEnabled(not self.NoFill.isChecked())
		if self.NoFill.isChecked():
			Globals.PlotInfo['plot']['symbolcolor'][self.plot.plotnum] = None
		else:
			Globals.PlotInfo['plot']['symbolcolor'][self.plot.plotnum] = self.markerfillcolor
	def MarkerFillColorClicked(self):
		clr = QColorDialog.getColor(QColor(self.markerfillcolor),
			self,"Select plot cursor color color",QColorDialog.ShowAlphaChannel)
		if clr.isValid():
			Globals.PlotInfo['plot']['symbolcolor'][self.plot.plotnum] = clr.name(QColor.HexArgb)
			self.markerfillcolor = clr.name(QColor.HexArgb)
	def GridlinesChecked(self,state):
		Globals.PlotInfo["plot"]["grids"][self.plot.plotnum][1] = self.HGrids.isChecked()
		Globals.PlotInfo["plot"]["grids"][self.plot.plotnum][0] = self.VGrids.isChecked()
	def YAxisNameChanged(self,val):
		Globals.PlotInfo['plot']['yaxis'][self.plot.plotnum]['text'] = val
	def YAxisUnitsChanged(self,val):
		Globals.PlotInfo['plot']['yaxis'][self.plot.plotnum]['units'] = val
	def AxisUnitsHelpClicked(self):
		UnitInfo()
	def setYAxisLimitsChanged(self,state):
		if self.AutoLimits.isChecked():
			Globals.PlotInfo['plot']['range'][self.plot.plotnum] = None
		else:
			Globals.PlotInfo['plot']['range'][self.plot.plotnum] = self.ranges
			self.minVal.setText(str(self.ranges[0]))
			self.maxVal.setText(str(self.ranges[1]))
		self.minVal.setEnabled(self.ManualLimits.isChecked())
		self.maxVal.setEnabled(self.ManualLimits.isChecked())
	def minValChanged(self,val):
		self.ranges[0] = self.minVal.Value
		Globals.PlotInfo['plot']['range'][self.plot.plotnum] = self.ranges
	def maxValChanged(self,val):
		self.ranges[1] = self.maxVal.Value
		Globals.PlotInfo['plot']['range'][self.plot.plotnum] = self.ranges
	def PlotFilterChanged(self,val):
		if self.NoFilter.isChecked():
			Globals.PlotInfo["plot"]["math"]['filter'][self.plot.plotnum][0] = ""
		elif self.MovingAverage.isChecked():
			Globals.PlotInfo["plot"]["math"]['filter'][self.plot.plotnum][0] = "avg"
		else: Globals.PlotInfo["plot"]["math"]['filter'][self.plot.plotnum][0] = "rms"
	def MovingAvgChecked(self,button):
		Globals.PlotInfo["plot"]["math"]['filter'][self.plot.plotnum][0] = button.isChecked()
	def MvgAvgWindowChanged(self,val):
		Globals.PlotInfo["plot"]["math"]['filter'][self.plot.plotnum][1] = val
	def AverageChecked(self,button):
		Globals.PlotInfo["plot"]["math"]['avg']['enabled'][self.plot.plotnum] = button.isChecked()
	def RMSChecked(self,button):
		Globals.PlotInfo["plot"]["math"]['rms']['enabled'][self.plot.plotnum] = button.isChecked()
	def MinimumChecked(self,button):
		Globals.PlotInfo["plot"]["math"]['min']['enabled'][self.plot.plotnum] = button.isChecked()
	def MaximumChecked(self,button):
		Globals.PlotInfo["plot"]["math"]['max']['enabled'][self.plot.plotnum] = button.isChecked()

class CommonPlotOptionsPage ( QWidget ):
	def __init__(self, parent, app):
		super().__init__()
		self.parent = parent
		self.app = app
		self.plot = plot
		self.initUI()
	def initUI(self):
		self.Stack = QStackedWidget(self)
		
		self.leftlist = QListWidget ()
		self.leftlist.currentRowChanged.connect(self.display)

		self.leftlist.addItem ('Plot Theme')
		stack = QWidget()
		layout = QFormLayout(stack)
		hb = QHBoxLayout()
		self.LightTheme = SetupRadio(text="Light",callback=self.ThemeClicked,
			helptext="Change overall plot theme to a light color")
		hb.addWidget(self.LightTheme)
		self.DarkTheme = SetupRadio(text="Dark",callback=self.ThemeClicked,
			helptext="Change overall plot theme to a dark color")
		hb.addWidget(self.DarkTheme)
		layout.addRow(QLabel("Plot color theme:"),hb)
		self.Stack.addWidget(stack)
		if Globals.PlotInfo['theme'] == 'light' : self.LightTheme.setChecked(True)
		else: self.DarkTheme.setChecked(True)
	
		self.leftlist.addItem ('Plot Title')
		stack = QWidget()
		layout = QFormLayout(stack)
		layout.addRow("Font:",SetupButton(name="Font",icon=QIcon("Assets/fonts.png"),
			callback=self.TitleFontClicked,helptext="Select a plot title font and size"))
			#<p style="font-variant:small-caps;">Small Caps Can Be Useful... But Don't OverDo It!.</p>
		self.UseSmallCaps = SetupCheckbox(text="Use small Caps in title font",callback=self.UseSmallCapsClicked,
			helptext="Enable small caps in the title font",checked=Globals.PlotInfo['title']['smallcaps'])
		self.UseSmallCaps.setEnabled(False)	# Disable for now...
		layout.addRow(self.UseSmallCaps)
		layout.addRow(QLabel("<p style='font-variant:small-caps;'><b>An Example of Small Caps</b></p>"))
		layout.addRow(QLabel("Color:"),SetupButton(name="Color",icon=QIcon("Assets/color-picker.png"),
			callback=self.PlotTitleColorClicked,helptext="Pick a plot title color"))
		#----
		grid = QHBoxLayout()
		self.Inside = SetupRadio(text="Inside plot",callback=self.InsideClicked,
			helptext="Inside of plot in upper left corner")
		grid.addWidget(self.Inside)
		self.Outside = SetupRadio(text="Above plot",callback=self.InsideClicked,
			helptext="Centered above the plot ")
		grid.addWidget(self.Outside)
		layout.addRow(QLabel("Location of title:"),grid)
		if Globals.PlotInfo['title']['inside'] : self.Inside.setChecked(True)
		else: self.Outside.setChecked(True)
		self.titleAlphaSlider = SetupSlider(minval=0,maxval=255,val=Globals.PlotInfo['title']['alpha'],
			callback=self.titleAlphaSliderChanged,helptext="Set transparency of the title background")
		self.alphaLabel = QLabel("Background transparency:")
		layout.addRow(self.alphaLabel,self.titleAlphaSlider)
		self.InsideClicked(None)
		self.Stack.addWidget(stack)
		
		self.leftlist.addItem ('X/Y Axis')
		stack = QWidget()
		layout = QFormLayout(stack)
		layout.addRow("Font:",SetupButton(name="Font:",icon=QIcon("Assets/fonts.png"),
			callback=self.AxisFontClicked,helptext="Select an X/Y axis text font and size"))
		layout.addRow(QLabel("Tick color:"),SetupButton(name="Color",icon=QIcon("Assets/color-picker.png"),
			callback=self.AxisTickColorClicked,helptext="Pick the X/Y Axis tick color"))
		layout.addRow(HorzLine())
		l = QLabel("<p>Y axis precision</p><p>(number of digits <u>after</u> the decimal point)</p>")
		l.setWordWrap(True)
		layout.addRow(l)
		layout.addRow(QLabel("With autocale:"),SetupSpinBox(minval=0,maxval=6,val=Globals.PlotInfo['yaxisprec']['auto'],
			callback=self.DigitsAutoscaleChanged,helptext="Set number of digits precision with autoscaling applied"))
		layout.addRow(QLabel("Without autoscale:"),SetupSpinBox(minval=0,maxval=6,val=Globals.PlotInfo['yaxisprec']['fixed'],
			callback=self.DigitsNoAutoscaleChanged,helptext="Set number of digits precision with no autoscaling"))
		layout.addRow(HorzLine())
		self.TimeScaleFormat = SetupCombo(items=["24-hr Hr:Min:Sec","12-hr Hr:Min:Sec AM/PM",
			"Delta time (sec)", "Delta time (Hr:Min:Sec)"],
			callback=self.TimeScaleFormatChanged,helptext="X Axis time scale format")
		self.TimeScaleFormat.setCurrentIndex(Globals.PlotInfo['timeformat'])
		layout.addRow(QLabel("Time scale format:"),self.TimeScaleFormat)	
		self.Stack.addWidget(stack)

		self.leftlist.addItem ('Gridlines')
		stack = QWidget()
		layout = QFormLayout(stack)
		layout.addRow(QLabel("Color:"),SetupButton(name="Color",icon=QIcon("Assets/color-picker.png"),
			callback=self.AxisGridColorClicked,helptext="Pick the gridline color"))
		self.alphaSlider = SetupSlider(minval=0,maxval=100,val=Globals.PlotInfo['grid']['alpha'],
			callback=self.alphaChanged,helptext="Set transparency of the gridlines")
		layout.addRow("Transparency:",self.alphaSlider)
		self.Stack.addWidget(stack)
				
		self.leftlist.addItem ('Cursors')
		stack = QWidget()
		layout = QFormLayout(stack)
		layout.addRow(SetupCheckbox(text="Enabled",callback=self.CursorsChecked,
			helptext="Toggle cursors in plot displays On/Off",checked=Globals.PlotInfo['cursor']['enabled']))
		layout.addRow(SetupCheckbox(text="Show X/Y position on plot with cursors",callback=self.ShowCursorTextChecked,
			helptext="Toggle viewing cursor position with cursors On/Off",checked=Globals.PlotInfo['cursor']['showtext']))
		layout.addRow(QLabel("Color:"),SetupButton(name="Color",icon=QIcon("Assets/color-picker.png"),
			callback=self.CursorColorClicked,helptext="Pick a cursor color"))
		self.styles = [Qt.SolidLine,Qt.DashLine,Qt.DotLine,Qt.DashDotLine,Qt.DashDotDotLine]
		self.cursorlinestyle = SetupCombo(items=['Solid','Dashed','Dotted','DashDot','DashDotDot'],
			callback=self.cursorlinestyleChanged,helptext="Select style of cursor lines")
		self.cursorlinestyle.setCurrentIndex(self.styles.index(Globals.PlotInfo['cursor']['linestyle']))
		layout.addRow(QLabel("Line style:"),self.cursorlinestyle)
		self.CursorPenWidth = SetupSpinBox(minval=1,maxval=10,val=Globals.PlotInfo['cursor']['width'],
			callback=self.CursorPenWidthChanged,helptext="Set width of cursors")
		layout.addRow(QLabel("Width:"),self.CursorPenWidth)


		layout.addRow(HorzLine())
		l = QLabel("<span style='color:blue;'><b>Note:</b></span> the cursor text font <b>only</b> applies to the cursor postion text displayed above the plots.")
		l.setWordWrap(True)
		l.setFont(QFont("Piboto",10))
		layout.addRow(l)
		layout.addRow("Cursor text font:",SetupButton(name="Font",icon=QIcon("Assets/fonts.png"),
			callback=self.CursorFontClicked,helptext="Select a cursor text font and size"))
		layout.addRow(QLabel("Select colors for cursor text values"))
		layout.addRow(QLabel("Positive values:"),SetupButton(name="Color",icon=QIcon("Assets/color-picker.png"),
			callback=self.CursorTextColorPosClicked,helptext="Pick a cursor text color for positive values"))
		layout.addRow(QLabel("Negative values:"),SetupButton(name="Color",icon=QIcon("Assets/color-picker.png"),
			callback=self.CursorTextColorNegClicked,helptext="Pick a cursor text color for negative values"))
		self.Stack.addWidget(stack)
		
		hbox = QHBoxLayout(self)
		hbox.addWidget(self.leftlist)
		vb = QVBoxLayout()
		self.commonLabel = QLabel("Common plot options")
		self.commonLabel.setAlignment(Qt.AlignCenter)
		self.commonLabel.setFont(QFont("Arial",12))
		vb.addWidget(self.commonLabel)
		vb.addWidget(self.Stack)
		hbox.addLayout(vb)
		self.setLayout(hbox)
		
		self.leftlist.setCurrentRow(0)
	def display(self,i):
		self.Stack.setCurrentIndex(i)
		self.commonLabel.setText(f"Common plot options - {self.leftlist.currentItem().text()}")
	def ApplyChanges(self):
		return True
	def ThemeClicked(self,state):
		Globals.PlotInfo['theme'] = 'light' if self.LightTheme.isChecked() else 'dark'
		Plot.SetPlotTheme()
	def TitleFontClicked(self,state):
		f = QFont()
		f.fromString(Globals.PlotInfo['title']['font'])
		font, ok = QFontDialog.getFont(f, None,"Select plot title font")
		if ok:
			Globals.PlotInfo['title']['font'] = font.toString()
	def UseSmallCapsClicked(self,state):
		Globals.PlotInfo['title']['smallcaps'] = self.UseSmallCaps.isChecked()
	def PlotTitleColorClicked(self):
		clr = QColorDialog.getColor(QColor(Globals.PlotInfo['title']['color']),
			self,"Select plot title color",QColorDialog.ShowAlphaChannel)
		if clr.isValid():
			Globals.PlotInfo['title']['color'] = clr.name(QColor.HexArgb)
	def InsideClicked(self,state):
		Globals.PlotInfo['title']['inside'] = self.Inside.isChecked()
		self.titleAlphaSlider.setEnabled(self.Inside.isChecked())
		self.alphaLabel.setEnabled(self.Inside.isChecked())
	def titleAlphaSliderChanged(self,val):
		Globals.PlotInfo['title']['alpha'] = val
	def AxisFontClicked(self):
		f = QFont()
		f.fromString(Globals.PlotInfo['axis']['font'])
		font, ok = QFontDialog.getFont(f, None,"Select X/Y Axis text font")
		if ok:
			Globals.PlotInfo['axis']['font'] = font.toString()
	def AxisTickColorClicked(self):
		self.ChooseColor('axis','color',"Select X/Y axis tick color")
	def AxisGridColorClicked(self):
		self.ChooseColor('grid','color',"Select X/Y axis grid color",showAlpha=False)
	def alphaChanged(self,val):
		Globals.PlotInfo['grid']['alpha'] = val
	def DigitsNoAutoscaleChanged(self,val):
		Globals.PlotInfo['yaxisprec']['fixed'] = val
	def DigitsAutoscaleChanged(self,val):
		Globals.PlotInfo['yaxisprec']['auto'] = val
	def TimeScaleFormatChanged(self,val):
		Globals.PlotInfo['timeformat'] = self.TimeScaleFormat.currentIndex()
		Plot.SetXAxisName()
	def CursorsChecked(self,button):
		Globals.PlotInfo['cursor']['enabled'] = button.isChecked()
		Plot.ToggleCursors(button.isChecked())
	def ShowCursorTextChecked(self,button):
		Globals.PlotInfo['cursor']['showtext'] = button.isChecked()	
	def CursorFontClicked(self):
		f = QFont()
		f.fromString(Globals.PlotInfo['cursor']['font'])
		font, ok = QFontDialog.getFont(f, None,"Select cursor text font")
		if ok:
			Globals.PlotInfo['cursor']['font'] = font.toString()
			Plot.MouseXY.setFont(font)
	def CursorColorClicked(self):
		self.ChooseColor('cursor','color',"Select cursor color")
	def cursorlinestyleChanged(self,val):
		style = self.styles[self.cursorlinestyle.currentIndex()]
		Globals.PlotInfo['cursor']['linestyle'] = style
	def CursorPenWidthChanged(self,val):
		Globals.PlotInfo['cursor']['width'] = val
	def CursorTextColorPosClicked(self):
		self.ChooseColor('cursor','postextclr',"Select cursor text color for positive values")
	def CursorTextColorNegClicked(self):
		self.ChooseColor('cursor','negtextclr',"Select cursor text color for negative values")
	def ChooseColor(self,plotval,plotinfoval,text,showAlpha=True):
		if showAlpha:
			clr = QColorDialog.getColor(QColor(Globals.PlotInfo[plotval][plotinfoval]),
				self,text,QColorDialog.ShowAlphaChannel)
		else:
			clr = QColorDialog.getColor(QColor(Globals.PlotInfo[plotval][plotinfoval]),
				self,text)
		if clr.isValid():
			Globals.PlotInfo[plotval][plotinfoval] = clr.name(QColor.HexArgb)

# Handle General preferences
class PlotDisplayPage ( QWidget ):
	def __init__(self, parent, app):
		super().__init__()
		self.parent = parent
		self.app = app
		self.initUI()
	def initUI(self):
		pass
