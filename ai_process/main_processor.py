"""
Main video processor that orchestrates all components
"""

import os
import cv2
import time
from datetime import datetime

from .plate_detector import PlateDetector
from .text_recognizer import TextRecognizer
from .plate_tracker import PlateTracker
from .database import ANPRDatabase
from .config import PROCESS_EVERY_N_FRAMES, validate_config

class VideoANPRProcessor:
    def __init__(self, model_path=None, db_path='anpr_system.db'):
        """Initialize all ANPR components"""
        # Validate model path if provided, otherwise use config
        if model_path is None:
            from .config import MODEL_PATH, validate_config
            validate_config()
            model_path = MODEL_PATH
        else:
            # Validate the provided model path
            if not os.path.exists(model_path):
                raise FileNotFoundError(f"Model file not found: {model_path}")
        
        print(f"🔍 Loading YOLO model from: {model_path}")
        
        # Initialize components
        self.plate_detector = PlateDetector(model_path)  # Pass model_path to detector
        self.text_recognizer = TextRecognizer()
        self.plate_tracker = PlateTracker()
        self.database_manager = ANPRDatabase(db_path)  # Use your ANPRDatabase
        
        # Processing state
        self.processing = False
        self.current_frame = 0
        self.total_frames = 0
        
        print("🎯 ANPR System initialized successfully!")
    
    def process_video(self, video_path, output_path=None, process_every_n=PROCESS_EVERY_N_FRAMES):
        """
        Process video file for license plate detection
        
        Args:
            video_path: Path to input video file
            output_path: Optional path for output video
            process_every_n: Process every Nth frame
            
        Returns:
            int: Number of unique plates detected
        """
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video file not found: {video_path}")
        
        print(f"🎥 Processing video: {video_path}")
        
        # Open video
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Error opening video file: {video_path}")
        
        # Get video properties
        fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        print(f"📹 Video Info: {width}x{height}, {fps:.2f} FPS, {self.total_frames} frames")
        print(f"⚡ Processing: Every {process_every_n} frame(s)")
        
        # Setup output video
        out = self._setup_output_video(output_path, fps, width, height) if output_path else None
        
        # Start processing
        self.processing = True
        self.current_frame = 0
        start_time = time.time()
        plates_detected = 0
        
        while self.processing:
            ret, frame = cap.read()
            if not ret:
                break
            
            self.current_frame += 1
            
            # Skip frames based on processing setting
            if self.current_frame % process_every_n != 0:
                if out:
                    out.write(frame)
                continue
            
            # Process frame
            processed_frame, frame_detections = self.process_frame(frame)
            plates_detected += len([d for d in frame_detections if d['is_valid']])
            
            # Write output frame
            if out:
                out.write(processed_frame)
            
            # Progress update
            self._print_progress(start_time, plates_detected)
        
        # Cleanup
        self._cleanup(cap, out)
        
        # Final statistics
        self._print_final_stats(start_time)
        
        return len(self.plate_tracker.detected_plates)
    
    def process_frame(self, frame):
        """
        Process a single video frame
        
        Args:
            frame: Input video frame
            
        Returns:
            tuple: (processed_frame, detections_list)
        """
        detections = []
        
        # Step 1: Detect plates in frame
        plate_detections = self.plate_detector.detect_plates(frame)
        
        for detection in plate_detections:
            # Step 2: Extract text from detected plate
            plate_text, ocr_confidence = self.text_recognizer.extract_text(detection['crop'])
            
            # Step 3: Validate plate
            is_valid = self.text_recognizer.is_valid_plate(plate_text, ocr_confidence)
            
            # Step 4: Track and log valid plates
            if is_valid:
                self._handle_valid_plate(plate_text, ocr_confidence)
            
            # Store detection info
            detection_info = {
                'bbox': detection['bbox'],
                'plate_number': plate_text,
                'detection_confidence': detection['confidence'],
                'ocr_confidence': ocr_confidence,
                'is_valid': is_valid
            }
            detections.append(detection_info)
        
        # Step 5: Draw detections on frame
        processed_frame = self.plate_detector.draw_detections(
            frame, plate_detections, 
            recognized_text=plate_text if detections and detections[0]['is_valid'] else None
        )
        
        return processed_frame, detections
    
    def _handle_valid_plate(self, plate_number, confidence):
        """Handle valid plate detection with tracking and logging"""
        current_time = datetime.now()
        
        should_log, is_new_session = self.plate_tracker.should_log_detection(
            plate_number, current_time
        )
        
        if should_log:
            # For returning cars, update OUT time of previous session
            if not is_new_session and plate_number in self.plate_tracker.detected_plates:
                self.database_manager.update_plate_out_time(plate_number, current_time)
            
            # Log new detection - use add_plate_detection instead of log_plate_detection
            detection_info = self.plate_tracker.get_detection_info(plate_number, is_new_session)
            self.database_manager.add_plate_detection(
                plate_number, confidence, current_time,
                status=detection_info['status'], source='video'
            )
            
            print(detection_info['message'] + f" (Confidence: {confidence:.3f})")
    
    def _setup_output_video(self, output_path, fps, width, height):
        """Setup output video writer"""
        fourcc = cv2.VideoWriter_fourcc(*'XVID')
        return cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    def _print_progress(self, start_time, plates_detected):
        """Print processing progress"""
        if self.current_frame % 100 == 0:
            elapsed = time.time() - start_time
            progress = (self.current_frame / self.total_frames) * 100
            print(f"📊 Progress: {progress:.1f}% ({self.current_frame}/{self.total_frames}) | "
                  f"Plates: {plates_detected} | "
                  f"Elapsed: {elapsed/60:.1f}m")
    
    def _print_final_stats(self, start_time):
        """Print final processing statistics"""
        processing_time = time.time() - start_time
        stats = self.plate_tracker.get_stats()
        
        print(f"\n✅ Video processing completed!")
        print(f"⏱️  Total time: {processing_time/60:.1f} minutes")
        print(f"🎯 Frames processed: {self.current_frame}")
        print(f"🚗 Unique plates detected: {stats['unique_plates']}")
    
    def _cleanup(self, cap, out):
        """Cleanup resources"""
        cap.release()
        if out:
            out.release()
        cv2.destroyAllWindows()
    
    def stop_processing(self):
        """Stop video processing"""
        self.processing = False
        print("🛑 Processing stopped by user")