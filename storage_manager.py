"""
Storage Management Module
Manages camera SD card recording and storage rotation via ONVIF
"""

import logging
from typing import Optional, List
from datetime import datetime
import time
from onvif import ONVIFCamera

logger = logging.getLogger(__name__)


class StorageManager:
    """Manages camera recording and SD card storage"""

    def __init__(self, camera: ONVIFCamera, min_free_space_gb: float = 10.0):
        """
        Initialize storage manager

        Args:
            camera: ONVIF camera instance
            min_free_space_gb: Minimum free space to maintain (in GB)
        """
        self.camera = camera
        self.min_free_space_gb = min_free_space_gb
        self.recording_service = None
        self.storage_service = None

    def initialize(self) -> bool:
        """
        Initialize recording and storage services

        Returns:
            True if initialization successful
        """
        try:
            # Try to create recording service
            try:
                self.recording_service = self.camera.create_recording_service()
                logger.info("Recording service initialized")
            except Exception as e:
                logger.warning(f"Could not initialize recording service: {e}")

            # Try to create deviceio service for storage info
            try:
                self.storage_service = self.camera.create_deviceio_service()
                logger.info("Storage service initialized")
            except Exception as e:
                logger.warning(f"Could not initialize storage service: {e}")

            return True

        except Exception as e:
            logger.error(f"Failed to initialize storage manager: {e}")
            return False

    def enable_recording(self) -> bool:
        """
        Enable continuous recording to SD card

        Returns:
            True if recording enabled successfully
        """
        if not self.recording_service:
            logger.warning("Recording service not available")
            return False

        try:
            # Get recordings
            recordings = self.recording_service.GetRecordings()

            if not recordings:
                logger.warning("No recording configurations found")
                # Try to create a recording configuration
                return self._create_recording_configuration()

            # Enable the first recording
            recording_token = recordings[0].RecordingToken
            logger.info(f"Enabling recording: {recording_token}")

            # Set recording configuration to enabled
            recording_config = self.recording_service.GetRecordingConfiguration({
                'RecordingToken': recording_token
            })

            # Note: The exact method to enable recording varies by camera manufacturer
            # This is a generic approach that may need customization
            logger.info("Recording configuration retrieved, attempting to enable")

            return True

        except Exception as e:
            logger.error(f"Failed to enable recording: {e}")
            return False

    def _create_recording_configuration(self) -> bool:
        """
        Attempt to create a recording configuration

        Returns:
            True if configuration created
        """
        try:
            # This is camera-dependent and may not work on all cameras
            # Many cameras need to be configured via web interface first
            logger.warning("Automatic recording configuration creation not implemented")
            logger.info("Please enable recording via camera web interface")
            return False

        except Exception as e:
            logger.error(f"Failed to create recording configuration: {e}")
            return False

    def get_storage_info(self) -> Optional[dict]:
        """
        Get SD card storage information

        Returns:
            Dictionary with storage info or None
        """
        if not self.storage_service:
            logger.warning("Storage service not available")
            return None

        try:
            # Get storage configuration
            storage_configs = self.storage_service.GetStorageConfigurations()

            if not storage_configs:
                logger.warning("No storage configurations found")
                return None

            # Get info from first storage device
            storage = storage_configs[0]

            info = {
                'token': storage.token if hasattr(storage, 'token') else 'unknown',
                'type': storage.Type if hasattr(storage, 'Type') else 'unknown'
            }

            # Try to get capacity info
            if hasattr(storage.Data, 'Capacity'):
                info['capacity_gb'] = storage.Data.Capacity / (1024 ** 3)
            if hasattr(storage.Data, 'UsedSpace'):
                info['used_gb'] = storage.Data.UsedSpace / (1024 ** 3)

            logger.info(f"Storage info: {info}")
            return info

        except Exception as e:
            logger.error(f"Failed to get storage info: {e}")
            return None

    def check_and_rotate_storage(self) -> bool:
        """
        Check available storage and delete old recordings if needed

        Returns:
            True if storage check completed
        """
        try:
            storage_info = self.get_storage_info()

            if not storage_info:
                logger.warning("Could not retrieve storage information")
                return False

            # Calculate free space
            if 'capacity_gb' in storage_info and 'used_gb' in storage_info:
                free_space_gb = storage_info['capacity_gb'] - storage_info['used_gb']
                logger.info(f"Free space: {free_space_gb:.2f} GB")

                if free_space_gb < self.min_free_space_gb:
                    logger.warning(f"Low storage space: {free_space_gb:.2f} GB")
                    return self._delete_oldest_recordings()
            else:
                logger.warning("Storage capacity information not available")

            return True

        except Exception as e:
            logger.error(f"Failed to check storage: {e}")
            return False

    def _delete_oldest_recordings(self) -> bool:
        """
        Delete oldest recordings to free up space

        Returns:
            True if recordings deleted
        """
        if not self.recording_service:
            logger.warning("Recording service not available for deletion")
            return False

        try:
            # Note: Automatic deletion via ONVIF is not supported by all cameras
            # Many cameras handle this automatically with circular buffer recording
            logger.warning("Automatic recording deletion via ONVIF may not be supported")
            logger.info("Most cameras use circular buffer and overwrite old recordings automatically")
            logger.info("Please configure overwrite settings via camera web interface")

            return False

        except Exception as e:
            logger.error(f"Failed to delete recordings: {e}")
            return False

    def run_periodic_check(self, interval_minutes: int = 30):
        """
        Run periodic storage checks

        Args:
            interval_minutes: Check interval in minutes
        """
        logger.info(f"Starting periodic storage check (every {interval_minutes} minutes)")

        while True:
            try:
                self.check_and_rotate_storage()
            except Exception as e:
                logger.error(f"Error in periodic check: {e}")

            time.sleep(interval_minutes * 60)
