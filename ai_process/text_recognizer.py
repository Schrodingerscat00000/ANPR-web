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
        self.ocr_confidence = OCR_CONFIDENCE
        self.exact_plate_length = EXACT_PLATE_LENGTH
    
    def _initialize_ocr(self):
        """Initialize EasyOCR with GPU support if available"""
        print("📖 Initializing EasyOCR...")
        try:
            reader = easyocr.Reader(['bn', 'en'], gpu=True)
            print("✅ EasyOCR initialized on GPU")
            return reader
        except Exception as e:
            print(f"❌ GPU OCR failed: {e}, falling back to CPU")
            reader = easyocr.Reader(['bn', 'en'], gpu=False)
            print("✅ EasyOCR initialized on CPU")
            return reader
    
    def preprocess_image(self, image_crop):
        """
        Preprocess image for better OCR results
        
        Args:
            image_crop: Cropped plate image
            
        Returns:
            numpy.ndarray: Preprocessed grayscale image
        """
        if image_crop.ndim == 3:
            gray = cv2.cvtColor(image_crop, cv2.COLOR_BGR2GRAY)
        else:
            gray = image_crop
        
        # Enhance image
        gray = cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
        gray = cv2.medianBlur(gray, 3)
        
        return gray
    
    def extract_text(self, image_crop):
        """
        Extract text from license plate image
        
        Args:
            image_crop: Cropped plate image
            
        Returns:
            tuple: (extracted_text, confidence_score)
        """
        if image_crop.size == 0:
            return "", 0.0
        
        try:
            # Preprocess image
            processed_image = self.preprocess_image(image_crop)
            
            # Perform OCR
            ocr_results = self.reader.readtext(processed_image, detail=1, paragraph=False)
            
            if not ocr_results:
                return "", 0.0
            
            # Extract and process text
            extracted_text = self._process_ocr_results(ocr_results)
            
            # Calculate average confidence
            confidences = [float(result[2]) for result in ocr_results if result[2] is not None]
            avg_confidence = np.mean(confidences) if confidences else 0.0
            
            return extracted_text, avg_confidence
            
        except Exception as e:
            print(f"❌ OCR Error: {e}")
            return "", 0.0
    
    def _process_ocr_results(self, ocr_results):
        """Process OCR results to extract license plate number"""
        all_text = "".join([str(result[1]) for result in ocr_results])
        
        # Extract numbers and dashes
        bengali_digits = set('০১২৩৪৫৬৭৮৯')
        extracted_number = ""
        
        for char in all_text:
            if char == '-':
                extracted_number += '-'
            elif char in bengali_digits:
                extracted_number += char
            elif char in '0123456789':
                extracted_number += char
        
        # Format the number
        formatted_number = self._format_plate_number(extracted_number)
        
        # Normalize Bengali digits to Arabic numerals
        final_number = formatted_number.translate(BENGALI_TO_ARABIC)
        
        return final_number
    
    def _format_plate_number(self, plate_number):
        """Format plate number to standard format"""
        digits_only = plate_number.replace('-', '')
        
        if len(digits_only) == 6:
            return digits_only[:2] + '-' + digits_only[2:]
        
        return plate_number
    
    def is_valid_plate(self, plate_number, confidence):
        """Validate if detected plate meets criteria"""
        if not plate_number:
            return False
        
        clean_plate = plate_number.replace('-', '')
        
        return (len(clean_plate) == self.exact_plate_length and 
                confidence >= self.ocr_confidence)