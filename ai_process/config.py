"""
Configuration settings for ANPR system
"""

import os

# Model paths
MODEL_PATH = 'D:/BGIT/Number Plate Detection/trained model/best.pt'

# Detection thresholds
DETECTION_CONFIDENCE = 0.4
OCR_CONFIDENCE = 0.5
EXACT_PLATE_LENGTH = 6

# Video processing
PROCESS_EVERY_N_FRAMES = 3
FRAME_SKIP = 3

# Tracking settings
MIN_TIME_BETWEEN_DETECTIONS = 600  # 10 minutes in seconds

# Database
DATABASE_PATH = 'anpr_system.db'

# Image processing
IMAGE_ENHANCE_SCALE = 2.0
IMAGE_BLUR_KERNEL = 3

# Bengali digit mapping
BENGALI_TO_ARABIC = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")

def validate_config():
    """Validate configuration settings"""
    if not os.path.exists(MODEL_PATH):
        raise FileNotFoundError(f"Model file not found: {MODEL_PATH}")
    
    print("✅ Configuration validated successfully")
    return True