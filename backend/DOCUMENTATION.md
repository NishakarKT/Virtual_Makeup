# Virtual Makeup Library & API Documentation

## Table of Contents

1. [Overview](#overview)
2. [Installation](#installation)
3. [Library Usage](#library-usage)
4. [API Endpoints](#api-endpoints)
5. [WebRTC Integration](#webrtc-integration)
6. [Frontend Implementation](#frontend-implementation)
7. [Error Handling](#error-handling)
8. [Performance Optimization](#performance-optimization)
9. [Troubleshooting](#troubleshooting)

---

## Overview

The Virtual Makeup system provides real-time virtual makeup application on images and video streams using advanced facial landmark detection. The system consists of a Python library for core functionality, a FastAPI server for web-based access, and a React frontend for user interaction.

### Key Features

- Real-time virtual makeup application
- Static image processing
- WebRTC video stream processing
- Facial landmark detection using MediaPipe
- Robust error handling
- Simplified, clean user interface

---

## Installation

### Prerequisites

- Python 3.8 or higher
- Node.js 14 or higher (for frontend)
- WebRTC-compatible browser (for video processing)

### Backend Setup

1. Navigate to the backend directory:
   ```bash
   cd backend
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Start the server:
   ```bash
   python start_server.py
   ```

4. Verify the server is running:
   ```bash
   curl http://localhost:8000/health
   ```

Expected response:
```json
{
  "status": "healthy",
  "library": "virtual_makeup_lib"
}
```

### Frontend Setup

1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Start the development server:
   ```bash
   npm start
   ```

4. Open your browser to `http://localhost:3000`

---

## Library Usage

### Basic Import

```python
from library import VirtualMakeupProcessor
```

### Initialize Components

```python
# Initialize the makeup processor
makeup_processor = VirtualMakeupProcessor()
```

### Process Static Images

```python
from PIL import Image
import numpy as np

# Load an image
image = Image.open('face.jpg')

# Get default makeup parameters
default_makeup = makeup_processor.get_default_makeup_params()

# Apply makeup to image
processed_image = makeup_processor.process_image_file('face.jpg', default_makeup, 0.2)

# Or process PIL image
processed_image = makeup_processor.process_pil_image(image, default_makeup, 0.2)

# Or process numpy array
img_array = np.array(image)
processed_array = makeup_processor.process_media_stream(img_array, default_makeup, 0.2)
```

### Process Video Streams

```python
# Process video frames (for WebRTC)
def process_frame(img, makeup_params, intensity):
    return makeup_processor.process_media_stream(img, makeup_params, intensity)
```

### Makeup Parameters

Makeup parameters use hex color codes for different facial features:

```python
makeup_params = {
    "LIP_UPPER": "#AA0A1E",      # Upper lip color
    "LIP_LOWER": "#AA0A1E",      # Lower lip color
    "EYEBROW_LEFT": "#3B2F2F",   # Left eyebrow color
    "EYEBROW_RIGHT": "#3B2F2F",  # Right eyebrow color
    "EYELINER_LEFT": "#000000",  # Left eyeliner color
    "EYELINER_RIGHT": "#000000", # Right eyeliner color
    "EYESHADOW_LEFT": "#660033", # Left eyeshadow color
    "EYESHADOW_RIGHT": "#660033",# Right eyeshadow color
    "BLUSH_LEFT": "#DF5B6F",     # Left blush color
    "BLUSH_RIGHT": "#DF5B6F",    # Right blush color
    "FOUNDATION": "#F1E7D5"      # Foundation color
}
```

### Blend Intensity

Controls the opacity of makeup application:
- 0.0: No makeup visible
- 0.2: Subtle makeup (recommended)
- 0.5: Medium intensity
- 1.0: Full intensity

---

## API Endpoints

### Health Check

**GET** `/health`

Check API status and library availability.

**Response:**
```json
{
  "status": "healthy",
  "library": "virtual_makeup_lib"
}
```

### WebRTC Video Processing

**POST** `/offer`

Process real-time video streams with virtual makeup application.

**Request Body:**
```json
{
  "sdp": "v=0\r\no=- 1234567890 2 IN IP4 127.0.0.1\r\n...",
  "type": "offer",
  "makeup": {
    "selectedMakeup": {
      "LIP_UPPER": "#AA0A1E",
      "LIP_LOWER": "#AA0A1E",
      "EYEBROW_LEFT": "#3B2F2F",
      "EYEBROW_RIGHT": "#3B2F2F",
      "EYELINER_LEFT": "#000000",
      "EYELINER_RIGHT": "#000000",
      "EYESHADOW_LEFT": "#660033",
      "EYESHADOW_RIGHT": "#660033",
      "BLUSH_LEFT": "#DF5B6F",
      "BLUSH_RIGHT": "#DF5B6F",
      "FOUNDATION": "#F1E7D5"
    },
    "blendIntensity": 0.2
  }
}
```

**Response:**
```json
{
  "sdp": "v=0\r\no=- 1234567890 2 IN IP4 127.0.0.1\r\n...",
  "type": "answer"
}
```

---

## WebRTC Integration

### Backend Implementation

The backend uses `aiortc` for WebRTC processing:

```python
from aiortc import RTCPeerConnection, RTCSessionDescription, MediaStreamTrack
from aiortc.contrib.media import VideoFrame

class LatestFrameTrack(MediaStreamTrack):
    kind = "video"
    
    def __init__(self, track, makeup_params, intensity):
        super().__init__()
        self.track = track
        self.makeup_params = makeup_params
        self.intensity = intensity
        self.frame_count = 0
        self.processing = False
    
    async def recv(self):
        frame = await self.track.recv()
        
        if not self.processing:
            try:
                self.processing = True
                img = frame.to_ndarray(format="bgr24")
                processed = await asyncio.to_thread(
                    process_frame, img, self.makeup_params, self.intensity["value"]
                )
                new_frame = VideoFrame.from_ndarray(processed, format="bgr24")
                new_frame.pts = frame.pts
                new_frame.time_base = frame.time_base
                return new_frame
            except Exception as e:
                print(f"Error processing frame: {e}")
                return frame
            finally:
                self.processing = False
        return frame
```

### Data Channel Communication

Real-time makeup parameter updates via WebRTC data channels:

```python
@pc.on("datachannel")
def on_datachannel(channel):
    @channel.on("message")
    def on_message(message):
        try:
            data = json.loads(message)
            if "selectedMakeup" in data:
                pc._makeup_params.update(data["selectedMakeup"])
            if "blendIntensity" in data:
                pc._intensity["value"] = data["blendIntensity"]
        except Exception as e:
            print(f"Error updating parameters: {e}")
```

---

## Frontend Implementation

### React Component Structure

The frontend is built with React and provides a clean, minimal interface:

```javascript
import React, { useRef, useEffect, useState } from "react";

const VirtualMakeupApp = () => {
  // Video refs
  const videoRef = useRef(null);
  const remoteVideoRef1 = useRef(null);
  const remoteVideoRef2 = useRef(null);
  
  // WebRTC refs
  const pcRef1 = useRef(null);
  const pcRef2 = useRef(null);
  
  // State
  const [isCameraOn, setIsCameraOn] = useState(false);
  const [activeRemote, setActiveRemote] = useState(1);
  
  // Default makeup parameters
  const [selectedMakeup, setSelectedMakeup] = useState({
    LIP_UPPER: "#AA0A1E",
    LIP_LOWER: "#AA0A1E",
    EYEBROW_LEFT: "#3B2F2F",
    EYEBROW_RIGHT: "#3B2F2F",
    EYELINER_LEFT: "#000000",
    EYELINER_RIGHT: "#000000",
    EYESHADOW_LEFT: "#660033",
    EYESHADOW_RIGHT: "#660033",
    BLUSH_LEFT: "#DF5B6F",
    BLUSH_RIGHT: "#DF5B6F"
  });
  const [blendIntensity, setBlendIntensity] = useState(0.2);
  
  // ... WebRTC implementation
};
```

### WebRTC Connection Setup

```javascript
const initWebRTC = (stream, remoteRef, pcRef) => {
  const pc = new RTCPeerConnection({
    iceServers: [{ urls: "stun:stun.l.google.com:19302" }]
  });
  
  // Add local stream
  stream.getTracks().forEach((track) => {
    pc.addTrack(track, stream);
  });
  
  // Create data channel
  const dc = pc.createDataChannel("makeup");
  pc.dataChannel = dc;
  
  dc.onopen = () => {
    const makeupData = { 
      selectedMakeup: makeupRef.current, 
      blendIntensity: intensityRef.current 
    };
    dc.send(JSON.stringify(makeupData));
  };
  
  // Handle remote stream
  pc.ontrack = (event) => {
    if (event.track.kind === "video") {
      if (remoteRef.current) {
        remoteRef.current.srcObject = event.streams[0];
      }
    }
  };
  
  // Create and send offer
  pc.createOffer()
    .then((offer) => pc.setLocalDescription(offer))
    .then(() =>
      fetch("http://localhost:8000/offer", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          sdp: pc.localDescription.sdp,
          type: pc.localDescription.type,
          makeup: { 
            selectedMakeup: makeupRef.current, 
            blendIntensity: intensityRef.current 
          }
        })
      })
    )
    .then((res) => res.json())
    .then((answer) => pc.setRemoteDescription(answer))
    .catch((err) => console.error("WebRTC error:", err));
};
```

### Dual Connection System

The frontend uses a dual connection system for stability:

```javascript
// runCycle schedules reinitialization and swapping between slots
const runCycle = (stream, currentActive) => {
  if (currentActive === 1) {
    // Slot A is active; schedule reinit for slot B at T+10 sec
    const prepareB = setTimeout(() => {
      if (pcRef2.current) {
        pcRef2.current.close();
        pcRef2.current = null;
      }
      initWebRTC(stream, remoteVideoRef2, pcRef2);
    }, 10000);
    
    // At T+15 sec, swap to slot B and close slot A
    const swapToB = setTimeout(() => {
      setActiveRemote(2);
      if (pcRef1.current) {
        pcRef1.current.close();
        pcRef1.current = null;
      }
      runCycle(stream, 2);
    }, 15000);
    
    return () => {
      clearTimeout(prepareB);
      clearTimeout(swapToB);
    };
  }
  // Similar logic for slot B to slot A transition
};
```

---

## Error Handling

### Error Response Format

```json
{
  "error": "Error description",
  "details": "Additional error information (optional)"
}
```

### Common Error Codes

| Status Code | Error Type | Description |
|-------------|------------|-------------|
| 200 | Success | Request completed successfully |
| 400 | Bad Request | Invalid request format or parameters |
| 404 | Not Found | Endpoint not found |
| 413 | Payload Too Large | Image file too large |
| 415 | Unsupported Media Type | Invalid image format |
| 500 | Internal Server Error | Server processing error |

### Face Detection Errors

The system handles face detection failures gracefully:

1. **No Face Detected**: Returns original image without makeup
2. **Face Detection Algorithm Error**: Returns original image with error message
3. **Makeup Application Error**: Returns original image with error message

### Graceful Degradation

- Frame processing timeouts return original frames
- Face detection failures return original images
- WebRTC connection issues are handled with retry mechanisms
- Continuous operation even when errors occur

---

## Performance Optimization

### Image Processing Optimization

1. **Format**: Use JPG or PNG formats
2. **Size**: Keep images under 10MB
3. **Resolution**: Optimal resolution is 640x480 to 1920x1080
4. **Lighting**: Ensure good lighting for better face detection

### WebRTC Optimization

1. **Reduce Video Resolution**
   ```javascript
   const constraints = {
       video: {
           width: { ideal: 1280, min: 640 },
           height: { ideal: 720, min: 480 },
           frameRate: { ideal: 30, min: 15 }
       }
   };
   ```

2. **Lower Makeup Intensity**
   ```javascript
   const makeup = {
       selectedMakeup: { ... },
       blendIntensity: 0.2  // Moderate intensity for good performance
   };
   ```

3. **Dual Connection System**
   - Automatic connection cycling prevents freezing
   - Fallback frame capture during transitions
   - Graceful connection management

### Server Optimization

- Async processing for I/O operations
- Connection pooling for database operations
- Caching for frequently used data
- Load balancing for multiple servers

### Client Optimization

- Lazy loading of resources
- Debouncing user input
- Throttling frequent updates
- Proper memory management and cleanup

---

## Troubleshooting

### Common Issues and Solutions

#### 1. Face Detection Fails

**Problem**: No face detected in image/video

**Solutions**:
- Ensure good lighting conditions
- Face should be clearly visible and centered
- Check image quality and resolution
- Try different face angles
- Ensure face is not partially obscured

#### 2. WebRTC Connection Issues

**Problem**: Video stream not working

**Solutions**:
- Check browser compatibility (Chrome, Firefox, Safari)
- Ensure HTTPS is used in production
- Verify network connectivity
- Check firewall settings
- Restart the browser

#### 3. High CPU Usage

**Problem**: System becomes slow during processing

**Solutions**:
- Reduce video resolution to 640x480
- Lower frame rate to 15 FPS
- Use lower intensity values (0.1-0.2)
- Simplify makeup effects
- Close unnecessary applications

#### 4. Video Freezing or Pixelation

**Problem**: Video quality degrades over time

**Solutions**:
- The dual connection system should handle this automatically
- Check if connections are cycling properly
- Restart the camera if issues persist
- Ensure stable network connection

#### 5. Memory Issues

**Problem**: Memory usage increases over time

**Solutions**:
- Properly close WebRTC connections
- Clean up image resources
- Restart the server periodically
- Monitor memory usage
- Implement garbage collection

### Debug Information

#### Enable Debug Logging

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

#### Check API Health

```bash
curl -v http://localhost:8000/health
```

#### Monitor WebRTC Stats

```javascript
// Get connection statistics
const stats = await pc.getStats();
stats.forEach(report => {
    console.log(report);
});
```

#### Frontend Console Logging

The frontend includes extensive console logging for debugging:

```javascript
console.log("🎨 Makeup update sent:", makeupData);
console.log("📊 Data channel state:", pc.dataChannel.readyState);
console.log("Data channel open for", remoteRef === remoteVideoRef1 ? "Slot A" : "Slot B");
```

### Troubleshooting Steps

1. **Check System Health**
   - Verify API is running: `curl http://localhost:8000/health`
   - Check frontend is accessible: `http://localhost:3000`
   - Monitor CPU and memory usage

2. **Optimize Settings**
   - Reduce video resolution to 640x480
   - Lower makeup intensity to 0.1-0.2
   - Use fewer makeup effects
   - Improve lighting conditions

3. **Check Hardware**
   - Ensure sufficient CPU power
   - Verify adequate memory
   - Check GPU acceleration if available
   - Monitor network bandwidth

4. **Restart Services**
   - Restart the API server
   - Clear browser cache
   - Restart the browser
   - Check for system updates

---

## Additional Resources

### Documentation
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [WebRTC API](https://developer.mozilla.org/en-US/docs/Web/API/WebRTC_API)
- [MediaPipe Face Mesh](https://google.github.io/mediapipe/solutions/face_mesh)
- [React Documentation](https://reactjs.org/docs/)

### Libraries
- [aiortc](https://github.com/aiortc/aiortc) - WebRTC for Python
- [MediaPipe](https://mediapipe.dev/) - Face detection
- [OpenCV](https://opencv.org/) - Image processing
- [React](https://reactjs.org/) - Frontend framework

### Support
- Check this documentation for common solutions
- Monitor system performance using browser dev tools
- Review error logs for specific issues
- Test with different image/video inputs

---

## License

This system is provided as-is for educational and development purposes. For commercial use, please ensure compliance with all applicable licenses and regulations. 