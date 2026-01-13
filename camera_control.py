"""
ONVIF PTZ Camera Control Module
Handles connection and movement commands for ONVIF-compatible PTZ cameras
"""

import logging
from onvif import ONVIFCamera
from typing import Optional, Tuple
import time

logger = logging.getLogger(__name__)


class PTZController:
    """Controls PTZ camera movements via ONVIF protocol"""

    def __init__(self, ip: str, port: int, username: str, password: str):
        """
        Initialize PTZ camera connection

        Args:
            ip: Camera IP address
            port: ONVIF port (usually 8000)
            username: Camera username
            password: Camera password
        """
        self.ip = ip
        self.port = port
        self.username = username
        self.password = password
        self.camera: Optional[ONVIFCamera] = None
        self.ptz = None
        self.media = None
        self.profile_token = None
        self.rtsp_uri = None

    def connect(self) -> bool:
        """
        Establish connection to the camera

        Returns:
            True if connection successful, False otherwise
        """
        try:
            logger.info(f"Connecting to camera at {self.ip}:{self.port}")
            self.camera = ONVIFCamera(self.ip, self.port, self.username, self.password)

            # Get device info
            info = self.camera.devicemgmt.GetDeviceInformation()
            logger.info(f"Connected to {info.Manufacturer} {info.Model} (FW: {info.FirmwareVersion})")

            # Create PTZ service
            self.ptz = self.camera.create_ptz_service()

            # Create media service
            self.media = self.camera.create_media_service()

            # Get the first media profile
            profiles = self.media.GetProfiles()
            if not profiles:
                logger.error("No media profiles found")
                return False

            self.profile_token = profiles[0].token
            logger.info(f"Using media profile: {self.profile_token}")

            # Get RTSP stream URI
            stream_setup = {
                'StreamSetup': {
                    'Stream': 'RTP-Unicast',
                    'Transport': {'Protocol': 'RTSP'}
                },
                'ProfileToken': self.profile_token
            }
            stream_uri = self.media.GetStreamUri(stream_setup)
            self.rtsp_uri = stream_uri.Uri
            logger.info(f"RTSP URI: {self.rtsp_uri}")

            return True

        except Exception as e:
            logger.error(f"Failed to connect to camera: {e}")
            return False

    def get_rtsp_uri(self) -> Optional[str]:
        """Get the RTSP stream URI"""
        return self.rtsp_uri

    def continuous_move(self, pan: float, tilt: float, zoom: float, timeout: float = 1.0):
        """
        Move camera continuously for specified duration

        Args:
            pan: Pan velocity (-1.0 to 1.0, negative is left, positive is right)
            tilt: Tilt velocity (-1.0 to 1.0, negative is down, positive is up)
            zoom: Zoom velocity (-1.0 to 1.0)
            timeout: Movement duration in seconds
        """
        if not self.ptz or not self.profile_token:
            logger.error("PTZ service not initialized")
            return

        try:
            request = {
                'ProfileToken': self.profile_token,
                'Velocity': {
                    'PanTilt': {'x': pan, 'y': tilt},
                    'Zoom': {'x': zoom}
                },
                'Timeout': f'PT{timeout}S'
            }
            self.ptz.ContinuousMove(request)
        except Exception as e:
            logger.error(f"Failed to move camera: {e}")

    def stop(self):
        """Stop all camera movement"""
        if not self.ptz or not self.profile_token:
            return

        try:
            request = {
                'ProfileToken': self.profile_token,
                'PanTilt': True,
                'Zoom': True
            }
            self.ptz.Stop(request)
        except Exception as e:
            logger.error(f"Failed to stop camera: {e}")

    def go_to_home_position(self):
        """Move camera to home position"""
        if not self.ptz or not self.profile_token:
            return

        try:
            request = {
                'ProfileToken': self.profile_token,
                'Speed': {
                    'PanTilt': {'x': 0.5, 'y': 0.5},
                    'Zoom': {'x': 0.5}
                }
            }
            self.ptz.GotoHomePosition(request)
            logger.info("Moving to home position")
        except Exception as e:
            logger.error(f"Failed to go to home position: {e}")

    def get_status(self) -> Optional[dict]:
        """Get current PTZ status"""
        if not self.ptz or not self.profile_token:
            return None

        try:
            status = self.ptz.GetStatus({'ProfileToken': self.profile_token})
            return {
                'pan': status.Position.PanTilt.x if status.Position else None,
                'tilt': status.Position.PanTilt.y if status.Position else None,
                'zoom': status.Position.Zoom.x if status.Position else None,
            }
        except Exception as e:
            logger.error(f"Failed to get status: {e}")
            return None

    def disconnect(self):
        """Disconnect from camera"""
        if self.camera:
            self.stop()
            logger.info("Disconnected from camera")
            self.camera = None
