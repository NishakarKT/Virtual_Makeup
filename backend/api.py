import asyncio
import json
import time
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from aiortc import RTCPeerConnection, RTCSessionDescription, MediaStreamTrack
from aiortc.contrib.media import VideoFrame, MediaRelay
import numpy as np
import cv2


# Import from the virtual makeup library
from library import VirtualMakeupProcessor

from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust for production use
    allow_methods=["*"],
    allow_headers=["*"],
)

relay = MediaRelay()
pcs = set()

# Initialize library components
makeup_processor = VirtualMakeupProcessor()

def process_frame(img, makeup_params, intensity):
    """Process frame using the virtual makeup library."""
    return makeup_processor.process_media_stream(img, makeup_params, intensity)

class LatestFrameTrack(MediaStreamTrack):
    kind = "video"
    
    def __init__(self, track, makeup_params, intensity_container):
        super().__init__()
        self.track = track
        self.makeup_params = makeup_params
        self.intensity = intensity_container
        self.latest = None
        self.processing = False
        self.frame_count = 0
        self.last_frame_time = time.time()
        self.target_fps = 30  # Target 30 FPS
        self.frame_interval = 1.0 / self.target_fps
        
        asyncio.create_task(self._update())

    async def _update(self):
        """Update loop with frame rate control and error handling."""
        while True:
            try:
                frame = await self.track.recv()
                current_time = time.time()
                
                # Frame rate control - skip frames if we're behind
                if current_time - self.last_frame_time < self.frame_interval:
                    # We're ahead of schedule, wait a bit
                    await asyncio.sleep(0.001)
                    continue
                
                # Update frame and timing
                self.latest = frame
                self.last_frame_time = current_time
                self.frame_count += 1
                
            except Exception as e:
                print(f"Error in frame update: {e}")
                # Don't break, keep trying to get frames
                await asyncio.sleep(0.1)  # Small delay before retry
                continue

    async def recv(self):
        """Receive and process frame with rate limiting and error handling."""
        # Wait until a frame is available
        while self.latest is None:
            await asyncio.sleep(0.001)
        
        frame = self.latest
        self.latest = None  # Clear for next frame
        
        # Don't process if already processing (prevent blocking)
        if self.processing:
            return frame
        
        # Process frame with error handling
        try:
            self.processing = True
            
            # Convert frame to numpy array
            img = frame.to_ndarray(format="bgr24")
            print(f"📸 Frame shape: {img.shape}, dtype: {img.dtype}")
            
            # Debug: Print current makeup params every 30 frames
            if self.frame_count % 30 == 0:
                print(f"🎭 Processing frame with makeup: {self.makeup_params}")
                print(f"💪 Intensity: {self.intensity['value']}")
            
            # Process frame
            processed = await asyncio.to_thread(process_frame, img, self.makeup_params, self.intensity["value"])
            
            # Create new frame
            new_frame = VideoFrame.from_ndarray(processed, format="bgr24")
            new_frame.pts = frame.pts
            new_frame.time_base = frame.time_base
            
            return new_frame
        except Exception as e:
            print(f"Error processing frame: {e}")
            # Return original frame if processing fails
            return frame
        finally:
            self.processing = False



@app.post("/offer")
async def offer(request: Request):
    try:
        params = await request.json()
        offer = RTCSessionDescription(sdp=params["sdp"], type=params["type"])
        makeup = params.get("makeup", {})
        makeup_params = makeup.get("selectedMakeup", makeup_processor.get_default_makeup_params())
        intensity = makeup.get("blendIntensity", 0.8)  # Increased default intensity

        # Create mutable containers for dynamic updates.
        mutable_makeup_params = dict(makeup_params)
        intensity_container = {"value": intensity}

        pc = RTCPeerConnection()
        pcs.add(pc)
        pc._makeup_params = mutable_makeup_params
        pc._intensity = intensity_container

        @pc.on("datachannel")
        def on_datachannel(channel):
            print(f"📡 Data channel opened: {channel.label}")
            @channel.on("message")
            def on_message(message):
                try:
                    data = json.loads(message)
                    print(f"📨 Received makeup data: {data}")
                    if "selectedMakeup" in data:
                        pc._makeup_params.update(data["selectedMakeup"])
                        print(f"🎨 Updated makeup params: {pc._makeup_params}")
                    if "blendIntensity" in data:
                        pc._intensity["value"] = data["blendIntensity"]
                        print(f"💪 Updated intensity: {pc._intensity['value']}")
                except Exception as e:
                    print(f"❌ Error updating parameters: {e}")

        @pc.on("track")
        def on_track(track):
            if track.kind == "video":
                latest_track = LatestFrameTrack(track, pc._makeup_params, pc._intensity)
                pc.addTrack(latest_track)

        await pc.setRemoteDescription(offer)
        answer = await pc.createAnswer()
        await pc.setLocalDescription(answer)
        return JSONResponse({
            "sdp": pc.localDescription.sdp,
            "type": pc.localDescription.type,
        })
    except Exception as e:
        print(f"Error in offer endpoint: {e}")
        return JSONResponse({"error": str(e)}, status_code=500)





