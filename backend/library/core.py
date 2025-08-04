"""
Core virtual makeup processing functionality.
"""

import numpy as np
import cv2
from PIL import Image
from typing import Union, Dict, Any
from .utils import FaceLandmarks, ColorUtils


class VirtualMakeupProcessor:
    """Main class for processing virtual makeup on images and media streams."""
    
    def __init__(self):
        """Initialize the virtual makeup processor."""
        self.face_landmarks = FaceLandmarks()
        self.color_utils = ColorUtils()
    
    def process_frame(self, img, makeup_params, intensity):
        """Process a single frame with virtual makeup - optimized for frame rate."""
        try:
            # Quick face detection check
            landmarks = self.face_landmarks.read_landmarks(img)
            if not landmarks or len(landmarks) == 0:
                # No face detected, return original image but don't fail
                print("No face detected in frame")
                return img
            else:
                print(f"Face detected with {len(landmarks)} landmarks")
        except Exception as e:
            # Face detection failed, return original image but don't fail
            print(f"Face detection error: {e}")
            return img
        
        try:
            # Optimized makeup application
            face_elements = [
                "FOUNDATION", "LIP_LOWER", "LIP_UPPER", "EYEBROW_LEFT", 
                "EYEBROW_RIGHT", "EYELINER_LEFT", "EYELINER_RIGHT", 
                "EYESHADOW_LEFT", "EYESHADOW_RIGHT", "BLUSH_LEFT", "BLUSH_RIGHT"
            ]
            
            # Pre-compute colors to avoid repeated conversions
            colors = [
                self.color_utils.hex_to_bgr(makeup_params.get(element, "#000000")) 
                for element in face_elements
            ]
            
            # Pre-compute connections
            connections = [
                self.face_landmarks.FACE_POINTS["FACE"] if element == "FOUNDATION" 
                else self.face_landmarks.FACE_POINTS[element] 
                for element in face_elements
            ]
            
            # Create mask efficiently
            mask = np.zeros_like(img)
            mask = self.face_landmarks.add_mask(
                mask, idx_to_coordinates=landmarks, 
                face_connections=connections, colors=colors
            )
            
            # Efficient blending
            processed = cv2.addWeighted(img, 1.0, mask, intensity, 1)
            print(f"Makeup applied with intensity {intensity}")
            print(f"Makeup params: {makeup_params}")
            return processed
            
        except Exception as e:
            # Makeup application failed, return original image but don't fail
            return img
    
    def apply_makeup(self, image: Union[np.ndarray, Image.Image], makeup_params: Dict[str, str], intensity: float = 0.2) -> np.ndarray:
        """
        Apply virtual makeup to an image.
        
        Args:
            image: Input image as numpy array (BGR format) or PIL Image
            makeup_params: Dictionary of makeup parameters with hex colors
            intensity: Blending intensity (0.0 to 1.0)
            
        Returns:
            Processed image with makeup applied as numpy array (BGR format)
        """
        # Convert PIL Image to numpy array if needed
        if isinstance(image, Image.Image):
            image = np.array(image)
            # Convert RGB to BGR if needed
            if len(image.shape) == 3 and image.shape[2] == 3:
                image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
        
        return self.process_frame(image, makeup_params, intensity)
    
    def process_media_stream(self, frame: np.ndarray, makeup_params: Dict[str, str], intensity: float = 0.2) -> np.ndarray:
        """
        Process a media stream frame with virtual makeup.
        
        Args:
            frame: Input video frame as numpy array (BGR format)
            makeup_params: Dictionary of makeup parameters with hex colors
            intensity: Blending intensity (0.0 to 1.0)
            
        Returns:
            Processed frame with makeup applied as numpy array (BGR format)
        """
        return self.process_frame(frame, makeup_params, intensity)
    
    def process_image_file(self, image_path: str, makeup_params: Dict[str, str], intensity: float = 0.2) -> np.ndarray:
        """
        Process an image file with virtual makeup.
        
        Args:
            image_path: Path to the input image file
            makeup_params: Dictionary of makeup parameters with hex colors
            intensity: Blending intensity (0.0 to 1.0)
            
        Returns:
            Processed image with makeup applied as numpy array (BGR format)
        """
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Could not load image from {image_path}")
        return self.process_frame(image, makeup_params, intensity)
    
    def process_pil_image(self, image: Image.Image, makeup_params: Dict[str, str], intensity: float = 0.2) -> np.ndarray:
        """
        Process a PIL Image with virtual makeup.
        
        Args:
            image: Input PIL Image
            makeup_params: Dictionary of makeup parameters with hex colors
            intensity: Blending intensity (0.0 to 1.0)
            
        Returns:
            Processed image with makeup applied as numpy array (BGR format)
        """
        return self.apply_makeup(image, makeup_params, intensity)
    
    def get_default_makeup_params(self):
        """Get default makeup parameters."""
        return {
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
        }


class MediaStreamProcessor:
    """Specialized class for processing media streams with virtual makeup."""
    
    def __init__(self):
        """Initialize the media stream processor."""
        self.makeup_processor = VirtualMakeupProcessor()
    
    def create_frame_processor(self, makeup_params: Dict[str, str], intensity: float = 0.2):
        """
        Create a frame processing function for media streams.
        
        Args:
            makeup_params: Dictionary of makeup parameters with hex colors
            intensity: Blending intensity (0.0 to 1.0)
            
        Returns:
            Function that processes frames with the specified makeup parameters
        """
        def process_frame(frame: np.ndarray) -> np.ndarray:
            return self.makeup_processor.process_media_stream(frame, makeup_params, intensity)
        
        return process_frame
    
    def get_default_makeup_params(self):
        """Get default makeup parameters."""
        return self.makeup_processor.get_default_makeup_params() 