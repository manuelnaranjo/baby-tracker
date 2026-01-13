"""
Face Detection Module
Uses OpenCV Haar Cascade for baby/face detection
"""

import cv2
import logging
from typing import Optional, Tuple, List
import numpy as np

logger = logging.getLogger(__name__)


class FaceDetector:
    """Detects faces in video frames using OpenCV"""

    def __init__(self):
        """Initialize face detector with Haar Cascade"""
        # Load the pre-trained Haar Cascade for face detection
        # This works well for baby faces too
        cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        self.face_cascade = cv2.CascadeClassifier(cascade_path)

        if self.face_cascade.empty():
            raise RuntimeError("Failed to load face cascade classifier")

        logger.info("Face detector initialized")

    def detect_faces(self, frame: np.ndarray, scale_factor: float = 1.1,
                     min_neighbors: int = 5, min_size: Tuple[int, int] = (30, 30)) -> List[Tuple[int, int, int, int]]:
        """
        Detect faces in a frame

        Args:
            frame: Input image frame (BGR format)
            scale_factor: Parameter specifying how much the image size is reduced at each scale
            min_neighbors: Parameter specifying how many neighbors each candidate rectangle should have
            min_size: Minimum possible object size

        Returns:
            List of face rectangles as (x, y, width, height)
        """
        # Convert to grayscale for detection
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # Detect faces
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=scale_factor,
            minNeighbors=min_neighbors,
            minSize=min_size
        )

        return faces.tolist() if len(faces) > 0 else []

    def get_largest_face(self, faces: List[Tuple[int, int, int, int]]) -> Optional[Tuple[int, int, int, int]]:
        """
        Get the largest face from a list of detected faces

        Args:
            faces: List of face rectangles

        Returns:
            Largest face rectangle or None if no faces
        """
        if not faces:
            return None

        # Find face with largest area
        largest_face = max(faces, key=lambda face: face[2] * face[3])
        return largest_face

    def get_face_center(self, face: Tuple[int, int, int, int]) -> Tuple[int, int]:
        """
        Get the center point of a face rectangle

        Args:
            face: Face rectangle (x, y, width, height)

        Returns:
            Center point (x, y)
        """
        x, y, w, h = face
        center_x = x + w // 2
        center_y = y + h // 2
        return (center_x, center_y)

    def draw_faces(self, frame: np.ndarray, faces: List[Tuple[int, int, int, int]],
                   color: Tuple[int, int, int] = (0, 255, 0), thickness: int = 2) -> np.ndarray:
        """
        Draw rectangles around detected faces

        Args:
            frame: Input image frame
            faces: List of face rectangles
            color: Rectangle color (BGR)
            thickness: Rectangle line thickness

        Returns:
            Frame with faces drawn
        """
        annotated_frame = frame.copy()

        for (x, y, w, h) in faces:
            cv2.rectangle(annotated_frame, (x, y), (x + w, y + h), color, thickness)

            # Draw center point
            center = self.get_face_center((x, y, w, h))
            cv2.circle(annotated_frame, center, 5, color, -1)

        return annotated_frame

    def calculate_offset_from_center(self, face: Tuple[int, int, int, int],
                                     frame_width: int, frame_height: int) -> Tuple[float, float]:
        """
        Calculate how far the face is from the center of the frame

        Args:
            face: Face rectangle (x, y, width, height)
            frame_width: Width of the frame
            frame_height: Height of the frame

        Returns:
            Normalized offset (x_offset, y_offset) where values range from -1.0 to 1.0
            Negative x means face is left of center, positive means right
            Negative y means face is below center, positive means above
        """
        face_center = self.get_face_center(face)
        frame_center = (frame_width // 2, frame_height // 2)

        # Calculate offset in pixels
        x_offset_px = face_center[0] - frame_center[0]
        y_offset_px = frame_center[1] - face_center[1]  # Inverted for PTZ convention

        # Normalize to -1.0 to 1.0 range
        x_offset = x_offset_px / (frame_width / 2)
        y_offset = y_offset_px / (frame_height / 2)

        return (x_offset, y_offset)
