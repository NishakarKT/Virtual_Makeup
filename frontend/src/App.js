import React, { useRef, useEffect, useState } from "react";

const VirtualMakeupApp = () => {
  // Local and offscreen refs
  const videoRef = useRef(null);
  const canvasRef = useRef(null);

  // Two remote video refs & connection refs (for cyclic connections)
  const remoteVideoRef1 = useRef(null); // Slot A
  const remoteVideoRef2 = useRef(null); // Slot B
  const pcRef1 = useRef(null);
  const pcRef2 = useRef(null);

  // State
  const [isCameraOn, setIsCameraOn] = useState(false);
  // activeRemote: 1 means slot A is visible; 2 means slot B is visible.
  const [activeRemote, setActiveRemote] = useState(1);

  // Default makeup parameters (used by backend)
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

  // Refs to always hold the latest makeup settings.
  const makeupRef = useRef(selectedMakeup);
  const intensityRef = useRef(blendIntensity);
  useEffect(() => {
    makeupRef.current = selectedMakeup;
  }, [selectedMakeup]);
  useEffect(() => {
    intensityRef.current = blendIntensity;
  }, [blendIntensity]);

  // Updated initWebRTC: when a new data channel opens, send the current makeup parameters from refs.
  const initWebRTC = (stream, remoteRef, pcRef) => {
    const pc = new RTCPeerConnection({
      iceServers: [{ urls: "stun:stun.l.google.com:19302" }]
    });
    pcRef.current = pc;

    // Add local stream to peer connection
    stream.getTracks().forEach((track) => {
      pc.addTrack(track, stream);
    });

    // Create data channel for makeup parameters
    const dc = pc.createDataChannel("makeup");
    pc.dataChannel = dc;

    dc.onopen = () => {
      console.log("Data channel open for", remoteRef === remoteVideoRef1 ? "Slot A" : "Slot B");
      const sendCurrent = () => {
        try {
          if (dc.readyState === "open") {
            const makeupData = { selectedMakeup: makeupRef.current, blendIntensity: intensityRef.current };
            dc.send(JSON.stringify(makeupData));
            console.log("🎨 Makeup update sent:", makeupData);
            console.log("📊 Data channel state:", pc.dataChannel.readyState);
          }
        } catch (error) {
          console.warn("❌ Failed to send makeup update:", error);
        }
      };
      sendCurrent();
      setTimeout(sendCurrent, 500);
      setTimeout(sendCurrent, 1000);
    };
    dc.onerror = (error) => {
      console.error("Data channel error:", error);
    };

    // Set up connection state monitoring
    pc.onicegatheringstatechange = () => {
      console.log("ICE gathering state:", pc.iceGatheringState);
    };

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
            makeup: { selectedMakeup: makeupRef.current, blendIntensity: intensityRef.current }
          })
        })
      )
      .then((res) => res.json())
      .then((answer) => pc.setRemoteDescription(answer))
      .catch((err) => {
        console.error("WebRTC error:", err);
      });
  };

  // When makeup settings change, update both connections.
  useEffect(() => {
    const sendUpdate = (pc) => {
      if (pc && pc.dataChannel && pc.dataChannel.readyState === "open") {
        pc.dataChannel.send(JSON.stringify({ selectedMakeup: makeupRef.current, blendIntensity: intensityRef.current }));
      }
    };
    sendUpdate(pcRef1.current);
    sendUpdate(pcRef2.current);
  }, [selectedMakeup, blendIntensity]);

  // runCycle schedules reinitialization and swapping between slots.
  const runCycle = (stream, currentActive) => {
    if (currentActive === 1) {
      // Slot A is active; schedule reinit for slot B at T+10 sec.
      const prepareB = setTimeout(() => {
        if (pcRef2.current) {
          pcRef2.current.close();
          pcRef2.current = null;
        }
        initWebRTC(stream, remoteVideoRef2, pcRef2);
      }, 10000);
      // At T+15 sec, swap to slot B and close slot A.
      const swapToB = setTimeout(() => {
        // Capture fallback from slot A
        const fallback = captureFallbackFrame(remoteVideoRef1.current);
        if (remoteVideoRef2.current) {
          // Set fallback as poster (or use an overlay image)
          remoteVideoRef2.current.poster = fallback;
        }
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
    } else {
      // Slot B is active; schedule reinit for slot A at T+10 sec.
      const prepareA = setTimeout(() => {
        if (pcRef1.current) {
          pcRef1.current.close();
          pcRef1.current = null;
        }
        initWebRTC(stream, remoteVideoRef1, pcRef1);
      }, 10000);
      const swapToA = setTimeout(() => {
        const fallback = captureFallbackFrame(remoteVideoRef2.current);
        if (remoteVideoRef1.current) {
          remoteVideoRef1.current.poster = fallback;
        }
        setActiveRemote(1);
        if (pcRef2.current) {
          pcRef2.current.close();
          pcRef2.current = null;
        }
        runCycle(stream, 1);
      }, 15000);
      return () => {
        clearTimeout(prepareA);
        clearTimeout(swapToA);
      };
    }
  };

  // Start camera and initialize WebRTC connections.
  useEffect(() => {
    if (isCameraOn) {
      navigator.mediaDevices
        .getUserMedia({
          video: {
            width: { ideal: 1280, min: 640 },
            height: { ideal: 720, min: 480 },
            frameRate: { ideal: 30, min: 15 },
            facingMode: "user"
          }
        })
        .then((stream) => {
          if (videoRef.current) videoRef.current.srcObject = stream;
          initWebRTC(stream, remoteVideoRef1, pcRef1);
          setActiveRemote(1);
          // Start the cycle after a delay.
          setTimeout(() => {
            runCycle(stream, 1);
          }, 5000);
        })
        .catch((err) => console.error("Error accessing camera:", err));
    }
    return () => {
      if (pcRef1.current) {
        pcRef1.current.close();
        pcRef1.current = null;
      }
      if (pcRef2.current) {
        pcRef2.current.close();
        pcRef2.current = null;
      }
    };
  }, [isCameraOn]);

  // Capture frame from the active remote video.
  useEffect(() => {
    const captureInterval = setInterval(() => {
      try {
        const activeVideo = activeRemote === 1 ? remoteVideoRef1.current : remoteVideoRef2.current;
        const canvas = canvasRef.current;
        if (activeVideo && canvas && activeVideo.readyState === 4) {
          if (activeVideo.videoWidth > 0 && activeVideo.videoHeight > 0) {
            canvas.width = activeVideo.videoWidth;
            canvas.height = activeVideo.videoHeight;
            const ctx = canvas.getContext("2d");
            ctx.drawImage(activeVideo, 0, 0, canvas.width, canvas.height);
          }
        }
      } catch (error) {
        console.warn("Frame capture error:", error);
      }
    }, 100);
    return () => clearInterval(captureInterval);
  }, [activeRemote]);

  const captureFallbackFrame = (video) => {
    if (!video || video.readyState !== 4) return null;
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext("2d");
    ctx.drawImage(video, 0, 0);
    return canvas.toDataURL("image/jpeg");
  };

  return (
    <div style={{ textAlign: "center", position: "relative" }}>
      <h1>Real-time Virtual Makeup App</h1>
      <div style={{ display: "flex", width: "100%" }}>
        {/* Local video container */}
        <div style={{ width: "50%" }}>
          <video
            ref={videoRef}
            autoPlay
            playsInline
            style={{ width: "100%", height: "auto" }}
            hidden={!isCameraOn}
          />
        </div>

        {/* Remote videos container */}
        <div style={{ width: "50%", position: "relative" }}>
          <video
            ref={remoteVideoRef1}
            autoPlay
            playsInline
            style={{
              width: "100%",
              height: "auto",
              position: "absolute",
              top: 0,
              left: 0,
              zIndex: activeRemote === 1 ? 2 : 1,
              display: isCameraOn ? "block" : "none"
            }}
          />
          <video
            ref={remoteVideoRef2}
            autoPlay
            playsInline
            style={{
              width: "100%",
              height: "auto",
              position: "absolute",
              top: 0,
              left: 0,
              zIndex: activeRemote === 2 ? 2 : 1,
              display: isCameraOn ? "block" : "none"
            }}
          />
        </div>
      </div>
      <div style={{ margin: "10px" }}>
        <button onClick={() => setIsCameraOn((prev) => !prev)}>
          {isCameraOn ? "Turn Off Camera" : "Turn On Camera"}
        </button>
      </div>
      <canvas ref={canvasRef} style={{ display: "none" }} />
    </div>
  );
};

export default VirtualMakeupApp;
