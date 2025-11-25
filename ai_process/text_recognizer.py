"""
Text recognition using EasyOCR for license plates
"""

import cv2
import numpy as np
import easyocr
from .config import BENGALI_TO_ARABIC, OCR_CONFIDENCE, EXACT_PLATE_LENGTH

class TextRecognizer:
    def __init__(self):
        self.reader = self._initialize_ocr()
        self.base_confidence = 0.95
        self.quality_threshold = 0.9
        self.exact_plate_length = EXACT_PLATE_LENGTH
        self.ocr_confidence = OCR_CONFIDENCE
        self.bengali_digits = set('০১২৩৪৫৬৭৮৯')
        self.english_digits = set('0123456789')
        print("EasyOCR Text Recognizer initialized successfully!")
    
    def _initialize_ocr(self):
        """Initialize EasyOCR with GPU support if available"""
        print("Initializing EasyOCR...")
        try:
            reader = easyocr.Reader(['bn', 'en'], gpu=True)
            print("EasyOCR initialized on GPU")
            return reader
        except Exception as e:
            print(f"GPU OCR failed: {e}, falling back to CPU")
            reader = easyocr.Reader(['bn', 'en'], gpu=False)
            print("EasyOCR initialized on CPU")
            return reader
    
    def extract_text(self, image_crop):
        """
        Extract text from image crop using EasyOCR
        
        Args:
            image_crop: Input image crop to process
            
        Returns:
            tuple: (extracted_text, confidence)
        """
        if image_crop.size == 0:
            return "", 0.0
        
        try:
            # Convert to grayscale if needed
            if image_crop.ndim == 3:
                gray = cv2.cvtColor(image_crop, cv2.COLOR_BGR2GRAY)
            else:
                gray = image_crop
            
            # Apply basic preprocessing
            # Resize for better recognition if too small
            height, width = gray.shape
            if height < 30 or width < 90:
                scale = max(30/height, 90/width)
                new_width = int(width * scale)
                new_height = int(height * scale)
                gray = cv2.resize(gray, (new_width, new_height), interpolation=cv2.INTER_CUBIC)
            
            # Enhance contrast
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(gray)
            
            # Perform OCR
            results = self.reader.readtext(enhanced, detail=1, paragraph=False)
            
            if not results:
                return "", 0.0
            
            # Process results
            best_text = ""
            best_confidence = 0.0
            
            for bbox, text, confidence in results:
                if confidence > best_confidence:
                    # Process text to extract only digits and dashes
                    processed_text = ""
                    for char in text:
                        if char in self.bengali_digits or char in self.english_digits or char == '-':
                            processed_text += char
                    
                    if processed_text:
                        best_text = processed_text
                        best_confidence = confidence
            
            return best_text, best_confidence
            
        except Exception as e:
            print(f"❌ OCR Error: {e}")
            return "", 0.0
    
    def get_dynamic_confidence_threshold(self, plate_number):
        """Adjust confidence threshold based on plate characteristics"""
        threshold = self.base_confidence
        clean_plate = plate_number.replace('-', '')
        
        # Higher threshold for mixed digit types
        bengali_digits = set('০১২৩৪৫৬৭৮৯')
        english_digits = set('0123456789')
        
        bengali_count = sum(1 for char in clean_plate if char in bengali_digits)
        english_count = sum(1 for char in clean_plate if char in english_digits)
        
        if bengali_count > 0 and english_count > 0:
            threshold += 0.2  # Higher threshold for mixed digits
        
        # Higher threshold for suspicious patterns
        if self._has_suspicious_pattern(clean_plate):
            threshold += 0.3
        
        return threshold
    
    def is_valid_plate(self, plate_number, confidence):
        """Use dynamic thresholding"""
        if not plate_number:
            return False
        
        clean_plate = plate_number.replace('-', '')
        
        # Check length
        if len(clean_plate) != self.exact_plate_length:
            return False
        
        # Use dynamic threshold
        required_confidence = self.get_dynamic_confidence_threshold(plate_number)
        
        return confidence >= required_confidence
    
    def _has_valid_character_composition(self, plate_number):
        """Check if plate has valid character composition"""
        # Should contain only digits and optional dashes
        valid_chars = set('0123456789০১২৩৪৫৬৭৮৯-')
        return all(char in valid_chars for char in plate_number)
    
    def _has_valid_digit_pattern(self, plate_number):
        """Check if plate has valid digit patterns"""
        clean_plate = plate_number.replace('-', '')
        
        # Count Bengali vs English digits
        bengali_digits = set('০১২৩৪৫৬৭৮৯')
        english_digits = set('0123456789')
        
        bengali_count = sum(1 for char in clean_plate if char in bengali_digits)
        english_count = sum(1 for char in clean_plate if char in english_digits)
        
        # Most plates will be either all Bengali or all English, not mixed
        # Allow some mixing but not extreme cases
        if bengali_count > 0 and english_count > 0:
            # If mixed, require higher confidence
            return len(clean_plate) >= 4  # At least 4 proper digits
        
        return True
    
    def get_plate_quality_score(self, plate_number, confidence):
        """Calculate a quality score for the detected plate"""
        score = confidence  # Start with OCR confidence
        
        clean_plate = plate_number.replace('-', '')
        
        # Bonus for consistent digit types
        bengali_digits = set('০১২৩৪৫৬৭৮৯')
        english_digits = set('0123456789')
        
        bengali_count = sum(1 for char in clean_plate if char in bengali_digits)
        english_count = sum(1 for char in clean_plate if char in english_digits)
        
        if bengali_count == len(clean_plate) or english_count == len(clean_plate):
            score += 0.2  # Bonus for consistent digit types
        
        # Penalty for suspicious patterns
        if self._has_suspicious_pattern(clean_plate):
            score -= 0.3
        
        return max(0, min(1, score))  # Clamp between 0-1
    
    def _has_suspicious_pattern(self, plate_number):
        """Check for patterns that are likely false positives"""
        suspicious_patterns = [
            '000000', '111111', '222222', '333333', '444444',
            '555555', '666666', '777777', '888888', '999999',
            '123456', '654321'
        ]
        
        return plate_number in suspicious_patterns