"""
Main video processor that orchestrates all components
"""

import os
import cv2
import time
from datetime import datetime
from .plate_filter import PlateFilter
from .plate_detector import PlateDetector
from .text_recognizer import TextRecognizer
from .plate_tracker import PlateTracker
from .database import ANPRDatabase
from .ocr_factory import OCRFactory
from .config import PROCESS_EVERY_N_FRAMES, validate_config

class VideoANPRProcessor:
    def __init__(self, model_path=None, db_path='anpr_system.db', ocr_type=None):
        validate_config()
        
        # Initialize components
        self.plate_detector = PlateDetector(model_path)
        self.text_recognizer = TextRecognizer()
        self.plate_tracker = PlateTracker()
        self.text_recognizer = OCRFactory.create_recognizer(ocr_type)  # Use factory
        self.database_manager = ANPRDatabase(db_path)
        self.plate_filter = PlateFilter(min_occurrences=2, time_window=3)  # New filter
        
        # Processing state
        self.processing = False
        self.current_frame = 0
        self.total_frames = 0
        self.current_frame_image = None  # Store current frame for snapshot capture
        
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
        Process a single video frame with enhanced filtering
        """
        self.current_frame_image = frame.copy()  # Store current frame for snapshot capture
        detections = []
        current_time = datetime.now()
        
        # Step 1: Detect plates in frame
        plate_detections = self.plate_detector.detect_plates(frame)
        
        for detection in plate_detections:
            # Step 2: Extract text from detected plate
            plate_text, ocr_confidence = self.text_recognizer.extract_text(detection['crop'])
            
            # Step 3: Validate plate with enhanced checks
            is_valid = self.text_recognizer.is_valid_plate(plate_text, ocr_confidence)
            
            if is_valid:
                # Step 4: Calculate quality score
                quality_score = self.text_recognizer.get_plate_quality_score(plate_text, ocr_confidence)
                
                # Step 5: Apply temporal filtering
                should_accept = self.plate_filter.should_accept_plate(
                    plate_text, ocr_confidence, current_time
                )
                
                # Step 6: Only process high-quality or frequently detected plates
                if should_accept or quality_score > 0.95:
                    self._handle_valid_plate(plate_text, ocr_confidence, self.current_frame_image)
                    print(f"✅ ACCEPTED: {plate_text} (Quality: {quality_score:.2f})")
                else:
                    frequency = self.plate_filter.get_plate_frequency(plate_text)
                    print(f"⏳ PENDING: {plate_text} seen {frequency} times (Quality: {quality_score:.2f})")
            
            # Store detection info for visualization
            detection_info = {
                'bbox': detection['bbox'],
                'plate_number': plate_text,
                'detection_confidence': detection['confidence'],
                'ocr_confidence': ocr_confidence,
                'is_valid': is_valid,
                'quality_score': quality_score if is_valid else 0
            }
            detections.append(detection_info)
        
        # Draw detections on frame
        recognized_text = None
        if detections and detections[0]['is_valid']:
            recognized_text = detections[0]['plate_number']
        
        processed_frame = self.plate_detector.draw_detections(
            frame, plate_detections, recognized_text=recognized_text
        )
        
        return processed_frame, detections
    
    def _handle_valid_plate(self, plate_number, confidence, frame=None):
        """Handle valid plate detection with tracking and logging"""
        current_time = datetime.now()
        
        # Capture vehicle snapshot if frame is available
        snapshot_path = None
        if frame is not None:
            snapshot_path = self.capture_vehicle_snapshot(frame, plate_number, confidence)
        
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
                status=detection_info['status'], source='video', image_path=snapshot_path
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
    
    def capture_vehicle_snapshot(self, frame, plate_number, confidence):
        """Capture and save vehicle snapshot"""
        try:
            from .config import SNAPSHOT_DIRECTORY, SNAPSHOT_QUALITY, SNAPSHOT_FORMAT
            
            # Create snapshots directory if it doesn't exist
            os.makedirs(SNAPSHOT_DIRECTORY, exist_ok=True)
            
            # Generate filename with timestamp
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{plate_number}_{timestamp}_conf{confidence:.2f}.{SNAPSHOT_FORMAT}"
            filepath = os.path.join(SNAPSHOT_DIRECTORY, filename)
            
            # Save snapshot with high quality
            cv2.imwrite(filepath, frame, [cv2.IMWRITE_JPEG_QUALITY, SNAPSHOT_QUALITY])
            
            print(f"📸 Snapshot saved: {filepath}")
            return filepath
            
        except Exception as e:
            print(f"❌ Failed to capture snapshot: {e}")
            return None
    
    def stop_processing(self):
        """Stop video processing"""
        self.processing = False
        print("🛑 Processing stopped by user")