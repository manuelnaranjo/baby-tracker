# Baby Face Tracker - Development Documentation

This document provides technical context and development information for AI assistants and developers working on this project.

## Project Overview

This is a Python-based baby face tracking application that uses computer vision and PTZ (Pan-Tilt-Zoom) camera control to automatically keep a baby centered in the camera frame. It's designed to run on a Raspberry Pi 4 and works with ONVIF-compatible PTZ cameras, specifically those using the SmartLife Android app.

## Architecture

### Core Components

1. **camera_control.py** - PTZ Camera Control Layer
   - Manages ONVIF protocol communication
   - Handles PTZ movement commands (continuous move, stop, home position)
   - Retrieves RTSP stream URI for video feed
   - Provides status monitoring

2. **face_detector.py** - Computer Vision Layer
   - Uses OpenCV's Haar Cascade classifier for face detection
   - Detects faces in video frames
   - Calculates face position relative to frame center
   - Returns normalized offset coordinates for tracking

3. **face_tracker.py** - Tracking Logic Layer
   - Combines face detection with PTZ control
   - Implements proportional control algorithm
   - Manages dead zone to prevent jitter
   - Handles video stream capture from RTSP
   - Provides optional visual feedback with annotated frames

4. **storage_manager.py** - Recording Management Layer
   - Interfaces with ONVIF recording services
   - Monitors SD card storage capacity
   - Attempts to enable continuous recording
   - Note: Most cameras handle storage rotation automatically

5. **main.py** - Application Entry Point
   - Loads configuration from YAML file
   - Initializes all components
   - Manages application lifecycle
   - Handles graceful shutdown
   - Provides CLI interface with argument parsing

### Configuration System

- **config.yaml** - Main configuration file (gitignored for security)
- **config.yaml.example** - Template for users to copy
- Separate sections for camera credentials, tracking parameters, and recording settings
- Uses PyYAML for parsing

## Technical Details

### Face Detection Algorithm

- **Algorithm**: Haar Cascade Classifier (frontal face)
- **Reasoning**: Lightweight, works well on Raspberry Pi, good for baby faces
- **Trade-offs**:
  - Less accurate than deep learning approaches
  - Requires frontal face view
  - Lighting sensitive
  - But: Real-time capable on limited hardware

### PTZ Control Strategy

- **Method**: ONVIF Continuous Move
- **Control**: Proportional speed based on offset distance
- **Dead Zone**: Center region where no movement occurs (prevents oscillation)
- **Update Rate**: Configurable (default 0.5s) to balance responsiveness and smoothness

### Video Processing Pipeline

```
RTSP Stream → OpenCV VideoCapture → Frame Grabbing →
Face Detection → Offset Calculation → PTZ Command →
(Optional) Annotated Display
```

### Threading Model

- Main thread: Video processing and face tracking loop
- Background daemon thread: Periodic storage checks
- Signal handlers: Graceful shutdown on SIGINT/SIGTERM

## Key Design Decisions

### Why Haar Cascade over Deep Learning?

1. **Performance**: Runs efficiently on Raspberry Pi without GPU
2. **Simplicity**: No model training or large dependencies
3. **Sufficient**: Works well for the single-purpose baby tracking use case
4. **Latency**: Very low detection latency for responsive tracking

### Why Continuous Move vs Absolute Positioning?

1. **Compatibility**: More universally supported across ONVIF cameras
2. **Smoothness**: Allows for gradual, smooth movements
3. **Proportional Control**: Easy to implement speed-based tracking

### Why YAML for Configuration?

1. **Human-readable**: Easy for users to edit
2. **Comments**: Can include documentation inline
3. **Structure**: Supports nested configuration naturally
4. **Security**: Easy to gitignore credentials

## Dependencies Rationale

- **onvif-zeep**: Well-maintained ONVIF Python library with good camera support
- **opencv-python**: Industry standard for computer vision tasks
- **numpy**: Required by OpenCV, efficient array operations
- **Pillow**: Image processing utilities (future enhancements)
- **pyyaml**: Standard YAML parser for Python

## Known Limitations

### ONVIF Recording Control

Not all cameras support full ONVIF recording management:
- Recording enablement may require web interface configuration
- Storage deletion via ONVIF is often not supported
- Most cameras use circular buffer recording automatically
- Storage management code attempts best-effort but may not work on all cameras

### Face Detection Constraints

- Requires sufficient lighting
- Works best with frontal faces
- May lose tracking if baby turns away
- Single face optimization (tracks largest face)

### Performance Considerations

- Video resolution affects processing speed
- Higher update rates increase CPU usage
- RTSP stream latency varies by camera
- Network bandwidth affects stream quality

## Development Guidelines

### Adding New Features

When extending this codebase:

1. **Maintain separation of concerns**: Keep camera control, detection, and tracking separate
2. **Configuration-driven**: Add new parameters to config.yaml, not hardcoded
3. **Logging**: Use the logging module consistently for debugging
4. **Error handling**: Gracefully handle camera disconnections and failures
5. **Testing**: Test with actual camera hardware when possible

### Code Style

- Follow PEP 8 conventions
- Use type hints where beneficial
- Document complex algorithms with comments
- Keep functions focused and single-purpose

### Testing Considerations

- **Hardware dependency**: Full testing requires physical camera
- **Network dependency**: Requires camera on same network
- **Mock testing**: Consider mocking ONVIF responses for unit tests
- **Integration testing**: Test full pipeline with real camera

## Potential Enhancements

### Short-term Improvements

1. **Baby-specific detection**: Train custom classifier for baby faces
2. **Multi-face tracking**: Identify and track specific baby among multiple faces
3. **Motion detection**: Reduce processing when no movement detected
4. **Adaptive speeds**: Adjust pan/tilt speed based on face size (distance)

### Medium-term Improvements

1. **Face recognition**: Use deep learning to identify specific baby
2. **Activity detection**: Detect sleeping, crying, playing states
3. **Time-lapse recording**: Create summary videos of the day
4. **Web interface**: Remote monitoring and control via browser
5. **Mobile notifications**: Alert when baby wakes or needs attention

### Long-term Improvements

1. **Multi-camera support**: Track baby across multiple rooms
2. **Predictive tracking**: Anticipate movement patterns
3. **Voice detection**: Track based on baby sounds
4. **Smart highlights**: Automatically create clips of interesting moments
5. **ML-based optimization**: Learn optimal tracking parameters

## Debugging Tips

### Camera Connection Issues

```bash
# Test ONVIF connectivity
python3 -c "from onvif import ONVIFCamera; cam = ONVIFCamera('IP', 8000, 'user', 'pass'); print(cam.devicemgmt.GetDeviceInformation())"

# Test RTSP stream
ffplay "rtsp://user:pass@IP:554/stream"
```

### Face Detection Issues

- Check lighting conditions
- Verify camera angle (face should be visible)
- Test with static image first
- Adjust scaleFactor and minNeighbors parameters

### Performance Profiling

```python
import cProfile
cProfile.run('face_tracker.run()', 'profile_stats')

import pstats
p = pstats.Stats('profile_stats')
p.sort_stats('cumulative').print_stats(20)
```

### Log Analysis

```bash
# Watch real-time logs
tail -f baby_tracker.log

# Search for errors
grep ERROR baby_tracker.log

# Track face detection frequency
grep "Face offset" baby_tracker.log | wc -l
```

## Hardware Compatibility

### Tested Configurations

- **Raspberry Pi 4 Model B (4GB)**: Recommended, good performance
- **Camera**: ONVIF-compliant PTZ with SmartLife support
- **Network**: Wired Ethernet recommended for stable streaming

### Minimum Requirements

- Raspberry Pi 3B+ or better
- 1GB RAM minimum, 2GB+ recommended
- 10 Mbps network bandwidth for video streaming
- SD card with 8GB+ for OS and dependencies

## Security Considerations

### Credential Management

- **Never commit config.yaml**: Contains sensitive credentials
- **File permissions**: Consider `chmod 600 config.yaml`
- **Network security**: Use strong camera passwords
- **Local network**: Keep camera on private network segment

### Video Privacy

- Recordings contain sensitive baby footage
- Consider encryption for stored videos
- Secure network to prevent unauthorized access
- Review camera's cloud service privacy policies

## Deployment Notes

### Production Deployment

1. Use systemd service for automatic startup
2. Monitor logs via journalctl
3. Set up log rotation to prevent disk filling
4. Consider UPS for Raspberry Pi to prevent corruption
5. Regular backups of configuration files

### Performance Optimization

- Lower video resolution if CPU usage is high
- Increase update_interval to reduce processing frequency
- Use hardware-accelerated OpenCV build if available
- Consider overclocking Raspberry Pi (with adequate cooling)

## Contributing

When contributing to this project:

1. Test changes with actual hardware
2. Update documentation for new features
3. Maintain backward compatibility with config.yaml
4. Add logging for new functionality
5. Consider resource constraints of Raspberry Pi

## License

This project is provided as-is for personal use. See LICENSE file for details.

## Support Resources

- ONVIF Specification: https://www.onvif.org/specs/
- OpenCV Documentation: https://docs.opencv.org/
- Python onvif-zeep: https://github.com/FalkTannhaeuser/python-onvif-zeep
- Raspberry Pi Documentation: https://www.raspberrypi.org/documentation/

## Version History

- **v1.0.0** (2026-01): Initial release with basic face tracking, PTZ control, and storage management
