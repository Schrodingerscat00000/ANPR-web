"""
Configuration for ANPR System
"""

import os

# Model configuration - UPDATE THIS LINE ONLY
MODEL_PATH = 'D:/BGIT/Number Plate Detection/trained model/best.pt'

# Rest of the configuration remains the same
DATABASE_PATH = 'anpr_system.db'
PROCESS_EVERY_N_FRAMES = 3
DETECTION_CONFIDENCE = 0.4
OCR_CONFIDENCE = 0.5
EXACT_PLATE_LENGTH = 6
SECRET_KEY = 'anpr-system-secret-key-2024-change-in-production'
UPLOAD_FOLDER = 'uploads'
MAX_CONTENT_LENGTH = 500 * 1024 * 1024  # 500MB max file size

# Verify model exists
def check_model_path():
    if os.path.exists(MODEL_PATH):
        print(f"✅ Model found at: {MODEL_PATH}")
        return MODEL_PATH
    else:
        print(f"❌ Model NOT found at: {MODEL_PATH}")
        return None

# Initialize model path
MODEL_PATH = check_model_path()