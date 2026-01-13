# Baby Face Tracker with PTZ Camera

A Python application for Raspberry Pi 4 that automatically tracks a baby's face using an ONVIF PTZ camera with SmartLife support. The application detects faces using OpenCV, controls the camera's pan/tilt movements to keep the baby centered in frame, and manages SD card recording storage.

## Features

- Real-time face detection and tracking using OpenCV
- Automatic PTZ camera control via ONVIF protocol
- RTSP video stream processing
- SD card recording management with storage rotation
- Configurable tracking sensitivity and dead zones
- Secure credential storage in separate config file
- Graceful shutdown handling
- Comprehensive logging

## Hardware Requirements

- Raspberry Pi 4 (or any Linux system with Python 3.7+)
- ONVIF-compatible PTZ IP camera with SmartLife support
- Camera with SD card for local recording
- Network connection between Pi and camera

## Software Requirements

- Python 3.7 or higher
- pip (Python package manager)

## Installation

### 1. Clone the Repository

Clone the project from GitHub:

```bash
git clone https://github.com/manuelnaranjo/baby-tracker.git
cd baby-tracker
```

### 2. Install System Dependencies

For Raspberry Pi OS / Debian / Ubuntu:

```bash
sudo apt-get update
sudo apt-get install -y python3-pip python3-venv python3-opencv libopencv-dev
```

### 3. Create and Activate Virtual Environment

It's recommended to use a virtual environment to isolate dependencies:

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate
```

Your prompt should now show `(venv)` indicating the virtual environment is active.

### 4. Install Python Dependencies

With the virtual environment activated:

```bash
pip install -r requirements.txt
```

Note: When using venv, you can use `pip` instead of `pip3` since the virtual environment ensures the correct Python version.

To deactivate the virtual environment later:

```bash
deactivate
```

### 5. Configure the Application

Copy the example configuration file:

```bash
cp config.yaml.example config.yaml
```

Edit `config.yaml` with your camera credentials:

```yaml
camera:
  ip: "192.168.2.29"        # Your camera's IP address
  port: 8000                 # ONVIF port (usually 8000)
  username: "admin"          # Camera username
  password: "your_password"  # Camera password

tracking:
  pan_speed: 0.3             # Pan movement speed (0.0 to 1.0)
  tilt_speed: 0.3            # Tilt movement speed (0.0 to 1.0)
  zoom_speed: 0.0            # Zoom speed (leave at 0 for fixed zoom)
  detection_confidence: 0.5  # Face detection threshold
  dead_zone: 0.15            # Center dead zone (no movement if face is here)
  update_interval: 0.5       # Movement update interval in seconds
  auto_scan_enabled: true    # Auto-scan when no face detected
  auto_scan_speed: 0.2       # Scanning speed (slower than tracking)

display:
  max_width: 1280            # Maximum display window width
  max_height: 720            # Maximum display window height

recording:
  manage_storage: true       # Enable storage management
  min_free_space_gb: 10      # Minimum free space to maintain
  check_interval_minutes: 30 # How often to check storage
```

**Important:** Never commit `config.yaml` to version control as it contains your credentials!

## Usage

Make sure to activate your virtual environment before running the application:

```bash
source venv/bin/activate
```

### Basic Usage (No Display)

Run on Raspberry Pi without display (headless mode):

```bash
python3 main.py
```

### With Video Display

If running on a system with display (for testing):

```bash
python3 main.py --display
```

The video window will automatically resize to fit your screen (configured via `display.max_width` and `display.max_height` in config.yaml).

Press 'q' to quit when display is enabled.

### With Debug Logging

For troubleshooting:

```bash
python3 main.py --debug
```

### Custom Configuration File

```bash
python3 main.py --config /path/to/custom/config.yaml
```

### Run as Background Service

To run automatically on startup, use the provided systemd service file.

First, copy the service file to systemd directory:

```bash
sudo cp baby-tracker.service /etc/systemd/system/
```

Then edit it to match your installation:

```bash
sudo nano /etc/systemd/system/baby-tracker.service
```

Update these values:
- Replace `yourusername` with your actual username (e.g., `pi`)
- Replace `/path/to/baby-tracker` with your actual installation path (e.g., `/home/pi/baby-tracker`)

**Example**: If you cloned to `/home/pi/baby-tracker` and your username is `pi`:
```ini
User=pi
WorkingDirectory=/home/pi/baby-tracker
ExecStart=/home/pi/baby-tracker/venv/bin/python /home/pi/baby-tracker/main.py
```

Save the file, then enable and start the service:

```bash
# Reload systemd to recognize the new service
sudo systemctl daemon-reload

# Enable service to start on boot
sudo systemctl enable baby-tracker.service

# Start the service now
sudo systemctl start baby-tracker.service
```

Note: The service uses the Python interpreter from the virtual environment (`venv/bin/python`) to ensure all dependencies are available.

Check status:

```bash
sudo systemctl status baby-tracker.service
```

View logs:

```bash
journalctl -u baby-tracker.service -f
```

## How It Works

1. **Initialization**: Moves camera to home position on startup
2. **Connection**: Connects to the camera via ONVIF protocol and retrieves the RTSP stream URI
3. **Auto-Scan**: When no face is detected for 2 seconds, slowly pans left/right to search for baby
4. **Face Detection**: Uses OpenCV's Haar Cascade classifier to detect faces in real-time
5. **Tracking Logic**: Once face found, calculates the offset of the largest face (baby) from the frame center
6. **PTZ Control**: Sends continuous move commands to pan/tilt the camera to center the face
7. **Dead Zone**: Avoids jitter by not moving when the face is already centered
8. **Recording**: Instructs camera to record to SD card and monitors storage space
9. **Storage Rotation**: Periodically checks SD card space (note: most cameras auto-manage this)

## Configuration Tips

### Tracking Sensitivity

- **Higher `pan_speed`/`tilt_speed`** (0.5-1.0): Faster movements, more responsive but may be jerky
- **Lower speeds** (0.1-0.3): Smoother movements but slower to respond
- **Larger `dead_zone`** (0.2-0.3): Less movement, more stable but baby may drift off-center
- **Smaller dead zone** (0.05-0.15): More precise centering but may move more frequently

### Auto-Scan

- **Enable/disable** with `auto_scan_enabled: true/false`
- **Lower `auto_scan_speed`** (0.1-0.2): Slower, more thorough scanning
- **Higher speed** (0.3-0.5): Faster scanning but may miss faces
- Camera automatically pans when no face detected for 2 seconds
- Scanning stops immediately when face is found

### Face Detection

- Haar Cascade works well for frontal faces
- May have difficulty with profile views or when baby looks away
- Ensure good lighting for best detection results

### Recording

Most ONVIF cameras handle SD card recording management automatically:
- Configure recording settings via camera's web interface
- Set to "circular buffer" or "overwrite oldest" mode
- The application will attempt to enable recording and monitor space
- Manual deletion via ONVIF is not universally supported

## Troubleshooting

### Camera Not Connecting

1. Verify camera IP address: `ping 192.168.2.29`
2. Check ONVIF port (usually 8000 or 80)
3. Verify credentials in config.yaml
4. Ensure camera's ONVIF service is enabled in web interface

### No Video Stream

1. Check if RTSP is enabled on camera
2. Try accessing RTSP URL directly with VLC
3. Check firewall settings on Pi and camera

### Face Detection Not Working

1. Ensure good lighting
2. Baby should be facing camera
3. Adjust `detection_confidence` in config
4. Check video stream quality

### Camera Not Moving

1. Verify PTZ capabilities are enabled on camera
2. Check if camera supports continuous move
3. Try higher `pan_speed`/`tilt_speed` values
4. Ensure camera is not in preset tour mode

### High CPU Usage

On Raspberry Pi:
- Lower video resolution in camera settings
- Increase `update_interval` to reduce processing frequency
- Consider using hardware-accelerated OpenCV build

## Files Overview

- `main.py` - Main application entry point
- `camera_control.py` - ONVIF PTZ camera control module
- `face_detector.py` - OpenCV face detection module
- `face_tracker.py` - Face tracking logic combining detection and PTZ control
- `storage_manager.py` - SD card recording and storage management
- `config.yaml` - Configuration file with credentials (create from example)
- `config.yaml.example` - Template configuration file
- `requirements.txt` - Python dependencies
- `baby_tracker.log` - Application log file (created on first run)

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

Copyright (c) 2026 Manuel Naranjo

## Support

For issues with:
- Camera compatibility: Check camera's ONVIF Profile S support
- Face detection: Ensure proper lighting and frontal face visibility
- Raspberry Pi performance: Consider using Pi 4 with 4GB+ RAM

## Future Enhancements

Potential improvements:
- Support for multiple face tracking (select specific baby)
- Motion detection to reduce processing when baby is still
- Time-based recording schedules
- Mobile app for remote monitoring
- Alert notifications when baby moves out of frame
- Deep learning-based face recognition (specific baby identification)
