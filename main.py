#!/usr/bin/env python3
"""
Baby Face Tracker - Main Application
Tracks baby's face using PTZ camera and manages SD card recording
"""

import sys
import logging
import yaml
import signal
import threading
from pathlib import Path

from camera_control import PTZController
from face_detector import FaceDetector
from face_tracker import FaceTracker
from storage_manager import StorageManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('baby_tracker.log')
    ]
)

logger = logging.getLogger(__name__)


class BabyTrackerApp:
    """Main application class"""

    def __init__(self, config_path: str = 'config.yaml'):
        """
        Initialize application

        Args:
            config_path: Path to configuration file
        """
        self.config_path = config_path
        self.config = None
        self.ptz_controller = None
        self.face_detector = None
        self.face_tracker = None
        self.storage_manager = None
        self.storage_thread = None
        self.running = False

    def load_config(self) -> bool:
        """
        Load configuration from YAML file

        Returns:
            True if config loaded successfully
        """
        try:
            config_file = Path(self.config_path)

            if not config_file.exists():
                logger.error(f"Configuration file not found: {self.config_path}")
                logger.error("Please copy config.yaml.example to config.yaml and fill in your credentials")
                return False

            with open(config_file, 'r') as f:
                self.config = yaml.safe_load(f)

            logger.info("Configuration loaded successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to load configuration: {e}")
            return False

    def initialize_components(self) -> bool:
        """
        Initialize all components

        Returns:
            True if initialization successful
        """
        try:
            # Initialize PTZ controller
            camera_config = self.config['camera']
            self.ptz_controller = PTZController(
                ip=camera_config['ip'],
                port=camera_config['port'],
                username=camera_config['username'],
                password=camera_config['password']
            )

            if not self.ptz_controller.connect():
                logger.error("Failed to connect to camera")
                return False

            # Initialize face detector
            self.face_detector = FaceDetector()

            # Initialize face tracker
            tracking_config = self.config.get('tracking', {})
            display_config = self.config.get('display', {})
            self.face_tracker = FaceTracker(
                ptz_controller=self.ptz_controller,
                face_detector=self.face_detector,
                pan_speed=tracking_config.get('pan_speed', 0.3),
                tilt_speed=tracking_config.get('tilt_speed', 0.3),
                zoom_speed=tracking_config.get('zoom_speed', 0.0),
                dead_zone=tracking_config.get('dead_zone', 0.15),
                update_interval=tracking_config.get('update_interval', 0.5),
                display_max_width=display_config.get('max_width', 1280),
                display_max_height=display_config.get('max_height', 720),
                auto_scan_enabled=tracking_config.get('auto_scan_enabled', True),
                auto_scan_speed=tracking_config.get('auto_scan_speed', 0.2)
            )

            # Start video stream
            rtsp_uri = self.ptz_controller.get_rtsp_uri()
            if not rtsp_uri:
                logger.error("Failed to get RTSP URI")
                return False

            if not self.face_tracker.start_video_stream(rtsp_uri):
                logger.error("Failed to start video stream")
                return False

            # Initialize storage manager
            recording_config = self.config.get('recording', {})
            if recording_config.get('manage_storage', True):
                self.storage_manager = StorageManager(
                    camera=self.ptz_controller.camera,
                    min_free_space_gb=recording_config.get('min_free_space_gb', 10.0)
                )

                if self.storage_manager.initialize():
                    # Try to enable recording
                    self.storage_manager.enable_recording()

                    # Get initial storage info
                    self.storage_manager.get_storage_info()

                    # Start periodic storage check in background
                    check_interval = recording_config.get('check_interval_minutes', 30)
                    self.storage_thread = threading.Thread(
                        target=self.storage_manager.run_periodic_check,
                        args=(check_interval,),
                        daemon=True
                    )
                    self.storage_thread.start()
                    logger.info("Storage manager started")

            logger.info("All components initialized successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to initialize components: {e}")
            return False

    def run(self, enable_display: bool = False):
        """
        Run the application

        Args:
            enable_display: Show video feed (requires X11/display)
        """
        self.running = True

        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        logger.info("="*60)
        logger.info("Baby Face Tracker Started")
        logger.info("="*60)
        logger.info("Press Ctrl+C to stop")

        if enable_display:
            logger.info("Video display enabled - press 'q' to quit")

        try:
            # Move to home position before starting
            self.face_tracker.initialize_home_position()

            # Run face tracking
            self.face_tracker.run(enable_display=enable_display)

        except Exception as e:
            logger.error(f"Application error: {e}")
        finally:
            self.shutdown()

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info("Shutdown signal received")
        self.running = False
        if self.face_tracker:
            self.face_tracker.stop()

    def shutdown(self):
        """Clean shutdown of all components"""
        logger.info("Shutting down application...")

        if self.face_tracker:
            self.face_tracker.stop()

        if self.ptz_controller:
            self.ptz_controller.disconnect()

        logger.info("Application stopped")


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description='Baby Face Tracker with PTZ Camera')
    parser.add_argument(
        '--config',
        default='config.yaml',
        help='Path to configuration file (default: config.yaml)'
    )
    parser.add_argument(
        '--display',
        action='store_true',
        help='Show video feed window (requires display/X11)'
    )
    parser.add_argument(
        '--debug',
        action='store_true',
        help='Enable debug logging'
    )

    args = parser.parse_args()

    # Set log level
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)

    # Create and run application
    app = BabyTrackerApp(config_path=args.config)

    if not app.load_config():
        logger.error("Failed to load configuration")
        sys.exit(1)

    if not app.initialize_components():
        logger.error("Failed to initialize components")
        sys.exit(1)

    app.run(enable_display=args.display)


if __name__ == '__main__':
    main()
