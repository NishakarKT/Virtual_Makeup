"""
Virtual Makeup Library

A comprehensive library for virtual makeup application and facial landmark processing.
"""

from .core import VirtualMakeupProcessor, MediaStreamProcessor
from .utils import FaceLandmarks, ColorUtils

__version__ = "1.0.0"
__author__ = "Virtual Makeup Team"

__all__ = [
    "VirtualMakeupProcessor",
    "MediaStreamProcessor",
    "FaceLandmarks",
    "ColorUtils"
] 