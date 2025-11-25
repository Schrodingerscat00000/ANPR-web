import os
import cv2
import numpy as np
from ultralytics import YOLO
import easyocr
import time
from datetime import datetime, timedelta
from .database import ANPRDatabase

class VideoANPRProcessor:
    def __init__(self, model_path=None, db_path='anpr_system.db'):
        """
        Initialize video ANPR processor with flexible model path
        """
        # Set default model path if not provided
        if model_path is None:
            # Try to find the model in common locations
            possible_paths = [
                "D:/BGIT/Number Plate Detection/trained model/best.pt"
            ]
            
            for path in possible_paths:
                if os.path.exists(path):
                    model_path = path
                    break
            
            if model_path is None:
                raise FileNotFoundError("Could not find model file. Please specify model_path.")
        
        print(f"Loading YOLO model from: {model_path}")
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Model file not found: {model_path}")
        
        # Initialize YOLO with GPU if available
        self.model = YOLO(model_path)
        try:
            self.model.to('cuda')
            print("✅ YOLO model loaded on GPU successfully!")
        except:
            print("⚠️  GPU not available, using CPU")
        
        print("Initializing EasyOCR...")
        try:
            self.reader = easyocr.Reader(['bn', 'en'], gpu=True)
            print("✅ EasyOCR initialized successfully!")
        except Exception as e:
            print(f"❌ EasyOCR initialization failed: {e}")
            # Fallback to CPU
            self.reader = easyocr.Reader(['bn', 'en'], gpu=False)
            print("✅ EasyOCR initialized on CPU")
        
        # Bengali digit translation
        self._BN2AR = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
        
        # Database
        self.db = ANPRDatabase(db_path)
        
        # Detection settings
        self.detection_confidence = 0.4
        self.ocr_confidence = 0.5
        self.exact_plate_length = 6
        
        # Tracking
        self.detected_plates = {}
        self.processing = False
        self.current_frame = 0
        self.total_frames = 0
        
        print("Video ANPR Processor initialized successfully!")
    
    # ... [rest of the methods remain the same] ...
    
    def normalize_bengali_digits(self, text):
        """Convert Bengali digits to Arabic numerals"""
        if not text: return ""
        return text.translate(self._BN2AR)
    
    def is_valid_plate(self, plate_number, ocr_confidence):
        """Check if plate has exactly 6 digits"""
        if not plate_number: return False
        clean_plate = plate_number.replace('-', '')
        return (len(clean_plate) == self.exact_plate_length and 
                ocr_confidence >= self.ocr_confidence)
    
    def extract_license_text(self, image_crop):
        """Extract text from license plate crop"""
        try:
            if image_crop.size == 0: return "", 0.0
            
            if image_crop.ndim == 3:
                gray = cv2.cvtColor(image_crop, cv2.COLOR_BGR2GRAY)
            else:
                gray = image_crop
            
            # Enhance image for better OCR
            gray = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
            gray = cv2.medianBlur(gray, 3)
            
            # OCR
            ocr_results = self.reader.readtext(gray, detail=1, paragraph=False)
            if not ocr_results: return "", 0.0
            
            # Process text
            all_text = "".join([str(result[1]) for result in ocr_results])
            bengali_digits = set('০১২৩৪৫৬৭৮৯')
            extracted_number = ""
            
            for char in all_text:
                if char == '-': extracted_number += '-'
                elif char in bengali_digits: extracted_number += char
                elif char in '0123456789': extracted_number += char
            
            # Format number
            digits_only = extracted_number.replace('-', '')
            if len(digits_only) == 6:
                extracted_number = digits_only[:2] + '-' + digits_only[2:]
            
            # Calculate confidence
            confidences = [float(result[2]) for result in ocr_results if result[2]]
            avg_confidence = np.mean(confidences) if confidences else 0.0
            
            final_number = self.normalize_bengali_digits(extracted_number)
            return final_number, avg_confidence
            
        except Exception as e:
            print(f"OCR Error: {e}")
            return "", 0.0
    
    def log_plate_detection(self, plate_number, confidence):
        """Log plate detection with IN/OUT timing logic"""
        current_time = datetime.now()
        
        # Check if this plate was recently detected
        if plate_number in self.detected_plates:
            last_detection = self.detected_plates[plate_number]
            time_diff = (current_time - last_detection['last_seen']).total_seconds()
            
            # If less than 10 minutes since last detection, update last seen time
            if time_diff < 600:  # 10 minutes in seconds
                self.detected_plates[plate_number]['last_seen'] = current_time
                return False
            
            # If more than 10 minutes, log as OUT time for previous session and new IN time
            else:
                # Update OUT time for previous session
                self.db.update_plate_out_time(plate_number, current_time)
                
                # Log new IN time
                self.db.add_plate_detection(
                    plate_number, confidence, current_time, 
                    status='IN', source='video'
                )
                
                self.detected_plates[plate_number] = {
                    'last_seen': current_time,
                    'in_time': current_time
                }
                
                print(f"✅ CAR RETURNED: {plate_number}")
                return True
        
        # New plate detection - log IN time
        else:
            self.db.add_plate_detection(
                plate_number, confidence, current_time,
                status='IN', source='video'
            )
            
            self.detected_plates[plate_number] = {
                'last_seen': current_time,
                'in_time': current_time
            }
            
            print(f"✅ NEW CAR DETECTED: {plate_number} (Confidence: {confidence:.3f})")
            return True
    
    def process_video(self, video_path, output_path=None, process_every_n=3):
        """
        Process video file for license plate detection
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
        
        # Setup output video if specified
        if output_path:
            fourcc = cv2.VideoWriter_fourcc(*'XVID')
            out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        else:
            out = None
        
        self.processing = True
        self.current_frame = 0
        start_time = time.time()
        plates_detected = 0
        
        while self.processing:
            ret, frame = cap.read()
            if not ret:
                break
            
            self.current_frame += 1
            
            # Skip frames based on process_every_n setting
            if self.current_frame % process_every_n != 0:
                if out:
                    out.write(frame)
                continue
            
            # Process frame
            processed_frame, detections = self.process_frame(frame)
            plates_detected += len([d for d in detections if d['is_valid']])
            
            # Write output frame
            if out:
                out.write(processed_frame)
            
            # Progress update every 100 frames
            if self.current_frame % 100 == 0:
                elapsed = time.time() - start_time
                progress = (self.current_frame / self.total_frames) * 100
                print(f"📊 Progress: {progress:.1f}% ({self.current_frame}/{self.total_frames}) | "
                      f"Plates detected: {plates_detected} | "
                      f"Elapsed: {elapsed/60:.1f}m")
        
        # Cleanup
        cap.release()
        if out:
            out.release()
        
        # Final statistics
        processing_time = time.time() - start_time
        print(f"\n✅ Video processing completed!")
        print(f"⏱️  Total time: {processing_time/60:.1f} minutes")
        print(f"🎯 Frames processed: {self.current_frame}")
        print(f"🚗 Unique plates detected: {len(self.detected_plates)}")
        
        return len(self.detected_plates)
    
    def process_frame(self, frame):
        """Process single frame for license plates"""
        detections = []
        predictions = self.model(frame, imgsz=640, conf=self.detection_confidence, verbose=False)
        
        for prediction in predictions:
            if prediction.boxes:
                for box in prediction.boxes:
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    detection_confidence = float(box.conf[0].item())
                    
                    # Crop plate region
                    height, width = frame.shape[:2]
                    padding = max(5, int(0.03 * max(height, width)))
                    plate_crop = frame[
                        max(0, y1-padding):min(height, y2+padding),
                        max(0, x1-padding):min(width, x2+padding)
                    ]
                    
                    if plate_crop.size == 0: continue
                    
                    # Extract text
                    # Handle both 2-value and 3-value return from OCR
                    ocr_result = self.extract_license_text(plate_crop)
                    if len(ocr_result) == 3:
                        license_number, ocr_confidence, _ = ocr_result  # Unpack 3rd value (details) but ignore it
                    else:
                        license_number, ocr_confidence = ocr_result  # Standard 2-value result
                    is_valid = self.is_valid_plate(license_number, ocr_confidence)
                    
                    # Log valid detections
                    if is_valid:
                        self.log_plate_detection(license_number, ocr_confidence)
                    
                    detections.append({
                        'bbox': [x1, y1, x2, y2],
                        'plate_number': license_number,
                        'detection_confidence': detection_confidence,
                        'ocr_confidence': ocr_confidence,
                        'is_valid': is_valid
                    })
        
        return frame, detections
    
    def stop_processing(self):
        """Stop video processing"""
        self.processing = False