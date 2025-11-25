"""
Real-time video processing for web dashboard
Enhanced backend with real-time streaming support
"""

import cv2
import numpy as np
import time
import os
import base64
from datetime import datetime
from collections import deque
import threading
from flask import Flask, jsonify
import json

class WebRealtimeProcessor:
    def __init__(self, model_path):
        """Initialize web-compatible real-time processor"""
        self.model_path = model_path
        self.processing = False
        self.current_frame = 0
        self.total_frames = 0
        self.current_frame_data = None
        self.detections = []
        self.processing_stats = {
            'frames_processed': 0,
            'plates_detected': 0,
            'valid_plates': 0,
            'false_positives_rejected': 0,
            'start_time': None,
            'current_fps': 0.0
        }
        self.recent_detections = deque(maxlen=20)
        
        # Import the enhanced ANPR processor
        import sys
        import os
        sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        
        from ai_process.main_processor import VideoANPRProcessor
        from ai_process.ocr_factory import OCRFactory
        
        # Initialize with regular EasyOCR
        self.processor = VideoANPRProcessor(
            model_path=model_path,
            ocr_type='easyocr'
        )
        
        print("🌐 Web Real-Time Processor initialized with Enhanced OCR")
    
    def process_video_realtime(self, video_path, output_dir='static/processed_frames'):
        """Process video with real-time frame output for web streaming"""
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video file not found: {video_path}")
        
        print(f"🎬 Starting real-time processing: {video_path}")
        
        # Create output directory
        os.makedirs(output_dir, exist_ok=True)
        
        # Open video
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video: {video_path}")
        
        # Get video properties
        self.total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        print(f"📹 Video: {width}x{height}, {fps:.1f} FPS, {self.total_frames} frames")
        
        # Initialize processing
        self.processing = True
        self.processing_stats['start_time'] = time.time()
        frame_count = 0
        
        # Processing loop
        while self.processing:
            ret, frame = cap.read()
            if not ret:
                break
            
            frame_count += 1
            self.current_frame = frame_count
            
            try:
                # Process frame with enhanced ANPR
                processed_frame, detections = self.processor.process_frame(frame)
                
                # Update statistics
                self.update_processing_stats(detections)
                
                # Save processed frame as JPEG for web display
                frame_filename = f"frame_{frame_count:06d}.jpg"
                frame_path = os.path.join(output_dir, frame_filename)
                
                # Resize frame for web display (max width 800px)
                display_width = min(800, width)
                aspect_ratio = height / width
                display_height = int(display_width * aspect_ratio)
                
                resized_frame = cv2.resize(processed_frame, (display_width, display_height))
                # Save as JPEG with 90% quality
                cv2.imwrite(frame_path, resized_frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
                
                # Update current frame data for web access
                self.current_frame_data = {
                    'frame_number': frame_count,
                    'total_frames': self.total_frames,
                    'progress_percent': (frame_count / self.total_frames) * 100,
                    'frame_filename': frame_filename,
                    'detections': detections,
                    'stats': self.processing_stats.copy(),
                    'recent_detections': list(self.recent_detections),
                    'timestamp': datetime.now().isoformat()
                }
                
                # Print progress and detections
                if frame_count % 30 == 0:  # Every 30 frames
                    progress = (frame_count / self.total_frames) * 100
                    print(f"📊 Progress: {progress:.1f}% | "
                          f"Valid plates: {self.processing_stats['valid_plates']} | "
                          f"Rejected: {self.processing_stats['false_positives_rejected']}")
                
                # Print live detections
                for detection in detections:
                    if detection['is_valid']:
                        print(f"✅ LIVE DETECTION: {detection['plate_number']} "
                              f"(Conf: {detection['ocr_confidence']:.3f})")
                
                # Small delay for real-time effect
                time.sleep(0.1)
                
            except Exception as e:
                print(f"❌ Error processing frame {frame_count}: {e}")
                continue
        
        # Cleanup
        cap.release()
        self.processing = False
        
        # Final statistics
        total_time = time.time() - self.processing_stats['start_time']
        success_rate = (self.processing_stats['valid_plates'] / 
                       max(1, self.processing_stats['plates_detected'])) * 100
        
        print(f"\n🎉 Processing completed!")
        print(f"⏱️ Total time: {total_time/60:.1f} minutes")
        print(f"📊 Valid plates: {self.processing_stats['valid_plates']}")
        print(f"🚫 False positives rejected: {self.processing_stats['false_positives_rejected']}")
        print(f"🎯 Success rate: {success_rate:.1f}%")
        
        # Update final frame data
        self.current_frame_data = {
            'frame_number': self.total_frames,
            'total_frames': self.total_frames,
            'progress_percent': 100.0,
            'frame_filename': f"frame_{self.total_frames:06d}.jpg",
            'detections': [],
            'stats': self.processing_stats.copy(),
            'recent_detections': list(self.recent_detections),
            'timestamp': datetime.now().isoformat(),
            'completed': True
        }
        
        return self.processing_stats
    
    def update_processing_stats(self, detections):
        """Update real-time processing statistics"""
        self.processing_stats['frames_processed'] += 1
        
        for detection in detections:
            self.processing_stats['plates_detected'] += 1
            
            if detection['is_valid']:
                self.processing_stats['valid_plates'] += 1
                
                # Add to recent detections
                detection_info = {
                    'plate': detection['plate_number'],
                    'confidence': detection['ocr_confidence'],
                    'frame': self.current_frame,
                    'timestamp': datetime.now().strftime("%H:%M:%S"),
                    'detection_conf': detection['detection_confidence']
                }
                
                self.recent_detections.append(detection_info)
                
            else:
                self.processing_stats['false_positives_rejected'] += 1
        
        # Calculate current FPS
        if self.processing_stats['frames_processed'] > 0:
            elapsed = time.time() - self.processing_stats['start_time']
            self.processing_stats['current_fps'] = self.processing_stats['frames_processed'] / elapsed
    
    def stop_processing(self):
        """Stop video processing"""
        self.processing = False
        print("🛑 Processing stopped")
    
    def get_current_frame_data(self):
        """Get current frame data for web display"""
        if self.current_frame_data:
            return self.current_frame_data
        return None
    
    def is_processing(self):
        """Check if processing is active"""
        return self.processing
    
    def get_progress(self):
        """Get current processing progress"""
        if self.total_frames > 0:
            return (self.current_frame / self.total_frames) * 100
        return 0.0

# Global processor instance for web use
web_processor = None

def start_video_processing(video_path):
    """Start video processing in background thread"""
    global web_processor
    
    # Stop any existing processing
    if web_processor and web_processor.is_processing():
        web_processor.stop_processing()
    
    # Create new processor
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    
    from ai_process.config import MODEL_PATH
    web_processor = WebRealtimeProcessor(MODEL_PATH)
    
    # Start processing in background thread
    thread = threading.Thread(
        target=web_processor.process_video_realtime,
        args=(video_path,),
        daemon=True
    )
    thread.start()
    
    return True

def get_processing_status():
    """Get current processing status for web API"""
    global web_processor
    
    if not web_processor:
        return {
            'processing': False,
            'progress': 0.0,
            'current_frame': 0,
            'total_frames': 0
        }
    
    return {
        'processing': web_processor.is_processing(),
        'progress': web_processor.get_progress(),
        'current_frame': web_processor.current_frame,
        'total_frames': web_processor.total_frames,
        'frame_data': web_processor.get_current_frame_data(),
        'stats': web_processor.processing_stats
    }

def get_current_frame():
    """Get current processed frame for display"""
    global web_processor
    
    if not web_processor or not web_processor.current_frame_data:
        return None
    
    frame_data = web_processor.current_frame_data
    frame_path = os.path.join('static/processed_frames', frame_data['frame_filename'])
    
    if os.path.exists(frame_path):
        with open(frame_path, 'rb') as f:
            frame_base64 = base64.b64encode(f.read()).decode()
            return {
                'image': f"data:image/jpeg;base64,{frame_base64}",
                'frame_data': frame_data
            }
    
    return None