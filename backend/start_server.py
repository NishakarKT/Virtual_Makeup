#!/usr/bin/env python3
"""
Start script for the Virtual Makeup API server.
"""

import uvicorn
import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def start_server():
    """Start the FastAPI server."""
    print("🚀 Starting Virtual Makeup API Server...")
    print("=" * 50)
    print()
    print("📋 Available endpoints:")
    print("   POST /offer - WebRTC video processing")
    print()
    print("🔧 Library Integration:")
    print("   ✅ VirtualMakeupProcessor - Image and media processing")
    print("   ✅ LatestFrameTrack - WebRTC frame processing")
    print()
    print("🌐 Server will be available at: http://localhost:8000")
    print("📖 API documentation at: http://localhost:8000/docs")
    print()
    
    # Start the server
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )

if __name__ == "__main__":
    start_server() 