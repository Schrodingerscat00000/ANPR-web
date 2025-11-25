"""
PaddleOCR implementation for Bengali license plate recognition
"""

import cv2
import numpy as np
from paddleocr import PaddleOCR
from .config import BENGALI_TO_ARABIC, OCR_CONFIDENCE, EXACT_PLATE_LENGTH

class PaddleTextRecognizer:
    def __init__(self):
        """
        Initialize PaddleOCR for Bengali and English text recognition
        """
        self.ocr_confidence = OCR_CONFIDENCE
        self.exact_plate_length = EXACT_PLATE_LENGTH
        
        print("🚀 Initializing PaddleOCR...")
        try:
            # Import config to get HuggingFace token
            from .config import HUGGINGFACE_TOKEN
            
            # Set HuggingFace token if provided
            if HUGGINGFACE_TOKEN:
                import os
                os.environ['HF_TOKEN'] = HUGGINGFACE_TOKEN
                print(f"   Using provided HuggingFace token: {HUGGINGFACE_TOKEN[:10]}...")
            else:
                print("   Using system HuggingFace token (set in HF_TOKEN environment variable)")
            
            # Most basic initialization that should work with any PaddleOCR version
            print("   Initializing with default parameters...")
            self.ocr = PaddleOCR()
            
            print("✅ PaddleOCR initialized successfully!")
            print("   - Using default settings")
                
        except Exception as e:
            print(f"❌ PaddleOCR initialization failed: {e}")
            print("💡 This might be due to PaddleOCR version compatibility issues or HuggingFace token.")
            print("💡 To fix this, try one of these solutions:")
            print("   1. pip install paddleocr==2.8.0  # Install a specific compatible version")
            print("   2. Update HuggingFace token in config.py")
            print("   3. Set environment variable: export HF_TOKEN=your_new_token")
            print("   4. Switch to EasyOCR: set USE_PADDLE_OCR = False in config.py")
            raise
    
    def preprocess_image(self, image_crop):
        """
        Preprocess image for better PaddleOCR results
        
        Args:
            image_crop: Cropped plate image
            
        Returns:
            numpy.ndarray: Preprocessed image
        """
        if image_crop.size == 0:
            return image_crop
        
        # Convert to RGB if needed (PaddleOCR expects RGB)
        if len(image_crop.shape) == 2:
            processed = cv2.cvtColor(image_crop, cv2.COLOR_GRAY2RGB)
        else:
            processed = cv2.cvtColor(image_crop, cv2.COLOR_BGR2RGB)
        
        # Enhance image quality
        processed = self._enhance_image_quality(processed)
        
        return processed
    
    def _enhance_image_quality(self, image):
        """
        Enhance image quality for better OCR performance
        """
        # Resize for better recognition
        height, width = image.shape[:2]
        if height < 50 or width < 100:
            scale = max(100/width, 50/height)
            new_width = int(width * scale)
            new_height = int(height * scale)
            image = cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_CUBIC)
        
        # Apply contrast enhancement
        lab = cv2.cvtColor(image, cv2.COLOR_RGB2LAB)
        l, a, b = cv2.split(lab)
        
        # Apply CLAHE to L channel
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        l = clahe.apply(l)
        
        lab = cv2.merge([l, a, b])
        image = cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)
        
        # Apply slight sharpening
        kernel = np.array([[-1, -1, -1],
                          [-1, 9, -1],
                          [-1, -1, -1]])
        image = cv2.filter2D(image, -1, kernel)
        
        return image
    
    def extract_text(self, image_crop):
        """
        Extract text from license plate image using PaddleOCR
        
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
            
            # Perform OCR - use correct method signature for this PaddleOCR version
            try:
                ocr_results = self.ocr.ocr(processed_image)
            except TypeError:
                # Fallback for different PaddleOCR versions
                try:
                    ocr_results = self.ocr.ocr(processed_image, cls=True)
                except:
                    # Try predict method
                    ocr_results = self.ocr.predict(processed_image)
            
            # Handle different OCR result formats
            if not ocr_results:
                return "", 0.0
            
            # Handle different result structures
            if isinstance(ocr_results[0], list):
                results_to_process = ocr_results[0]  # Standard format
            else:
                results_to_process = ocr_results  # Alternative format
            
            if not results_to_process:
                return "", 0.0
            
            # Process OCR results
            extracted_text, confidence = self._process_paddle_results(results_to_process)
            
            return extracted_text, confidence
            
        except Exception as e:
            print(f"❌ PaddleOCR Error: {e}")
            return "", 0.0
    
    def _process_paddle_results(self, ocr_results):
        """
        Process PaddleOCR results to extract license plate number
        
        Args:
            ocr_results: Raw OCR results from PaddleOCR
            
        Returns:
            tuple: (formatted_text, average_confidence)
        """
        texts = []
        confidences = []
        
        for line in ocr_results:
            if len(line) >= 2:
                text = line[1][0]  # Text content
                confidence = line[1][1]  # Confidence score
                
                texts.append(text)
                confidences.append(confidence)
        
        if not texts:
            return "", 0.0
        
        # Combine all detected text
        all_text = "".join(texts)
        
        # Extract license plate number
        extracted_number = self._extract_plate_number(all_text)
        
        # Calculate average confidence
        avg_confidence = np.mean(confidences) if confidences else 0.0
        
        return extracted_number, avg_confidence
    
    def _extract_plate_number(self, text):
        """
        Extract and format license plate number from OCR text
        """
        # Bengali digits and allowed characters
        bengali_digits = set('০১২৩৪৫৬৭৮৯')
        allowed_chars = set('0123456789০১২৩৪৫৬৭৮৯-')
        
        extracted = ""
        
        for char in text:
            if char in allowed_chars:
                extracted += char
        
        # Format the plate number
        formatted = self._format_plate_number(extracted)
        
        # Normalize Bengali digits to Arabic numerals
        normalized = formatted.translate(BENGALI_TO_ARABIC)
        
        return normalized
    
    def _format_plate_number(self, plate_number):
        """
        Format plate number to standard Bangladeshi format (XX-XXXX)
        """
        # Remove existing dashes
        clean = plate_number.replace('-', '')
        
        # Format as XX-XXXX if we have exactly 6 digits
        if len(clean) == 6:
            return clean[:2] + '-' + clean[2:]
        
        # For other lengths, try to insert dash at logical positions
        if len(clean) >= 4:
            # Try to find the best position for dash
            if len(clean) == 7:
                return clean[:2] + '-' + clean[2:]
            elif len(clean) == 5:
                return clean[:2] + '-' + clean[2:]
        
        return plate_number
    
    def is_valid_plate(self, plate_number, confidence):
        """
        Validate if detected plate meets criteria
        
        Args:
            plate_number: Detected plate number
            confidence: OCR confidence score
            
        Returns:
            bool: Whether plate is valid
        """
        if not plate_number:
            return False
        
        clean_plate = plate_number.replace('-', '')
        
        # Check length
        if len(clean_plate) != self.exact_plate_length:
            return False
        
        # Check confidence
        if confidence < self.ocr_confidence:
            return False
        
        # Check character composition
        if not self._has_valid_composition(clean_plate):
            return False
        
        return True
    
    def _has_valid_composition(self, plate_number):
        """
        Check if plate has valid character composition
        """
        valid_chars = set('0123456789')  # After normalization, only digits should remain
        
        return all(char in valid_chars for char in plate_number)
    
    def get_plate_quality_score(self, plate_number, confidence):
        """
        Calculate quality score for the detected plate
        
        Args:
            plate_number: Detected plate number
            confidence: OCR confidence score
            
        Returns:
            float: Quality score between 0 and 1
        """
        if not plate_number:
            return 0.0
        
        score = confidence
        
        clean_plate = plate_number.replace('-', '')
        
        # Bonus for standard format
        if len(clean_plate) == 6:
            score += 0.1
        
        # Bonus for high confidence
        if confidence > 0.8:
            score += 0.1
        
        # Penalty for unusual patterns
        if self._has_suspicious_pattern(clean_plate):
            score -= 0.2
        
        return max(0.0, min(1.0, score))
    
    def _has_suspicious_pattern(self, plate_number):
        """
        Check for patterns that are likely false positives
        """
        suspicious_patterns = {
            '000000', '111111', '222222', '333333', '444444',
            '555555', '666666', '777777', '888888', '999999',
            '123456', '654321', '121212', '212121'
        }
        
        return plate_number in suspicious_patterns
    
    def batch_process(self, image_crops):
        """
        Process multiple image crops in batch for better performance
        
        Args:
            image_crops: List of image crops to process
            
        Returns:
            list: List of (text, confidence) tuples
        """
        if not image_crops:
            return []
        
        processed_images = [self.preprocess_image(crop) for crop in image_crops]
        results = []
        
        for image in processed_images:
            text, confidence = self.extract_text(image)
            results.append((text, confidence))
        
        return results