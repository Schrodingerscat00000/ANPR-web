"""
Setup script to initialize directories for real-time video processing
"""

import os

def setup_directories():
    """Create necessary directories for real-time video processing"""
    
    directories = [
        'static/processed_frames',
        'uploads',
        'temp'
    ]
    
    print("🔧 Setting up directories for real-time video processing...")
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"✅ Created: {directory}/")
    
    print("🎯 Directory setup completed!")
    
    # Create a README file in processed_frames
    readme_path = 'static/processed_frames/README.txt'
    with open(readme_path, 'w') as f:
        f.write("""
Real-Time Video Processing Output
================================

This directory contains processed video frames for web display.

Files are automatically created and cleaned up by the real-time video processor.
""")
    
    print(f"✅ Created: {readme_path}")

if __name__ == "__main__":
    setup_directories()