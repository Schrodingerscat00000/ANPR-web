"""
Configuration settings for ANPR system
"""

import os

# Model paths
MODEL_PATH = 'D:/BGIT/Number Plate Detection/trained model/best.pt'

# Detection thresholds
DETECTION_CONFIDENCE = 0.45
OCR_CONFIDENCE = 0.95
EXACT_PLATE_LENGTH = 6


# Enhanced filtering
PLATE_FILTER_MIN_OCCURRENCES = 2
PLATE_FILTER_TIME_WINDOW = 3  # seconds
QUALITY_SCORE_THRESHOLD = 0.7

# Dynamic confidence thresholds
BASE_CONFIDENCE_THRESHOLD = 0.5
MIXED_DIGITS_PENALTY = 0.2
SUSPICIOUS_PATTERN_PENALTY = 0.3

# Balanced recognition parameters to reduce false rejections
BALANCED_MODE = True
MIN_CONFIDENCE_THRESHOLD = 0.05   # Extremely low threshold - accept almost any OCR result
HIGH_CONFIDENCE_THRESHOLD = 0.7   # Threshold for high-confidence valid plates
IMAGE_QUALITY_THRESHOLD = 0.0     # No minimum quality threshold in balanced mode
SUSPICIOUS_PATTERN_STRICT = False  # Use less strict pattern detection

# Add these to your existing config.py
# PaddleOCR Configuration
PADDLE_OCR_USE_GPU = True
PADDLE_OCR_LANG = 'bn'  # PaddleOCR can handle multiple scripts
PADDLE_OCR_USE_ANGLE_CLS = True

# HuggingFace Configuration
# To fix expired token issues, you can:
# 1. Set environment variable: export HF_TOKEN=your_new_token
# 2. Or set it here directly (less secure):
HUGGINGFACE_TOKEN = "AIzaSyA4hAHBvS7f5SbFcNayftMXC56V2VBdpi0"  # Set to your token or leave as None to use system default

# OCR Selection
USE_PADDLE_OCR = False  # Set to False to use EasyOCR instead
USE_ENHANCED_OCR = False  # Set to False to use regular EasyOCR

# Video processing
PROCESS_EVERY_N_FRAMES = 3
FRAME_SKIP = 3

# Tracking settings
MIN_TIME_BETWEEN_DETECTIONS = 60  # 1 minutes in seconds

# Database
DATABASE_PATH = 'anpr_system.db'

# Image processing
IMAGE_ENHANCE_SCALE = 2.0
IMAGE_BLUR_KERNEL = 3

# Bengali digit mapping
BENGALI_TO_ARABIC = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")

# Snapshot settings
SNAPSHOT_DIRECTORY = 'snapshots'
SNAPSHOT_QUALITY = 90  # JPEG quality (1-100)
SNAPSHOT_FORMAT = 'jpg'

def validate_config():
    """Validate configuration settings"""
    if not os.path.exists(MODEL_PATH):
        raise FileNotFoundError(f"Model file not found: {MODEL_PATH}")
    
    # Create snapshots directory if it doesn't exist
    os.makedirs(SNAPSHOT_DIRECTORY, exist_ok=True)
    
    print("✅ Configuration validated successfully")
    return True