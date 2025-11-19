"""
License plate detection using YOLO
"""

import cv2
import numpy as np
from ultralytics import YOLO
from .config import MODEL_PATH, DETECTION_CONFIDENCE

class PlateDetector:
    def __init__(self, model_path):
        self.model_path = model_path
        self.model = self._load_model()
        self.detection_confidence = DETECTION_CONFIDENCE
    
    def _load_model(self):
        """Load YOLO model with GPU support if available"""
        print(f"🔍 Loading YOLO model from: {self.model_path}")
        model = YOLO(self.model_path)
        
        try:
            model.to('cuda')
            print("✅ YOLO model loaded on GPU")
        except:
            print("⚠️  GPU not available, using CPU")
        
        return model
    
    # ... rest of the methods remain the same ...
    
    def detect_plates(self, frame):
        """
        Detect license plates in a frame
        
        Args:
            frame: Input image frame
            
        Returns:
            list: List of detected plates with bounding boxes
        """
        detections = []
        
        # Run YOLO detection
        predictions = self.model(frame, imgsz=640, conf=self.detection_confidence, verbose=False)
        
        for prediction in predictions:
            if prediction.boxes:
                for box in prediction.boxes:
                    # Extract bounding box coordinates
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    confidence = float(box.conf[0].item())
                    
                    # Add padding around detection
                    height, width = frame.shape[:2]
                    padding = max(5, int(0.03 * max(height, width)))
                    
                    # Crop plate region with padding
                    plate_crop = self._crop_with_padding(frame, x1, y1, x2, y2, padding)
                    
                    if plate_crop.size == 0:
                        continue
                    
                    detection_info = {
                        'bbox': [x1, y1, x2, y2],
                        'confidence': confidence,
                        'crop': plate_crop,
                        'padding': padding
                    }
                    detections.append(detection_info)
        
        return detections
    
    def _crop_with_padding(self, frame, x1, y1, x2, y2, padding):
        """Crop plate region with padding"""
        height, width = frame.shape[:2]
        
        x1_pad = max(0, x1 - padding)
        y1_pad = max(0, y1 - padding)
        x2_pad = min(width, x2 + padding)
        y2_pad = min(height, y2 + padding)
        
        return frame[y1_pad:y2_pad, x1_pad:x2_pad]
    
    def draw_detections(self, frame, detections, recognized_text=None):
        """
        Draw bounding boxes and text on frame
        
        Args:
            frame: Input frame
            detections: List of detection results
            recognized_text: Optional text to display
            
        Returns:
            numpy.ndarray: Annotated frame
        """
        annotated_frame = frame.copy()
        
        for detection in detections:
            x1, y1, x2, y2 = detection['bbox']
            confidence = detection['confidence']
            
            # Determine color based on whether text was recognized
            color = (0, 255, 0) if recognized_text else (0, 0, 255)
            
            # Draw bounding box
            cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), color, 2)
            
            # Prepare label
            if recognized_text:
                label = f"{recognized_text} ({confidence:.2f})"
            else:
                label = f"Plate ({confidence:.2f})"
            
            # Draw label background
            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]
            cv2.rectangle(annotated_frame, 
                         (x1, y1 - label_size[1] - 10), 
                         (x1 + label_size[0] + 10, y1), 
                         color, -1)
            
            # Draw label text
            cv2.putText(annotated_frame, label, 
                       (x1 + 5, y1 - 5), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        return annotated_frame