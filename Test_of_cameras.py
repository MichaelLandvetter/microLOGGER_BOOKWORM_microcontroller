
#Test for pi camera and USB camera in Bookworm
#OpenCV: pip install opencv-python
#System Tools: vcgencmd is installed by default in Raspberry Pi OS.

import subprocess
import cv2

def check_cameras():
    # 1. Check for Raspberry Pi Camera (CSI)
    # Uses vcgencmd to check for detection
    pi_cam_present = False
    try:
        cmd = ["vcgencmd", "get_camera"]
        result = subprocess.check_output(cmd).decode('utf-8')
        # supported=1 detected=1 means camera is connected
        if "detected=1" in result:
            pi_cam_present = True
    except Exception as e:
        print(f"PI Cam check error: {e}")

    # 2. Check for USB Camera
    # Attempts to open index 0, 1, or 2 (USB cams usually > 0)
    usb_cam_present = False
    for i in range(3):
        cap = cv2.VideoCapture(i)
        if cap.isOpened():
            # Check if it's a valid camera, not just a system device
            if cap.read()[0]: 
                usb_cam_present = True
                cap.release()
                break
            cap.release()
            
    return {
        "Raspberry_Pi_Camera": pi_cam_present,
        "USB_Camera": usb_cam_present
    }

# Execute and Print
status = check_cameras()
print(status)
# Example Output: {'Raspberry_Pi_Camera': True, 'USB_Camera': False}
