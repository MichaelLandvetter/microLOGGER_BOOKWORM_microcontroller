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

Manual changes

123 #Increased the width to give more spave for the Libraries...
197 New line to get it to work in Bookworm
203 #New code 
225 #Changed to picamera2

'''
import	distro
from	distro				import linux_distribution as distroInfo
from	platform			import *
from	pkg_resources 		import require
import	numpy

from	PyQt5.QtCore		import *
from	PyQt5.QtGui			import *
from	PyQt5.QtWidgets		import *

from 	pyqtgraph import PlotWidget, plot, ViewBox
import	pyqtgraph.exporters
import 	pyqtgraph as pg

from	Globals		import *
from	Video		import *

'''
Code	: Model	: Revision	: RAM	: Manufacturer\n
'''
modelInfo = [
	{ '900021'	: ['A+',	1.1,			'512MB',	'Sony UK']},
	{ '900032'	: ['B+',		1.2,		'512MB',	'Sony UK']},
	{ '900092'	: ['Zero',	1.2,			'512MB',	'Sony UK']},
	{ '900093'	: ['Zero',	1.3,			'512MB',	'Sony UK']},
	{ '9000c1'	: ['Zero W',	1.1,		'512MB',	'Sony UK']},
	{ '9020e0'	: ['3A+	',	1.0,			'512MB',	'Sony UK']},
	{ '920092'	: ['Zero',	1.2,			'512MB',	'Embest']},
	{ '920093'	: ['Zero',	1.3,				'512MB',	'Embest' ]},
	{ '900061'	: ['CM',		1.1,			'512MB',	'Sony UK' ]},
	{ 'a01040'	: ['2B',		1.0,			'1GB',		'Sony UK' ]},
	{ 'a01041'	: ['2B',		1.1,			'1GB',	'Sony UK' ]},
	{ 'a02082'	: ['3B',		1.2,			'1GB',	'Sony UK' ]},
	{ 'a020a0'	: ['CM3',		1.0,			'1GB',	'Sony UK' ]},
	{ 'a020d3'	: ['3B+',		1.3,			'1GB',	'Sony UK' ]},
	{ 'a02042'	: ['2B (with BCM2837)',	1.2,'1GB',	'Sony UK' ]},
	{ 'a21041'	: ['2B',		1.1,			'1GB',	'Embest' ]},
	{ 'a22042'	: ['2B (with BCM2837)',	1.2,	'1GB',	'Embest' ]},
	{ 'a22082'	: ['3B',		1.2,			'1GB',	'Embest' ]},
	{ 'a220a0'	: ['CM3',		1.0,			'1GB',	'Embest' ]},
	{ 'a32082'	: ['3B',		1.2,			'1GB',	'Sony Japan' ]},
	{ 'a52082'	: ['3B',		1.2,			'1GB',	'Stadium' ]},
	{ 'a22083'	: ['3B',		1.3,			'1GB',	'Embest' ]},
	{ 'a02100'	: ['CM3+',		1.0,			'1GB',	'Sony UK' ]},
	{ 'a03111'	: ['4B',		1.1,			'1GB',	'Sony UK' ]},
	{ 'b03111'	: ['4B',		1.1,			'2GB',	'Sony UK' ]},
	{ 'b03112'	: ['4B',		1.2,			'2GB',	'Sony UK' ]},
	{ 'b03114'	: ['4B',		1.4,			'2GB',	'Sony UK' ]},
	{ 'c03111'	: ['4B',		1.1,			'4GB',	'Sony UK' ]},
	{ 'c03112'	: ['4B',		1.2,			'4GB',	'Sony UK' ]},
	{ 'c03114'	: ['4B',		1.4,			'4GB',	'Sony UK' ]},
	{ 'd03114'	: ['4B',		1.4,			'8GB',	'Sony UK' ]},
	{ 'c03130'	: ['Pi 400',	1.0,			'4GB',	'Sony UK' ]},
]

def GetRam(board):
	for info in modelInfo:
		try:	
			val = info[board]
			return info[board][2]
		except: pass
	return 'unknown'

def getrevision():
	# Extract board revision from cpuinfo file
	model = "unknown"
	revision = "unknown"
	try:
		f = open('/proc/cpuinfo','r')
		for line in f:
			try:
				s = line.split(':')
				key = s[0].strip()
				value = s[1].strip()
				if key == "Model":
					model = value
				if key == "Revision":
					revision = value
				#print(f"{key}--{value}")
			except: pass
		f.close()
	except:
		pass

	return model, revision

class AboutDialog ( QDialog ):
	'''
	Main Dialog Handler for the About Dialog
	'''
	def __init__(self, parent, title ):
		super().__init__()
		self.parent = parent
		self.title = title
		self.setWindowTitle(title)
		self.resize(550,600) #Increased the width to give more spave for the Libraries...

		maingrid = QGridLayout(self)
		TopGrid = QGridLayout()
		img = QLabel()
		img.setPixmap(QPixmap.fromImage(QImage("Assets/micro symbol.png")))
		TopGrid.addWidget(img,0,0)
		l4 = QLabel('microLogger')
		l4.setFont(QFont('Helvetica',30))
		l4.setStyleSheet("color: blue");
		l4.setAlignment(Qt.AlignLeft)
		TopGrid.addWidget(l4,0,1)
		TopGrid.addWidget(QWidget(),0,2)
		TopGrid.setColumnStretch(2,1000)
		TopGridWidget = QWidget()
		TopGridWidget.setLayout(TopGrid)
		maingrid.addWidget(TopGridWidget,0,0)
		
		self.NoteBook = QTabWidget()
		maingrid.addWidget(self.NoteBook,1,0)

		self.AboutTab = AboutPage(self.NoteBook)
		self.LicenseTab = LicensePage(self.NoteBook)
		self.CreditsTab = CreditsPage(self.NoteBook)
		self.NoteBook.addTab(self.AboutTab,"About")
		self.NoteBook.addTab(self.LicenseTab,"License")
		self.NoteBook.addTab(self.CreditsTab,"Credits")
		
		bbox = QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Help)
		AddHelpIcon(bbox)
		bbox.addButton("Copy",QDialogButtonBox.ActionRole)
		bbox.clicked.connect(self.Clicked)
		bbox.accepted.connect(self.accept)
		maingrid.addWidget(bbox,11,0)
	def Clicked(self,button):
		if button.text() == "Help":
			WebHelp('About.html')
		elif button.text() == 'Copy':
			self.AboutTab.CopyText()

class AboutPage ( QWidget ):
	'''
	About page
	'''
	def __init__(self, parent ):
		super().__init__()
		self.parent = parent
		maingrid = QFormLayout(self)
		
		self.PasteText = f'microLogger Application version {Globals.ReleaseVersion}'
		
		l = QLabel(self.PasteText)
		l.setFont(QFont('Helvetica',16))
		l.setStyleSheet("color: blue");
		l.setAlignment(Qt.AlignCenter)
		maingrid.addRow(l) 
		
		l = QLabel('Copyright (C) 2020')
		l.setFont(QFont('Helvetica',12))
		l.setAlignment(Qt.AlignCenter)
		maingrid.addRow(l) 
		
		l = QLabel('Bill Williams (<u>github.com/Billwilliams1952/</u>)')
		l.setFont(QFont('Helvetica',12))
		l.setAlignment(Qt.AlignCenter)
		maingrid.addRow(l)

		maingrid.addRow(HorzLine())

		w = QGroupBox("Hardware and OS...")
		layout = QFormLayout(w)
		model, rev = getrevision()
		f = QFont("Piboto Light",11)
		def AddLabel(txt):	
			self.PasteText = self.PasteText + "\n" + txt
			l = QLabel(txt)
			l.setFont(f)
			layout.addRow(l)
		AddLabel(f'{model}')
		AddLabel(f'    Board code: {rev} Ram: {GetRam(rev)}')
		#txt = distroInfo(full_distribution_name=True)
		txt = f"{distro.name(pretty=True)} {distro.version()}" #New code 
		if txt[0]:  os = f"{txt[0]} ({txt[2]}) version {txt[1]}"
		else:       os = 'Unknown Linux OS'
		AddLabel(os)
		AddLabel(f'Platform: {platform()}')
		s = f"PiCamera: {BaseCamera.PiCameraType} version: {BaseCamera.PiCameraVersion}"
		AddLabel(s)
		s = f"Webcam: {BaseCamera.WebcamType} {BaseCamera.WebcamInfo}"
		AddLabel(s)
		maingrid.addRow(w)

		#--- now library versions
		w = QGroupBox("Libraries...")
		grid = QGridLayout(w)	
		def AddGrid(txt,r,c):
			self.PasteText = self.PasteText + "\n" + txt
			l = QLabel(txt)
			l.setFont(f)
			grid.addWidget(l,r,c)
		AddGrid(f'Python ver: {python_version()}',0,0)			
		AddGrid(f'PyQt ver: {QT_VERSION_STR}',0,1)	
		AddGrid(f'pyqtgraph ver: {pg.__version__}',0,2)	
		# These next two may not be installed - so check first...
		if PiCameraLib:
			txt = f"picamera ver {require('picamera2')[0].version}" #Changed to picamera2
		else:
			txt = f"picamera not installed"
		AddGrid(txt,1,0)	
		if OpenCVLib:
			(major, minor, nxt) = cv2.__version__.split(".")		
			txt = f"OpenCV ver {major}.{minor}.{nxt}"
		else:
			txt = f"OpenCV not installed"
		AddGrid(txt,1,1)
		AddGrid(f'numpy ver: {numpy.version.version}',1,2)
		AddGrid(f"distro ver: {require('distro')[0].version}",3,0)
		# Exec call gpio -v and parse out version information?
		AddGrid("wiringPI ver: 2.5.2",3,1)
		maingrid.addRow(w)
	def CopyText(self):
		if CopyTextToClipboard(self.PasteText):
			QMessageBox.information(self,f"Clipboard","Hardware, OS, and library versions copied to clipboard")				
		
class HardwarePage ( QWidget ):
	'''
	Description of the hardware page
	'''
	def __init__(self, parent ):
		super().__init__()
		self.parent = parent
		MainGrid = QGridLayout()
		self.setLayout(MainGrid)

class LicensePage ( QWidget ):
	'''
	License page
	'''
	def __init__(self, parent ):
		super().__init__()
		self.parent = parent
		MainGrid = QGridLayout(self)
		MainGrid.setRowStretch(0,1000)
		gb = QGroupBox("GPL License")
		layout = QGridLayout(gb)
		layout.setRowStretch(1,1000)
		layout.addWidget(QLabel("Display in Webpage:"),0,0)
		layout.addWidget(SetupButton(name="GPL License",icon=None,callback=self.GPL,
				helptext="Display the GPL license in a web page"),0,1)
		#-----Add back in the GPL as a text file thingy
		Text = QTextEdit()
		Text.setAcceptRichText(True)
		Text.setReadOnly(True)
		layout.addWidget(Text,1,0,1,-1)
		s = 'Help/gpl-3.0.html'
		try:
			with open(s) as f: Text.setText(f.read())
		except IOError:
			Text.append(f"\n\n\n\t\tError reading file {s}")

		MainGrid.addWidget(gb,0,0,1,-1)
	def GPL(self,state):
		WebHelp('gpl-3.0.html')

class CreditsPage( QWidget ):
	'''
	Credits page
	'''
	def __init__(self, parent ):
		super().__init__()
		self.parent = parent
		maingrid = QGridLayout(self)
		gb = QGroupBox("Many Thanks to...")
		layout = QFormLayout(gb)
		s = "<p>Gordon Henderson for his excellent wiringPi library at "\
		"<span style='color: blue'>https://wiringpi.com/</span> used for controlling the RPI GPIO pins.</p>"\
		"<p><span style='color: blue'>https://picamera.readthedocs.io/en/release-1.13/api_camera.html</span>"\
		" for the H264 parameter descriptions.</p>"\
		"<p><span style='color: blue'>https://en.wikipedia.org/wiki/Advanced_Video_Coding</span> for the H264 Levels table.</p>"\
		"<p>Those sites that provide free icons for non-commercial use:</p>"\
		"<ul><li><span style='color: blue'>https://iconfinder.com/icons/</span></li>"\
		"<li><span style='color: blue'>https://icons8.com/icon/</span></li>"\
		"<li><span style='color: blue'>https://flaticon.com/</span></li></ul>" \
		""
		l = QLabel(s)
		l.setStyleSheet("border: 1px solid gray; border-radius: 4px; padding:10px;") #color: blue");
		l.setWordWrap(True)
		layout.addRow(l)
		maingrid.addWidget(gb,0,0,1,-1)
		maingrid.addWidget(QWidget(),15,0,1,-1)
		maingrid.setRowStretch(15,1000)
