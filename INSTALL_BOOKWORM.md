Step-by-step guide for installing **microLogger** on a fresh Raspberry Pi 4B or 5
running **Raspberry Pi OS BOOKWORM** (64-bit recommended).


## Hardware Requirements

- [ ] Raspberry Pi 4B **or** Raspberry Pi 5
- [ ] Pi Camera module (v2, v3, or HQ Camera – tested with v2)
- [ ] HDMI display **or** VNC remote-desktop access
- [ ] WiFi **or** Ethernet connectivity
- [ ] microSD card (16 GB minimum, 32 GB+ recommended)

---

## Prerequisites

- Fresh install of **Raspberry Pi OS Bookworm** (Desktop, 64-bit)
- Camera physically connected and seated in the CSI ribbon-cable port
- Internet access for package downloads

---

After BOOT
Raspberry configuration > Interfaces
SSH - ON
VNC - ON
SPI - ON
I2C - ON
Reboot

Change to X11
raspi-config
Advanced>Wayland>X11
Activate VNC again

Install LibreOffice
Using Raspberry PI Recommended software

## Step-by-step installation

### 1. Update the system

```bash
sudo apt-get update && sudo apt-get upgrade -y
```
After rebooting, open a terminal again and continue from Step 2.

### 2. Install system packages

```bash
sudo apt install -y \
  python3-pip \
  python3-dev \
  python3-opencv \
  libopencv-dev \
  libatlas-base-dev \
  libtiff-dev \
  libharfbuzz0b \
  ffmpeg \
  xcompmgr \
```
> **Note:** python3.11` is the default interpreter in Bookworm – no extra installation needed.
> **Note:** On Bookworm the camera interface does **not** need to be manually enabled – `libcamera` is active by default.

### 3. Install / downgrade NumPy to 1.x

```bash
pip3 install --break-system-packages "numpy<2"
```
If you already have NumPy 2.x installed, this command will downgrade it.  
`numpy==1.26.4` is a known-good version.

### 4. Install remaining Python dependencies

```bash
pip3 install --break-system-packages \
  PyQt5 \
  pyqtgraph \
  numpy \
  picamera2
```

### 5. (Optional) Install OpenCV for webcam support and video playback

```bash
pip3 install --break-system-packages opencv-python imutils
```

### 6 – Download and Install microLogger

### Option A – ZIP file (current method)

1. Download the ZIP file from the project page.
2. Create the Programs directory:

   ```bash
   mkdir -p ~/Programs
   ```

3. Extract the ZIP into `~/Programs/`:

   ```bash
   cd ~/Programs
   unzip ~/Downloads/microLogger.zip
   ```

   After extraction the directory should look like:

   ```
   ~/Programs/microLogger/
   ├── microLogger.py
   ├── Video.py
   ├── Globals.py
   ├── Assets/
   └── ...
   ```


### 7. Run microLogger

```bash
python3 microLogger.py
```


### Step 8 – Create a Desktop Entry

This adds **microLogger** to the application menu and allows double-click launching.

In a terminal window

#change to the application directory
	cd /usr/share/applications

#create your .desktop file
	sudo nano microLOGGER.desktop

#write the following:
[Desktop Entry]
Name=microLoggerV1.2
Comment=Data Logger for Raspberry Pi
Exec=python3 /home/pi/Programs/microLoggerV1.2/microLogger.py
Icon=/home/pi/Programs/microLoggerV1.2/Assets/microsymbol.png
Type=Application
Encoding=UTF-8
Terminal=false
Categories=None;
Path=/home/pi/Programs/microLoggerV1.2
GenericName=Data Logger for Raspberry Pi

```

> **Note:** If your username is not `pi`, replace `/home/pi/` with your actual home
> directory (e.g. `/home/yourname/`).

```
---

### Step 9.  – Set Up the Compositing Manager (xcompmgr)

`xcompmgr` is required for the **transparent video preview** feature to work.
The following makes it start automatically when the desktop loads.

```bash
mkdir -p ~/.config/autostart
cat > ~/.config/autostart/xcompmgr.desktop << 'EOF'
[Desktop Entry]
Type=Application
Name=xcompmgr
Comment=X11 compositing manager (needed for microLogger transparency)
Exec=xcompmgr -C
Hidden=false
NoDisplay=false
X-GNOME-Autostart-enabled=true
EOF
```

Start it now for the current session (without rebooting):

```bash
xcompmgr -C &
```

---

### Step 10 – First Run

```bash
python3 ~/Programs/microLogger/microLogger.py
```

On first run, microLogger creates these directories and files automatically:

| Path | Description |
|------|-------------|
| `~/Documents/Experiments/` | Experiment data storage |
| `~/Documents/microLogger.INI` | Settings / preferences |
| `~/Documents/microLogger.CAL` | Calibration data |
| `~/Pictures/` | Screenshots |

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| Crash on startup or when opening *Capture → Video Options* with `NumPy 1.x cannot be run in NumPy 2.x` | Run `pip3 install --break-system-packages "numpy<2"` and restart |
| `No module named 'picamera2'` | Run `sudo apt-get install python3-picamera2` |
| `No module named 'cv2'` | OpenCV is optional – ignore, or install with `pip3 install --break-system-packages opencv-python` |
### Camera not detected

```bash
# Check that the camera is listed
libcamera-hello --list-cameras

# If no camera is listed, check the ribbon cable and re-run raspi-config
sudo raspi-config   # Interface Options → Camera → Enable
```

### Preview window has no transparency

```bash
# Confirm xcompmgr is running
ps aux | grep xcompmgr

# If not running, start it manually
xcompmgr -C &

# Confirm you are on X11, not Wayland
echo $XDG_SESSION_TYPE   # should print "x11"
```

> If `echo $XDG_SESSION_TYPE` prints `wayland`, switch to X11:
> logout → on the login screen, click the gear icon and choose
> **Raspberry Pi OS (X11)**.

### `ModuleNotFoundError: No module named 'picamera2'`

```bash
pip3 install --break-system-packages picamera2
```

### `ModuleNotFoundError: No module named 'PyQt5'`

```bash
pip3 install --break-system-packages PyQt5
```

### `ModuleNotFoundError: No module named 'cv2'`

```bash
sudo apt install -y python3-opencv
```

### Video encoding error / ffmpeg not found

```bash
sudo apt install -y ffmpeg
ffmpeg -version   # verify installation
```

### Permission denied on camera

```bash
# Add current user to the video group
sudo usermod -aG video $USER
# Log out and back in for the change to take effect
```

