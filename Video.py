#!/usr/bin/env python
# -*- coding: utf-8 -*-
'''
Video.py - Rewritten for Raspberry Pi OS Bookworm (picamera2 + libcamera)
Optimized for Data Acquisition: Manual Batch Conversion to protect CPU timing.
'''
import  os
from    os.path import isfile, join
import  datetime
import  time
import  ctypes
import  pathlib
import  multiprocessing
import  subprocess
import  shutil
import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)
from    ctypes import *
from    random import *

from    multiprocessing.sharedctypes import Value, Array

from    platform            import *
from    PyQt5.QtCore        import *
from    PyQt5.QtGui         import *
from    PyQt5.QtWidgets     import *

PiCameraLib = True
try:
    from picamera2 import Picamera2
    from picamera2.encoders import MJPEGEncoder
    from picamera2.outputs import FileOutput
except Exception:
    PiCameraLib = False

OpenCVLib = True
try:
    import cv2
except Exception:
    OpenCVLib = False

from    Globals         import *
from    Utils           import *

def GetImageSizeTuple(sizetext):
    try:
        s = sizetext.split('(')[1].split(')')[0]
        w, h = s.split('x')
        return (int(w), int(h))
    except Exception:
        return (640, 480)

class BaseCamera():
    PiCameraPresent = False
    WebCamPresent = False
    versions = {"ov5647": "V1", "imx219": "V2", "imx477": "HQ", "imx708": "V3"}
    PiCameraType = "Not present"
    PiCameraVersion = "unknown"
    WebcamType = "Not present"
    WebcamInfo = "Not available"

    @staticmethod
    def CheckForCameras():
        try:
            if not PiCameraLib: raise Exception
            cam_info = Picamera2.global_camera_info()
            if len(cam_info) > 0:
                BaseCamera.PiCameraPresent = True
                BaseCamera.PiCameraType = cam_info[0].get('Model', 'unknown')
                BaseCamera.PiCameraVersion = BaseCamera.versions.get(BaseCamera.PiCameraType.lower(), "unknown")
        except Exception:
            BaseCamera.PiCameraPresent = False
            BaseCamera.PiCameraVersion = "unknown"

    @staticmethod
    def AnyCamera():
        return BaseCamera.PiCameraPresent

    def __init__(self):
        self.camera = None
        self.cameraError = False
        self.timer = QTimer()

class PiCamera(BaseCamera):
    def __init__(self):
        super().__init__()
        self.type = 'picamera'
        self.recording = False
        self.encoder = None
        self.output = None
        self.preview_widget = None
        self.preview_image = None
        self.preview_opacity_effect = None
        self.VideoFilename = None
        self._ts_filename = None
        self._frame_timestamps = []
        # Compute the Unix epoch at which the system booted.  SensorTimestamp
        # values (nanoseconds since boot) are offset by this to produce wall-
        # clock times that can be correlated with the ADC data log.
        try:
            self._boot_epoch = time.time() - time.clock_gettime(time.CLOCK_BOOTTIME)
        except Exception:
            self._boot_epoch = None
        self.timer.timeout.connect(self.Update)
        self.Initialize()

    def Initialize(self):
        try:
            if self.camera:
                self.camera.stop()
                self.camera.close()
            
            self.camera = Picamera2()
            size = GetImageSizeTuple(Globals.VideoInfo['picamera']['size'])
            fps = Globals.VideoInfo['picamera']['fps']

            hflip = Globals.VideoInfo['picamera'].get('hflip', False)
            vflip = Globals.VideoInfo['picamera'].get('vflip', False)
            try:
                from libcamera import Transform
                transform = Transform(hflip=hflip, vflip=vflip)
                config = self.camera.create_video_configuration(
                    main={'size': size, 'format': 'RGB888'},
                    transform=transform,
                    controls={'FrameDurationLimits': (int(1000000 / fps), int(1000000 / fps))}
                )
            except Exception:
                config = self.camera.create_video_configuration(
                    main={'size': size, 'format': 'RGB888'},
                    controls={'FrameDurationLimits': (int(1000000 / fps), int(1000000 / fps))}
                )
            self.camera.configure(config)

            # Apply image adjustment controls
            brightness  = Globals.VideoInfo['picamera']['brightness']
            contrast    = Globals.VideoInfo['picamera']['contrast']
            saturation  = Globals.VideoInfo['picamera']['saturation']
            sharpness   = Globals.VideoInfo['picamera']['sharpness']
            controls = {
                'Brightness':  (brightness - 50) / 50.0,
                'Contrast':    max(0.0, 1.0 + contrast / 100.0),
                'Saturation':  max(0.0, 1.0 + saturation / 100.0),
                'Sharpness':   max(0.0, 1.0 + sharpness / 100.0),
            }
            try:
                self.camera.set_controls(controls)
            except Exception:
                pass

            self.camera.start()
            self.cameraError = False
            self.timer.start(33) 
        except Exception as e:
            print(f'Camera Init Error: {e}')
            self.cameraError = True

    def Update(self):
        if self.camera is None: return
        if self.preview_widget and self.preview_widget.isVisible():
            try:
                frame = self.camera.capture_array()
                if frame is not None:
                    if OpenCVLib:
                        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    else:
                        frame = frame[:, :, ::-1].copy()
                    self.preview_image.setImage(frame)
            except: pass

    def _timestamp_frame(self, request):
        """pre_callback: record the wall-clock time of each captured frame.

        SensorTimestamp is nanoseconds since system boot (CLOCK_BOOTTIME).
        It is converted to a Unix epoch value using the boot-epoch offset
        computed at initialisation so it can be correlated directly with the
        timestamps written by the ADC acquisition thread.
        """
        meta = request.get_metadata()
        sensor_ts = meta.get('SensorTimestamp')
        if sensor_ts is not None and self._boot_epoch is not None:
            wall = self._boot_epoch + sensor_ts / 1e9
        else:
            wall = time.time()
            sensor_ts = 0
        self._frame_timestamps.append((wall, sensor_ts or 0))

    def StartRecording(self, filename):
        if self.camera is None: return
        try:
            os.makedirs(os.path.dirname(filename), exist_ok=True)
            self.VideoFilename = filename
            self._ts_filename = os.path.splitext(filename)[0] + '_timestamps.csv'
            self._frame_timestamps = []
            self.encoder = MJPEGEncoder()
            self.output = FileOutput(filename)
            self.camera.pre_callback = self._timestamp_frame
            self.camera.start_encoder(self.encoder, self.output)
            self.recording = True
        except Exception as err:
            print(f"Start Error: {err}")
            self.cameraError = True

    def StopRecording(self):
        if self.recording and self.camera:
            try:
                self.camera.pre_callback = None
                self.camera.stop_encoder()
                time.sleep(0.3)
                print(f"Recorded raw MJPEG: {self.VideoFilename}")
                print("Use 'Batch Convert' to create MP4 files after logging.")
            except Exception:
                pass
            self._write_timestamps()
            self.recording = False

    def _write_timestamps(self):
        """Write the per-frame timestamp log collected during recording."""
        if not self._ts_filename or not self._frame_timestamps:
            return
        try:
            with open(self._ts_filename, 'w') as f:
                f.write('frame_index,unix_epoch,wall_datetime,sensor_timestamp_ns\n')
                for i, (wall, sensor_ns) in enumerate(self._frame_timestamps):
                    # Local time is used here to match the format written by the
                    # ADC acquisition thread (AcquireDataThread.py).  ISO 8601
                    # date format (YYYY-MM-DD) is used to avoid locale ambiguity.
                    dt_str = datetime.datetime.fromtimestamp(wall).strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
                    f.write(f'{i},{wall:.6f},{dt_str},{sensor_ns}\n')
            print(f"Saved frame timestamps: {self._ts_filename}")
        except Exception as e:
            print(f"Error saving frame timestamps: {e}")
        self._frame_timestamps = []

    def PreviewVisibility(self):
        if not self.camera: return
        visible = Globals.VideoInfo['picamera']['preview']['visible']
        if visible:
            if self.preview_widget is None:
                size = GetImageSizeTuple(Globals.VideoInfo['picamera']['size'])
                pw = Globals.VideoInfo['picamera']['preview']['maxwidth']
                ph = int(size[1] / size[0] * pw)
                self.preview_widget = QDialog(None, Qt.Window | Qt.WindowStaysOnTopHint)
                self.preview_widget.setWindowTitle('Camera Preview')
                self.preview_widget.resize(pw, ph)
                layout = QVBoxLayout(self.preview_widget)
                layout.setContentsMargins(0, 0, 0, 0)
                self.preview_image = OpenCVImageWidget(self.preview_widget)
                self.preview_opacity_effect = QGraphicsOpacityEffect()
                self.preview_image.setGraphicsEffect(self.preview_opacity_effect)
                layout.addWidget(self.preview_image)
            self.preview_widget.show()
            self.ApplyPreviewAlpha()
            self.ApplyPreviewPosition()
        else:
            if self.preview_widget: self.preview_widget.hide()

    def ApplyPreviewAlpha(self):
        if self.preview_widget is None: return
        alpha = Globals.VideoInfo['picamera']['preview']['alpha']
        self.preview_widget.setWindowOpacity(max(0.0, min(1.0, alpha / 100.0)))

    def ApplyPreviewSize(self):
        if self.preview_widget is None: return
        size = GetImageSizeTuple(Globals.VideoInfo['picamera']['size'])
        pw = Globals.VideoInfo['picamera']['preview']['maxwidth']
        ph = int(size[1] / size[0] * pw)
        self.preview_widget.resize(pw, ph)
        self.ApplyPreviewPosition()

    def ApplyPreviewPosition(self):
        if self.preview_widget is None: return
        screen = QApplication.primaryScreen().availableGeometry()
        pw = self.preview_widget.width()
        ph = self.preview_widget.height()
        location = Globals.VideoInfo['picamera']['preview']['location']
        parts = location.split()
        x, y = 0, 0
        if len(parts) == 2:
            vert, horiz = parts[0], parts[1]
            if vert == 'bottom':
                y = screen.height() - ph
            elif vert == 'middle':
                y = (screen.height() - ph) // 2
            if horiz == 'right':
                x = screen.width() - pw
            elif horiz == 'middle':
                x = (screen.width() - pw) // 2
        else:
            print(f'ApplyPreviewPosition: unexpected location format: {location!r}')
        self.preview_widget.move(x, y)

    def ApplyAdjustments(self):
        if self.camera is None: return
        brightness = Globals.VideoInfo['picamera']['brightness']
        contrast   = Globals.VideoInfo['picamera']['contrast']
        saturation = Globals.VideoInfo['picamera']['saturation']
        sharpness  = Globals.VideoInfo['picamera']['sharpness']
        controls = {
            'Brightness':  (brightness - 50) / 50.0,
            'Contrast':    max(0.0, 1.0 + contrast / 100.0),
            'Saturation':  max(0.0, 1.0 + saturation / 100.0),
            'Sharpness':   max(0.0, 1.0 + sharpness / 100.0),
        }
        try:
            self.camera.set_controls(controls)
        except Exception:
            pass

    def ApplyFlips(self):
        """Apply hardware flip transforms by reconfiguring the camera."""
        if self.camera is None: return
        try:
            from libcamera import Transform
            hflip = Globals.VideoInfo['picamera']['hflip']
            vflip = Globals.VideoInfo['picamera']['vflip']
            size = GetImageSizeTuple(Globals.VideoInfo['picamera']['size'])
            fps = Globals.VideoInfo['picamera']['fps']
            transform = Transform(hflip=hflip, vflip=vflip)
            config = self.camera.create_video_configuration(
                main={'size': size, 'format': 'RGB888'},
                transform=transform,
                controls={'FrameDurationLimits': (int(1000000 / fps), int(1000000 / fps))}
            )
            self.camera.stop()
            self.camera.configure(config)
            self.camera.start()
            self.ApplyAdjustments()
            print(f"Flips applied: H={hflip}, V={vflip}")
        except Exception as e:
            print(f"Failed to apply camera flip transforms: {e}")

    def SetPreview(self): self.PreviewVisibility()
    def CameraOptions(self): PiCameraPrefsDialog(self).exec()
    def PreviewPrefs(self): PiCameraPreviewPrefsDialog(self).exec_()
    def TakePicture(self, path): 
        if self.camera: self.camera.capture_file(path)
    def Shutdown(self):
        if self.camera:
            self.timer.stop()
            if self.recording: self.StopRecording()
            self.camera.stop()
            self.camera.close()
            self.camera = None

class OpenCVImageWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.image = QImage()
    def setImage(self, image):
        if image is None: return
        try:
            h, w, c = image.shape
            self.image = QImage(image.data, w, h, c*w, QImage.Format_RGB888).copy()
            self.update()
        except: pass
    def paintEvent(self, event):
        painter = QPainter(self)
        if not self.image.isNull():
            painter.drawImage(self.rect(), self.image)

def _read_companion_epoch(ts_path):
    """Return the Unix epoch of the first frame from a companion timestamps CSV.

    The CSV is created by PiCamera._write_timestamps() and has the header:
        frame_index,unix_epoch,wall_datetime,sensor_timestamp_ns
    Returns None if the file is absent or cannot be parsed.
    """
    try:
        with open(ts_path) as f:
            next(f)  # skip header
            first_line = next(f)
        epoch = float(first_line.strip().split(',')[1])
        print(f"Wall-clock timestamps read from: {ts_path} (base epoch: {epoch:.3f})")
        return epoch
    except FileNotFoundError:
        print(f"Wall-clock timestamps file not found: {ts_path}")
        return None
    except Exception as e:
        print(f"Error reading wall-clock timestamps from {ts_path}: {e}")
        return None

class VideoConvertor(QDialog):
    '''Enhanced MJPEG Batch Convertor for Bookworm - with directory browser and Help button'''
    def __init__(self, Directory):
        QDialog.__init__(self, flags=Qt.Dialog)

        self.Directory = Directory
        self.Cancelled = False
        self.setWindowTitle("MJPEG to MP4 batch conversion")
        self.resize(560, 460)

        # Ensure ConvertedFiles subfolder exists
        self.ConvertedFilesDir = os.path.join(self.Directory, "ConvertedFiles")
        try:
            os.makedirs(self.ConvertedFilesDir, exist_ok=True)
        except Exception as e:
            print(f"Warning: Could not create ConvertedFiles folder: {e}")

        layout = QVBoxLayout(self)

        # --- Directory group ---
        dirGroup = QGroupBox("MJPEG video files to convert:")
        dirLayout = QVBoxLayout(dirGroup)

        dirRow = QHBoxLayout()
        self.DirectoryLabel = QLabel(self.Directory)
        self.DirectoryLabel.setWordWrap(True)
        dirRow.addWidget(self.DirectoryLabel, 1)
        self.ChangeDirButton = QPushButton("Change video directory")
        self.ChangeDirButton.clicked.connect(self.ChangeDirectory)
        dirRow.addWidget(self.ChangeDirButton)
        dirLayout.addLayout(dirRow)

        self.FileList = QListWidget()
        dirLayout.addWidget(self.FileList)
        layout.addWidget(dirGroup)

        # --- Button row ---
        btnRow = QHBoxLayout()
        self.ConvertButton = QPushButton("Convert MJPEG files to MP4 files")
        self.ConvertButton.clicked.connect(self.ConvertVideoFiles)
        btnRow.addWidget(self.ConvertButton)

        self.CancelButton = QPushButton("Cancel")
        self.CancelButton.setEnabled(False)
        self.CancelButton.clicked.connect(self.CancelConversion)
        btnRow.addWidget(self.CancelButton)

        self.HelpButton = QPushButton("Help")
        self.HelpButton.clicked.connect(self.ShowHelp)
        btnRow.addWidget(self.HelpButton)

        self.CloseButton = QPushButton("Close")
        self.CloseButton.clicked.connect(self.accept)
        btnRow.addWidget(self.CloseButton)

        layout.addLayout(btnRow)

        self.UpdateFiles()

    def ChangeDirectory(self):
        newDir = QFileDialog.getExistingDirectory(self, "Select video directory", self.Directory)
        if newDir:
            self.Directory = newDir
            self.DirectoryLabel.setText(self.Directory)
            self.ConvertedFilesDir = os.path.join(self.Directory, "ConvertedFiles")
            try:
                os.makedirs(self.ConvertedFilesDir, exist_ok=True)
            except Exception as e:
                print(f"Warning: Could not create ConvertedFiles folder: {e}")
            self.UpdateFiles()

    def UpdateFiles(self):
        self.FileList.clear()
        self.ListOfFiles = [f for f in os.listdir(self.Directory)
            if isfile(join(self.Directory, f))
            and f.lower().endswith('.mjpeg')
            and not f.lower().endswith('-converted.mjpeg')]
        mp4_files = sorted([f for f in os.listdir(self.Directory)
            if isfile(join(self.Directory, f))
            and f.lower().endswith('.mp4')])
        self.FileList.addItems(self.ListOfFiles + mp4_files)
        self.ConvertButton.setEnabled(len(self.ListOfFiles) > 0)

    def ConvertVideoFiles(self):
        self.Cancelled = False
        self.ConvertButton.setEnabled(False)
        self.ChangeDirButton.setEnabled(False)
        self.CloseButton.setEnabled(False)
        self.CancelButton.setEnabled(True)
        self.CurrentIndex = 0
        self.NextConversion()

    def CancelConversion(self):
        self.Cancelled = True

    def NextConversion(self):
        if self.Cancelled or self.CurrentIndex >= len(self.ListOfFiles):
            if self.Cancelled:
                print("Batch conversion cancelled.")
            else:
                print("Batch conversion complete.")
            self.UpdateFiles()
            self.ChangeDirButton.setEnabled(True)
            self.CloseButton.setEnabled(True)
            self.CancelButton.setEnabled(False)
            return

        filename = self.ListOfFiles[self.CurrentIndex]
        item = self.FileList.item(self.CurrentIndex)

        input_p = os.path.join(self.Directory, filename)
        output_p = os.path.join(self.Directory, os.path.splitext(filename)[0] + ".mp4")

        cmd = self._build_ffmpeg_cmd(input_p, output_p)
        print(f"Converting: {filename}")
        print(f"FFmpeg cmd: {' '.join(cmd)}")
        result = subprocess.run(cmd)
        if result.returncode == 0:
            item.setText(filename + " -> Converted")

            # Rename the .mjpeg file to mark it as converted
            base_name = os.path.splitext(filename)[0]
            try:
                converted_mjpeg_name = base_name + "-converted.mjpeg"
                dest_mjpeg = os.path.join(self.ConvertedFilesDir, converted_mjpeg_name)
                shutil.move(input_p, dest_mjpeg)
                print(f"Moved: {filename} -> ConvertedFiles/{converted_mjpeg_name}")
            except Exception as e:
                print(f"Error moving MJPEG file: {e}")
                item.setText(filename + " -> Converted (move failed)")

            # Move timestamp file to ConvertedFiles subfolder
            timestamp_file = os.path.join(self.Directory, base_name + "_timestamps.csv")
            if os.path.exists(timestamp_file):
                try:
                    dest_timestamp = os.path.join(self.ConvertedFilesDir, base_name + "_timestamps.csv")
                    shutil.move(timestamp_file, dest_timestamp)
                    print(f"Moved timestamp: {base_name}_timestamps.csv -> ConvertedFiles/")
                except Exception as e:
                    print(f"Error moving timestamp file: {e}")
        else:
            item.setText(filename + " -> FAILED")

        self.CurrentIndex += 1
        # Use singleShot to keep the GUI responsive during the loop
        QTimer.singleShot(50, self.NextConversion)

    def _build_ffmpeg_cmd(self, input_p, output_p):
        ann = Globals.VideoInfo['annotation']
        if not ann.get('visible', False):
            return ['ffmpeg', '-y', '-i', input_p, '-c', 'copy', output_p]

        def _esc(text):
            # Escape characters that are special in the FFmpeg drawtext filter.
            # Order matters: backslash first, then the others.
            text = text.replace('\\', '\\\\')
            text = text.replace("'",  "\\'")
            text = text.replace(':',  '\\:')
            text = text.replace('%',  '%%')
            text = text.replace('\n', ' ')
            return text

        filters = []
        y_pos = 10
        gray = ann.get('textcolor', 255)
        hex_color = f'0x{gray:02X}{gray:02X}{gray:02X}'
        fontsize = ann.get('textsize', 30)

        raw_bg = ann.get('textbackground', None)
        # Only allow pre-defined safe background colour values
        _safe_backgrounds = {'black@0.5', 'black', 'white', 'gray', None}
        bg = raw_bg if raw_bg in _safe_backgrounds else None
        box_str = f':box=1:boxcolor={bg}:boxborderw=4' if bg else ''

        def dt(text_expr, y):
            return (f"drawtext=text='{text_expr}':fontcolor={hex_color}"
                    f":fontsize={fontsize}:x=10:y={y}{box_str}")

        if ann.get('timer', False):
            filters.append(dt(r'%{pts\:hms}', y_pos))
            y_pos += fontsize + 4
        if ann.get('framenumbers', False):
            filters.append(dt(r'Frame %{n}', y_pos))
            y_pos += fontsize + 4
        if ann.get('experimentname', False) and Globals.ExperimentName:
            filters.append(dt(_esc(Globals.ExperimentName), y_pos))
            y_pos += fontsize + 4
        if ann.get('filename', False):
            filters.append(dt(_esc(os.path.splitext(os.path.basename(input_p))[0]), y_pos))
            y_pos += fontsize + 4
        if ann.get('wallclock', False):
            ts_path = os.path.splitext(input_p)[0] + '_timestamps.csv'
            base_epoch = _read_companion_epoch(ts_path)
            if base_epoch is not None:
                # pts:localtime:EPOCH:FORMAT overlays the wall-clock time in the
                # local timezone by adding the video's presentation timestamp
                # (seconds) to the recording-start epoch.  Colons inside the
                # %{...} token must be escaped as \: for the drawtext token
                # parser.  The format uses %T (= %H:%M:%S) rather than spelling
                # out %H\:%M\:%S so that no colon characters appear inside the
                # format argument; that prevents the token parser from
                # mis-splitting the format into extra components.
                wc_expr = (
                    f'%{{pts\\:localtime\\:{round(base_epoch)}'
                    f'\\:%Y-%m-%d %T}}'
                )
                filters.append(dt(wc_expr, y_pos))
                y_pos += fontsize + 4
                print(f"Wall-clock overlay added: epoch={round(base_epoch)}, expr={wc_expr}")
            else:
                print(f"Wall-clock overlay skipped: no timestamps CSV found for {os.path.basename(input_p)}")
        custom = ann.get('text', '').strip()
        if custom:
            filters.append(dt(_esc(custom), y_pos))

        if not filters:
            return ['ffmpeg', '-y', '-i', input_p, '-c', 'copy', output_p]

        vf = ','.join(filters)
        return ['ffmpeg', '-y', '-i', input_p, '-vf', vf, '-c:v', 'libx264', '-preset', 'fast', output_p]

    def ShowHelp(self):
        WebHelp('microLogger Help new.html')

class PiCameraPreviewPrefsDialog(QDialog):
    def __init__(self, thread=None):
        QDialog.__init__(self)
        self.thread = thread
        self.setWindowTitle("Video Preview Options")
        mainLayout = QVBoxLayout(self)

        # Visibility group
        visGroup = QGroupBox("Preview Visibility")
        visLayout = QVBoxLayout(visGroup)
        self.cb = QCheckBox("Show Preview")
        self.cb.setChecked(Globals.VideoInfo['picamera']['preview']['visible'])
        self.cb.stateChanged.connect(self.VisibilityChanged)
        visLayout.addWidget(self.cb)
        mainLayout.addWidget(visGroup)

        # Location and size group
        locGroup = QGroupBox("Preview Location and Size")
        locGrid = QGridLayout(locGroup)

        locGrid.addWidget(QLabel("Preview location:"), 0, 0)
        self.locationCombo = QComboBox()
        locations = ['top left', 'top middle', 'top right',
                     'middle left', 'middle middle', 'middle right',
                     'bottom left', 'bottom middle', 'bottom right']
        self.locationCombo.addItems(locations)
        self.locationCombo.setCurrentText(Globals.VideoInfo['picamera']['preview']['location'])
        self.locationCombo.currentTextChanged.connect(self.LocationChanged)
        locGrid.addWidget(self.locationCombo, 0, 1)

        locGrid.addWidget(QLabel("Preview width (pixels):"), 1, 0)
        widthRow = QHBoxLayout()
        self.widthSlider = QSlider(Qt.Horizontal)
        self.widthSlider.setMinimum(100)
        self.widthSlider.setMaximum(600)
        self.widthSlider.setValue(Globals.VideoInfo['picamera']['preview']['maxwidth'])
        self.widthSlider.setTickPosition(QSlider.TicksBelow)
        self.widthSlider.setTickInterval(50)
        self.widthLabel = QLabel(str(Globals.VideoInfo['picamera']['preview']['maxwidth']))
        self.widthLabel.setMinimumWidth(40)
        self.widthSlider.valueChanged.connect(self.WidthChanged)
        widthRow.addWidget(self.widthSlider)
        widthRow.addWidget(self.widthLabel)
        locGrid.addLayout(widthRow, 1, 1)
        mainLayout.addWidget(locGroup)

        # Transparency group
        alphaGroup = QGroupBox("Transparency")
        alphaLayout = QHBoxLayout(alphaGroup)
        alphaLayout.addWidget(QLabel("Transparency (0=invisible, 255=opaque):"))
        self.alphaSlider = QSlider(Qt.Horizontal)
        self.alphaSlider.setMinimum(0)
        self.alphaSlider.setMaximum(255)
        self.alphaSlider.setValue(Globals.VideoInfo['picamera']['preview']['alpha'])
        self.alphaSlider.setTickPosition(QSlider.TicksBelow)
        self.alphaSlider.setTickInterval(25)
        self.alphaLabel = QLabel(str(Globals.VideoInfo['picamera']['preview']['alpha']))
        self.alphaLabel.setMinimumWidth(40)
        self.alphaSlider.valueChanged.connect(self.AlphaChanged)
        alphaLayout.addWidget(self.alphaSlider)
        alphaLayout.addWidget(self.alphaLabel)
        mainLayout.addWidget(alphaGroup)

        # Button row
        btnRow = QHBoxLayout()
        helpBtn = QPushButton("Help")
        helpBtn.clicked.connect(self.ShowHelp)
        btnRow.addWidget(helpBtn)
        btnRow.addStretch()
        okBtn = QPushButton("OK")
        okBtn.clicked.connect(self.accept)
        btnRow.addWidget(okBtn)
        mainLayout.addLayout(btnRow)

    def VisibilityChanged(self, state):
        Globals.VideoInfo['picamera']['preview']['visible'] = (state == Qt.Checked)
        if self.thread: self.thread.PreviewVisibility()

    def LocationChanged(self, val):
        Globals.VideoInfo['picamera']['preview']['location'] = val
        if self.thread: self.thread.ApplyPreviewPosition()

    def WidthChanged(self, val):
        self.widthLabel.setText(str(val))
        Globals.VideoInfo['picamera']['preview']['maxwidth'] = val
        if self.thread: self.thread.ApplyPreviewSize()

    def AlphaChanged(self, val):
        self.alphaLabel.setText(str(val))
        Globals.VideoInfo['picamera']['preview']['alpha'] = val
        if self.thread: self.thread.ApplyPreviewAlpha()

    def ShowHelp(self):
        WebHelp('Video Preview.html')

class PiCameraPrefsDialog(QDialog):
    RESOLUTIONS = ['VGA: (640x480)', 'QVGA: (320x240)', 'HD 720: (1280x720)',
                   'HD 1080: (1920x1080)', 'SVGA: (800x600)']
    FPS_VALUES  = ['1', '5', '10', '15', '20', '25', '30', '40', '50', '60']

    def __init__(self, thread=None):
        QDialog.__init__(self)
        self.thread = thread
        self.setWindowTitle("Camera/Video Options")
        self.resize(550, 500)
        mainLayout = QVBoxLayout(self)

        tabs = QTabWidget()
        mainLayout.addWidget(tabs)

        # ── Camera tab ─────────────────────────────────────────────────────
        cameraTab = QWidget()
        cameraOuter = QVBoxLayout(cameraTab)
        camGroup = QGroupBox("Camera Settings")
        camGrid = QGridLayout(camGroup)

        camGrid.addWidget(QLabel("Resolution:"), 0, 0)
        self.resCombo = QComboBox()
        self.resCombo.addItems(self.RESOLUTIONS)
        self.resCombo.setCurrentText(Globals.VideoInfo['picamera']['size'])
        self.resCombo.currentTextChanged.connect(self.ResolutionChanged)
        camGrid.addWidget(self.resCombo, 0, 1)

        camGrid.addWidget(QLabel("Framerate (fps):"), 1, 0)
        self.fpsCombo = QComboBox()
        self.fpsCombo.addItems(self.FPS_VALUES)
        self.fpsCombo.setCurrentText(str(Globals.VideoInfo['picamera']['fps']))
        self.fpsCombo.currentTextChanged.connect(self.FpsChanged)
        camGrid.addWidget(self.fpsCombo, 1, 1)

        cameraOuter.addWidget(camGroup)
        cameraOuter.addStretch()
        tabs.addTab(cameraTab, "Camera")

        # ── Video Settings tab ─────────────────────────────────────────────
        videoTab = QWidget()
        videoOuter = QVBoxLayout(videoTab)
        vidGroup = QGroupBox("MJPEG Video Settings")
        vidGrid = QGridLayout(vidGroup)

        vidGrid.addWidget(QLabel("MJPEG Quality (0-100):"), 0, 0)
        qualRow = QHBoxLayout()
        self.qualSlider = QSlider(Qt.Horizontal)
        self.qualSlider.setMinimum(0)
        self.qualSlider.setMaximum(100)
        self.qualSlider.setValue(Globals.VideoInfo['picamera']['mjpeg']['quality'])
        self.qualSlider.setTickPosition(QSlider.TicksBelow)
        self.qualSlider.setTickInterval(10)
        self.qualLabel = QLabel(str(Globals.VideoInfo['picamera']['mjpeg']['quality']))
        self.qualLabel.setMinimumWidth(35)
        self.qualSlider.valueChanged.connect(self.QualityChanged)
        qualRow.addWidget(self.qualSlider)
        qualRow.addWidget(self.qualLabel)
        vidGrid.addLayout(qualRow, 0, 1)

        vidGrid.addWidget(QLabel("Bitrate (bps):"), 1, 0)
        self.bitrateSpinBox = QSpinBox()
        self.bitrateSpinBox.setMinimum(100000)
        self.bitrateSpinBox.setMaximum(50000000)
        self.bitrateSpinBox.setSingleStep(100000)
        self.bitrateSpinBox.setValue(Globals.VideoInfo['picamera']['mjpeg']['bitrate'])
        self.bitrateSpinBox.valueChanged.connect(self.BitrateChanged)
        vidGrid.addWidget(self.bitrateSpinBox, 1, 1)

        videoOuter.addWidget(vidGroup)
        videoOuter.addStretch()
        tabs.addTab(videoTab, "Video Settings")

        # ── Quick Adjustments tab ──────────────────────────────────────────
        adjTab = QWidget()
        adjOuter = QVBoxLayout(adjTab)
        adjGroup = QGroupBox("Quick Adjustments")
        adjGrid = QGridLayout(adjGroup)

        self._adjSliders = {}
        adj_defs = [
            ("Brightness (0 to 100)",     'brightness',  0,    100, 10),
            ("Contrast (-100 to 100)",    'contrast',   -100,  100, 20),
            ("Saturation (-100 to 100)",  'saturation', -100,  100, 20),
            ("Sharpness (-100 to 100)",   'sharpness',  -100,  100, 20),
        ]
        for row, (label, key, minv, maxv, tick) in enumerate(adj_defs):
            adjGrid.addWidget(QLabel(label + ":"), row, 0)
            slRow = QHBoxLayout()
            sl = QSlider(Qt.Horizontal)
            sl.setMinimum(minv)
            sl.setMaximum(maxv)
            sl.setValue(Globals.VideoInfo['picamera'][key])
            sl.setTickPosition(QSlider.TicksBelow)
            sl.setTickInterval(tick)
            lbl = QLabel(str(Globals.VideoInfo['picamera'][key]))
            lbl.setMinimumWidth(45)
            sl.valueChanged.connect(lambda v, k=key, lb=lbl: self.AdjChanged(v, k, lb))
            slRow.addWidget(sl)
            slRow.addWidget(lbl)
            adjGrid.addLayout(slRow, row, 1)
            self._adjSliders[key] = (sl, lbl)

        # --- Row: Window Transparency ---
        adjGrid.addWidget(QLabel("Window Transparency:"), 4, 0)
        alphaSlRow = QHBoxLayout()
        self.alphaSlider = QSlider(Qt.Horizontal)
        self.alphaSlider.setRange(10, 100)
        currentAlpha = Globals.VideoInfo['picamera']['preview'].get('alpha', 100)
        self.alphaSlider.setValue(currentAlpha)
        self.alphaSlider.setTickPosition(QSlider.TicksBelow)
        self.alphaSlider.setTickInterval(10)
        self.alphaLabel = QLabel(str(currentAlpha))
        self.alphaLabel.setMinimumWidth(45)
        self.alphaSlider.valueChanged.connect(self.AlphaChanged)
        alphaSlRow.addWidget(self.alphaSlider)
        alphaSlRow.addWidget(self.alphaLabel)
        adjGrid.addLayout(alphaSlRow, 4, 1)

        # --- Row: Hardware Flips ---
        flipRow = QHBoxLayout()
        self.hflipCheckbox = QCheckBox("Horizontal Flip")
        self.hflipCheckbox.setChecked(Globals.VideoInfo['picamera']['hflip'])
        self.hflipCheckbox.stateChanged.connect(self.HFlipChanged)
        flipRow.addWidget(self.hflipCheckbox)

        self.vflipCheckbox = QCheckBox("Vertical Flip")
        self.vflipCheckbox.setChecked(Globals.VideoInfo['picamera']['vflip'])
        self.vflipCheckbox.stateChanged.connect(self.VFlipChanged)
        flipRow.addWidget(self.vflipCheckbox)

        adjGrid.addLayout(flipRow, 5, 0, 1, 2)

        adjOuter.addWidget(adjGroup)
        adjOuter.addStretch()
        tabs.addTab(adjTab, "Quick Adjustments")

        # ── Annotations tab ────────────────────────────────────────────────
        annTab = QWidget()
        annOuter = QVBoxLayout(annTab)

        ann = Globals.VideoInfo['annotation']

        # Enable / disable the whole feature
        self.annotVisibleCb = QCheckBox("Enable text overlay in converted MP4 files")
        self.annotVisibleCb.setChecked(ann.get('visible', False))
        self.annotVisibleCb.stateChanged.connect(self.AnnotVisibleChanged)
        annOuter.addWidget(self.annotVisibleCb)

        # Items group
        itemsGroup = QGroupBox("Overlay items")
        itemsGrid = QGridLayout(itemsGroup)

        self.annotTimerCb = QCheckBox("Elapsed timer")
        self.annotTimerCb.setChecked(ann.get('timer', False))
        self.annotTimerCb.stateChanged.connect(self.AnnotTimerChanged)
        itemsGrid.addWidget(self.annotTimerCb, 0, 0)

        self.annotFrameNumCb = QCheckBox("Frame number")
        self.annotFrameNumCb.setChecked(ann.get('framenumbers', False))
        self.annotFrameNumCb.stateChanged.connect(self.AnnotFrameNumChanged)
        itemsGrid.addWidget(self.annotFrameNumCb, 0, 1)

        self.annotExpNameCb = QCheckBox("Experiment name")
        self.annotExpNameCb.setChecked(ann.get('experimentname', False))
        self.annotExpNameCb.stateChanged.connect(self.AnnotExpNameChanged)
        itemsGrid.addWidget(self.annotExpNameCb, 1, 0)

        self.annotFilenameCb = QCheckBox("Source filename")
        self.annotFilenameCb.setChecked(ann.get('filename', False))
        self.annotFilenameCb.stateChanged.connect(self.AnnotFilenameChanged)
        itemsGrid.addWidget(self.annotFilenameCb, 1, 1)

        self.annotWallClockCb = QCheckBox("Wall clock timestamp")
        self.annotWallClockCb.setChecked(ann.get('wallclock', False))
        self.annotWallClockCb.setToolTip(
            "Overlay the real-world date/time on each frame during MP4 conversion.\n"
            "Requires a companion _timestamps.csv file recorded alongside the MJPEG."
        )
        self.annotWallClockCb.stateChanged.connect(self.AnnotWallClockChanged)
        itemsGrid.addWidget(self.annotWallClockCb, 2, 0)

        itemsGrid.addWidget(QLabel("Custom text:"), 3, 0)
        self.annotTextEdit = QLineEdit(ann.get('text', ''))
        self.annotTextEdit.setPlaceholderText("Optional static text line")
        self.annotTextEdit.textChanged.connect(self.AnnotTextChanged)
        itemsGrid.addWidget(self.annotTextEdit, 3, 1)

        annOuter.addWidget(itemsGroup)

        # Appearance group
        appearGroup = QGroupBox("Appearance")
        appearGrid = QGridLayout(appearGroup)

        appearGrid.addWidget(QLabel("Font size (px):"), 0, 0)
        self.annotSizeSpin = QSpinBox()
        self.annotSizeSpin.setRange(8, 80)
        self.annotSizeSpin.setValue(ann.get('textsize', 30))
        self.annotSizeSpin.valueChanged.connect(self.AnnotSizeChanged)
        appearGrid.addWidget(self.annotSizeSpin, 0, 1)

        appearGrid.addWidget(QLabel("Text color (0=black, 255=white):"), 1, 0)
        colorRow = QHBoxLayout()
        self.annotColorSlider = QSlider(Qt.Horizontal)
        self.annotColorSlider.setRange(0, 255)
        self.annotColorSlider.setTickPosition(QSlider.TicksBelow)
        self.annotColorSlider.setTickInterval(32)
        self.annotColorSlider.setValue(ann.get('textcolor', 255))
        self.annotColorLabel = QLabel(str(ann.get('textcolor', 255)))
        self.annotColorLabel.setMinimumWidth(35)
        self.annotColorSlider.valueChanged.connect(self.AnnotColorChanged)
        colorRow.addWidget(self.annotColorSlider)
        colorRow.addWidget(self.annotColorLabel)
        appearGrid.addLayout(colorRow, 1, 1)

        self.annotBgCb = QCheckBox("Background box behind text")
        self.annotBgCb.setChecked(ann.get('textbackground') is not None)
        self.annotBgCb.stateChanged.connect(self.AnnotBgChanged)
        appearGrid.addWidget(self.annotBgCb, 2, 0, 1, 2)

        annOuter.addWidget(appearGroup)
        annOuter.addStretch()
        tabs.addTab(annTab, "Annotations")

        # ── Button row ─────────────────────────────────────────────────────
        btnRow = QHBoxLayout()
        helpBtn = QPushButton("Help")
        helpBtn.clicked.connect(self.ShowHelp)
        btnRow.addWidget(helpBtn)
        resetBtn = QPushButton("Reset")
        resetBtn.clicked.connect(self.Reset)
        btnRow.addWidget(resetBtn)
        btnRow.addStretch()
        okBtn = QPushButton("OK")
        okBtn.clicked.connect(self.accept)
        btnRow.addWidget(okBtn)
        mainLayout.addLayout(btnRow)

    def ResolutionChanged(self, val):
        Globals.VideoInfo['picamera']['size'] = val

    def FpsChanged(self, val):
        try:
            Globals.VideoInfo['picamera']['fps'] = int(val)
        except ValueError:
            pass

    def QualityChanged(self, val):
        self.qualLabel.setText(str(val))
        Globals.VideoInfo['picamera']['mjpeg']['quality'] = val

    def BitrateChanged(self, val):
        Globals.VideoInfo['picamera']['mjpeg']['bitrate'] = val

    def AdjChanged(self, val, key, label):
        label.setText(str(val))
        Globals.VideoInfo['picamera'][key] = val
        if self.thread: self.thread.ApplyAdjustments()

    def HFlipChanged(self, state):
        Globals.VideoInfo['picamera']['hflip'] = (state == Qt.Checked)
        if self.thread: self.thread.ApplyFlips()

    def VFlipChanged(self, state):
        Globals.VideoInfo['picamera']['vflip'] = (state == Qt.Checked)
        if self.thread: self.thread.ApplyFlips()

    def AnnotVisibleChanged(self, state):
        Globals.VideoInfo['annotation']['visible'] = (state == Qt.Checked)

    def AnnotTimerChanged(self, state):
        Globals.VideoInfo['annotation']['timer'] = (state == Qt.Checked)

    def AnnotFrameNumChanged(self, state):
        Globals.VideoInfo['annotation']['framenumbers'] = (state == Qt.Checked)

    def AnnotExpNameChanged(self, state):
        Globals.VideoInfo['annotation']['experimentname'] = (state == Qt.Checked)

    def AnnotFilenameChanged(self, state):
        Globals.VideoInfo['annotation']['filename'] = (state == Qt.Checked)

    def AnnotWallClockChanged(self, state):
        Globals.VideoInfo['annotation']['wallclock'] = (state == Qt.Checked)

    def AnnotTextChanged(self, val):
        Globals.VideoInfo['annotation']['text'] = val

    def AnnotSizeChanged(self, val):
        Globals.VideoInfo['annotation']['textsize'] = val

    def AnnotColorChanged(self, val):
        self.annotColorLabel.setText(str(val))
        Globals.VideoInfo['annotation']['textcolor'] = val

    def AnnotBgChanged(self, state):
        Globals.VideoInfo['annotation']['textbackground'] = 'black@0.5' if state == Qt.Checked else None

    def Reset(self):
        Globals.VideoInfo['picamera']['size']                   = 'VGA: (640x480)'
        Globals.VideoInfo['picamera']['fps']                    = 30
        Globals.VideoInfo['picamera']['mjpeg']['quality']       = 60
        Globals.VideoInfo['picamera']['mjpeg']['bitrate']       = 10000000
        Globals.VideoInfo['picamera']['brightness']             = 50
        Globals.VideoInfo['picamera']['contrast']               = 0
        Globals.VideoInfo['picamera']['saturation']             = 0
        Globals.VideoInfo['picamera']['sharpness']              = 0
        self.resCombo.setCurrentText(Globals.VideoInfo['picamera']['size'])
        self.fpsCombo.setCurrentText(str(Globals.VideoInfo['picamera']['fps']))
        self.qualSlider.setValue(Globals.VideoInfo['picamera']['mjpeg']['quality'])
        self.bitrateSpinBox.setValue(Globals.VideoInfo['picamera']['mjpeg']['bitrate'])
        for key, (sl, lbl) in self._adjSliders.items():
            sl.setValue(Globals.VideoInfo['picamera'][key])
        Globals.VideoInfo['picamera']['hflip'] = False
        Globals.VideoInfo['picamera']['vflip'] = False
        self.hflipCheckbox.setChecked(False)
        self.vflipCheckbox.setChecked(False)
        Globals.VideoInfo['picamera']['preview']['alpha'] = 100
        self.alphaSlider.setValue(100)
        Globals.VideoInfo['annotation']['visible']      = False
        Globals.VideoInfo['annotation']['timer']        = False
        Globals.VideoInfo['annotation']['framenumbers'] = False
        Globals.VideoInfo['annotation']['experimentname'] = False
        Globals.VideoInfo['annotation']['filename']     = False
        Globals.VideoInfo['annotation']['wallclock']    = False
        Globals.VideoInfo['annotation']['text']         = ''
        Globals.VideoInfo['annotation']['textsize']     = 30
        Globals.VideoInfo['annotation']['textcolor']    = 255
        Globals.VideoInfo['annotation']['textbackground'] = None
        self.annotVisibleCb.setChecked(False)
        self.annotTimerCb.setChecked(False)
        self.annotFrameNumCb.setChecked(False)
        self.annotExpNameCb.setChecked(False)
        self.annotFilenameCb.setChecked(False)
        self.annotWallClockCb.setChecked(False)
        self.annotTextEdit.setText('')
        self.annotSizeSpin.setValue(30)
        self.annotColorSlider.setValue(255)
        self.annotBgCb.setChecked(False)

    def ShowHelp(self):
        WebHelp('Camera Options.html')

    def AlphaChanged(self, val):
        self.alphaLabel.setText(str(val))
        Globals.VideoInfo['picamera']['preview']['alpha'] = val
        if self.thread: self.thread.ApplyPreviewAlpha()

    def close_preview(self):
        """Close the preview window if it is open."""
        if self.thread:
            if hasattr(self.thread, 'preview_widget') and self.thread.preview_widget:
                self.thread.preview_widget.close()
                self.thread.preview_widget = None
            Globals.VideoInfo['picamera']['preview']['visible'] = False

    def accept(self):
        """Close preview before accepting dialog."""
        self.close_preview()
        super().accept()

    def reject(self):
        """Close preview before rejecting dialog."""
        self.close_preview()
        super().reject()

    def showEvent(self, event):
        super().showEvent(event)
        if self.thread:
            Globals.VideoInfo['picamera']['preview']['visible'] = True
            self.thread.PreviewVisibility()
            # Position preview side-by-side with this dialog
            if self.thread.preview_widget:
                dialog_geo = self.geometry()
                preview_x = dialog_geo.x() + dialog_geo.width() + 20
                preview_y = dialog_geo.y()
                self.thread.preview_widget.move(preview_x, preview_y)

    def closeEvent(self, event):
        self.close_preview()
        super().closeEvent(event)

class NullCamera(BaseCamera):
    def __init__(self):
        super().__init__()
        self.type = None
    def Initialize(self): pass
    def Shutdown(self): pass

class Webcam(BaseCamera):
    def __init__(self):
        super().__init__()
        self.type = 'webcam'
        BaseCamera.WebcamType = "USB Webcam"
        BaseCamera.WebcamInfo = "(OpenCV support)"
    def Initialize(self): pass
    def Shutdown(self): pass
    def SetPreview(self): pass
    def CameraOptions(self): pass
    def PreviewPrefs(self): pass
    def TakePicture(self, path): pass
    def StartRecording(self, filename): pass
    def StopRecording(self): pass
