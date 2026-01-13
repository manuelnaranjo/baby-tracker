"""
Face Tracking Module
Combines face detection with PTZ camera control to track faces
"""

import cv2
import logging
import time
from typing import Optional
import numpy as np

from camera_control import PTZController
from face_detector import FaceDetector

logger = logging.getLogger(__name__)


class FaceTracker:
    """Tracks detected faces by controlling PTZ camera"""

    def __init__(self, ptz_controller: PTZController, face_detector: FaceDetector,
                 pan_speed: float = 0.3, tilt_speed: float = 0.3, zoom_speed: float = 0.0,
                 dead_zone: float = 0.15, update_interval: float = 0.5,
                 display_max_width: int = 1280, display_max_height: int = 720):
        """
        Initialize face tracker

        Args:
            ptz_controller: PTZ camera controller
            face_detector: Face detector
            pan_speed: Pan movement speed (0.0 to 1.0)
            tilt_speed: Tilt movement speed (0.0 to 1.0)
            zoom_speed: Zoom movement speed (0.0 to 1.0)
            dead_zone: Center dead zone threshold (0.0 to 1.0)
            update_interval: Minimum time between movements in seconds
            display_max_width: Maximum width for display window (default: 1280)
            display_max_height: Maximum height for display window (default: 720)
        """
        self.ptz = ptz_controller
        self.detector = face_detector
        self.pan_speed = pan_speed
        self.tilt_speed = tilt_speed
        self.zoom_speed = zoom_speed
        self.dead_zone = dead_zone
        self.update_interval = update_interval
        self.last_update_time = 0
        self.video_capture: Optional[cv2.VideoCapture] = None
        self.running = False
        self.display_max_width = display_max_width
        self.display_max_height = display_max_height
        self.display_scale = 1.0

    def start_video_stream(self, rtsp_uri: str) -> bool:
        """
        Start video capture from RTSP stream

        Args:
            rtsp_uri: RTSP stream URI

        Returns:
            True if stream started successfully
        """
        try:
            logger.info(f"Starting video stream: {rtsp_uri}")
            self.video_capture = cv2.VideoCapture(rtsp_uri)

            if not self.video_capture.isOpened():
                logger.error("Failed to open video stream")
                return False

            # Read a test frame
            ret, frame = self.video_capture.read()
            if not ret:
                logger.error("Failed to read frame from video stream")
                return False

            logger.info(f"Video stream started: {frame.shape[1]}x{frame.shape[0]}")
            return True

        except Exception as e:
            logger.error(f"Failed to start video stream: {e}")
            return False

    def stop_video_stream(self):
        """Stop video capture"""
        if self.video_capture:
            self.video_capture.release()
            self.video_capture = None
            logger.info("Video stream stopped")

    def _calculate_display_scale(self, frame_width: int, frame_height: int) -> float:
        """
        Calculate scaling factor to fit frame within display limits

        Args:
            frame_width: Original frame width
            frame_height: Original frame height

        Returns:
            Scale factor (1.0 = no scaling, <1.0 = scale down)
        """
        width_scale = self.display_max_width / frame_width
        height_scale = self.display_max_height / frame_height

        # Use the smaller scale to ensure both dimensions fit
        scale = min(width_scale, height_scale, 1.0)

        return scale

    def _resize_for_display(self, frame: np.ndarray) -> np.ndarray:
        """
        Resize frame for display if needed

        Args:
            frame: Original frame

        Returns:
            Resized frame
        """
        if self.display_scale >= 1.0:
            return frame

        height, width = frame.shape[:2]
        new_width = int(width * self.display_scale)
        new_height = int(height * self.display_scale)

        return cv2.resize(frame, (new_width, new_height), interpolation=cv2.INTER_AREA)

    def track_face(self, enable_display: bool = False) -> bool:
        """
        Main tracking loop - reads frames and adjusts camera to keep face centered

        Args:
            enable_display: Show annotated video feed (requires display)

        Returns:
            True if frame was processed successfully
        """
        if not self.video_capture:
            logger.error("Video stream not started")
            return False

        # Read frame
        ret, frame = self.video_capture.read()
        if not ret:
            logger.warning("Failed to read frame")
            return False

        frame_height, frame_width = frame.shape[:2]

        # Calculate display scale on first frame
        if enable_display and self.display_scale == 1.0:
            self.display_scale = self._calculate_display_scale(frame_width, frame_height)
            if self.display_scale < 1.0:
                logger.info(f"Display scaling: {self.display_scale:.2f} (resize to fit {self.display_max_width}x{self.display_max_height})")

        # Detect faces
        faces = self.detector.detect_faces(frame)

        if not faces:
            # No face detected - stop movement
            self.ptz.stop()
            if enable_display:
                display_frame = self._resize_for_display(frame)
                cv2.imshow('Baby Face Tracker', display_frame)
            return True

        # Get largest face (assumed to be the baby)
        largest_face = self.detector.get_largest_face(faces)

        if not largest_face:
            return True

        # Calculate offset from center
        x_offset, y_offset = self.detector.calculate_offset_from_center(
            largest_face, frame_width, frame_height
        )

        logger.debug(f"Face offset: x={x_offset:.2f}, y={y_offset:.2f}")

        # Check if we should move (outside dead zone)
        should_move = abs(x_offset) > self.dead_zone or abs(y_offset) > self.dead_zone

        # Throttle updates
        current_time = time.time()
        time_since_last_update = current_time - self.last_update_time

        if should_move and time_since_last_update >= self.update_interval:
            # Calculate movement velocities
            pan_velocity = self._calculate_velocity(x_offset, self.pan_speed)
            tilt_velocity = self._calculate_velocity(y_offset, self.tilt_speed)

            logger.debug(f"Moving camera: pan={pan_velocity:.2f}, tilt={tilt_velocity:.2f}")

            # Move camera
            self.ptz.continuous_move(pan_velocity, tilt_velocity, 0, timeout=self.update_interval)

            self.last_update_time = current_time
        elif not should_move:
            # Face is centered - stop movement
            self.ptz.stop()

        # Display annotated frame
        if enable_display:
            annotated_frame = self.detector.draw_faces(frame, faces)

            # Draw dead zone
            dead_zone_width = int(frame_width * self.dead_zone)
            dead_zone_height = int(frame_height * self.dead_zone)
            center_x, center_y = frame_width // 2, frame_height // 2

            cv2.rectangle(
                annotated_frame,
                (center_x - dead_zone_width, center_y - dead_zone_height),
                (center_x + dead_zone_width, center_y + dead_zone_height),
                (255, 0, 0), 2
            )

            # Draw crosshair at center
            cv2.line(annotated_frame, (center_x - 20, center_y), (center_x + 20, center_y), (255, 0, 0), 2)
            cv2.line(annotated_frame, (center_x, center_y - 20), (center_x, center_y + 20), (255, 0, 0), 2)

            # Resize for display if needed
            display_frame = self._resize_for_display(annotated_frame)
            cv2.imshow('Baby Face Tracker', display_frame)

        return True

    def _calculate_velocity(self, offset: float, max_speed: float) -> float:
        """
        Calculate movement velocity based on offset

        Args:
            offset: Normalized offset from center (-1.0 to 1.0)
            max_speed: Maximum speed (0.0 to 1.0)

        Returns:
            Movement velocity
        """
        # Apply dead zone
        if abs(offset) <= self.dead_zone:
            return 0.0

        # Proportional control with speed limit
        velocity = offset * max_speed

        # Clamp to max speed
        velocity = max(-max_speed, min(max_speed, velocity))

        return velocity

    def run(self, enable_display: bool = False):
        """
        Run continuous face tracking

        Args:
            enable_display: Show video feed window
        """
        self.running = True
        logger.info("Starting face tracking loop")

        try:
            while self.running:
                if not self.track_face(enable_display):
                    logger.warning("Tracking failed, retrying...")
                    time.sleep(1)
                    continue

                # Check for quit key (if display enabled)
                if enable_display:
                    if cv2.waitKey(1) & 0xFF == ord('q'):
                        logger.info("Quit key pressed")
                        break

        except KeyboardInterrupt:
            logger.info("Interrupted by user")
        except Exception as e:
            logger.error(f"Tracking error: {e}")
        finally:
            self.stop()

    def stop(self):
        """Stop tracking and clean up"""
        self.running = False
        self.ptz.stop()
        self.stop_video_stream()
        cv2.destroyAllWindows()
        logger.info("Face tracking stopped")
