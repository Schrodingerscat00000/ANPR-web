"""
Enhanced text recognition using EasyOCR with advanced false positive filtering
"""

import cv2
import numpy as np
import easyocr
from collections import Counter, deque
from datetime import datetime, timedelta
from .config import (BENGALI_TO_ARABIC, OCR_CONFIDENCE, EXACT_PLATE_LENGTH, 
                    MIN_CONFIDENCE_THRESHOLD, HIGH_CONFIDENCE_THRESHOLD, 
                    IMAGE_QUALITY_THRESHOLD, BALANCED_MODE, SUSPICIOUS_PATTERN_STRICT)

class EnhancedTextRecognizer:
    def __init__(self):
        self.reader = self._initialize_ocr()
        self.ocr_confidence = OCR_CONFIDENCE
        self.exact_plate_length = EXACT_PLATE_LENGTH
        
        # Enhanced validation parameters (balanced for fewer false rejections)
        self.min_confidence_threshold = MIN_CONFIDENCE_THRESHOLD
        self.high_confidence_threshold = HIGH_CONFIDENCE_THRESHOLD
        self.confidence_threshold_scale = 1.2  # Reduced from 1.5 for less strict dynamic thresholds
        
        # Image quality parameters (relaxed for better plate acceptance)
        self.min_image_area = 800  # Reduced from 1000
        self.min_aspect_ratio = 1.2  # Reduced from 1.5
        self.max_aspect_ratio = 10.0  # Increased from 8.0
        self.min_brightness = 20  # Reduced from 30
        self.max_brightness = 220  # Increased from 200
        
        # Suspicious pattern detection (less strict in balanced mode)
        if SUSPICIOUS_PATTERN_STRICT:
            self.suspicious_patterns = {
                '000000', '111111', '222222', '333333', '444444',
                '555555', '666666', '777777', '888888', '999999',
                '123456', '654321', '121212', '212121', '112233',
                '001122', '110022', '220011', '001100', '110011'
            }
        else:
            # Only the most obvious fake patterns
            self.suspicious_patterns = {
                '000000', '111111', '222222', '333333', '444444',
                '555555', '666666', '777777', '888888', '999999'
            }
        
        # Character frequency analysis for Bengali/English
        self.bengali_digits = set('০১২৩৪৫৬৭৮৯')
        self.english_digits = set('0123456789')
        
        print("🔍 Enhanced Text Recognizer initialized with balanced anti-false-positive measures!")
        
        # Print configuration summary for debugging
        if BALANCED_MODE:
            self.print_configuration_summary()
    
    def _initialize_ocr(self):
        """Initialize EasyOCR with GPU support if available"""
        print("📖 Initializing Enhanced EasyOCR...")
        try:
            reader = easyocr.Reader(['bn', 'en'], gpu=True)
            print("✅ Enhanced EasyOCR initialized on GPU")
            return reader
        except Exception as e:
            print(f"❌ GPU OCR failed: {e}, falling back to CPU")
            reader = easyocr.Reader(['bn', 'en'], gpu=False)
            print("✅ Enhanced EasyOCR initialized on CPU")
            return reader
    
    def assess_image_quality(self, image_crop):
        """
        Assess the quality of the image crop before OCR processing
        
        Args:
            image_crop: Input image crop
            
        Returns:
            tuple: (quality_score, quality_metrics)
        """
        if image_crop.size == 0:
            return 0.0, {'error': 'Empty image'}
        
        quality_metrics = {}
        
        # Convert to grayscale if needed
        if image_crop.ndim == 3:
            gray = cv2.cvtColor(image_crop, cv2.COLOR_BGR2GRAY)
        else:
            gray = image_crop
        
        # 1. Image area check (very lenient in balanced mode)
        height, width = gray.shape
        area = height * width
        quality_metrics['area'] = area
        
        if BALANCED_MODE:
            # In balanced mode, only reject if image is extremely small
            if area < 200:  # Very small minimum
                return 0.0, {'error': 'Extremely small image', 'area': area}
        else:
            if area < self.min_image_area:
                return 0.0, {'error': 'Image too small', 'area': area}
        
        # 2. Aspect ratio check (relaxed in balanced mode)
        aspect_ratio = width / height
        quality_metrics['aspect_ratio'] = aspect_ratio
        
        if BALANCED_MODE:
            # Very lenient aspect ratio in balanced mode
            if aspect_ratio < 0.5 or aspect_ratio > 15.0:
                return 0.0, {'error': 'Extremely invalid aspect ratio', 'aspect_ratio': aspect_ratio}
        else:
            if aspect_ratio < self.min_aspect_ratio or aspect_ratio > self.max_aspect_ratio:
                return 0.0, {'error': 'Invalid aspect ratio', 'aspect_ratio': aspect_ratio}
        
        # 3. Brightness check (very lenient in balanced mode)
        brightness = np.mean(gray)
        quality_metrics['brightness'] = brightness
        
        if BALANCED_MODE:
            # Very lenient brightness range in balanced mode
            if brightness < 5 or brightness > 250:  # Extremely dark or bright
                return 0.0, {'error': 'Extremely invalid brightness', 'brightness': brightness}
        else:
            if brightness < self.min_brightness or brightness > self.max_brightness:
                return 0.0, {'error': 'Invalid brightness', 'brightness': brightness}
        
        # 4. Contrast analysis (very lenient in balanced mode)
        contrast = np.std(gray)
        quality_metrics['contrast'] = contrast
        
        if BALANCED_MODE:
            # Very low contrast threshold in balanced mode
            if contrast < 2:  # Extremely low contrast
                return 0.0, {'error': 'Extremely low contrast', 'contrast': contrast}
        else:
            if contrast < 10:
                return 0.0, {'error': 'Low contrast', 'contrast': contrast}
        
        # 5. Sharpness analysis (very lenient in balanced mode)
        laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
        quality_metrics['sharpness'] = laplacian_var
        
        if BALANCED_MODE:
            # Very low sharpness threshold in balanced mode
            if laplacian_var < 5:  # Extremely blurry
                return 0.0, {'error': 'Extremely blurry image', 'sharpness': laplacian_var}
        else:
            if laplacian_var < 50:
                return 0.0, {'error': 'Image too blurry', 'sharpness': laplacian_var}
        
        # 6. Edge density check (very lenient in balanced mode)
        edges = cv2.Canny(gray, 50, 150)
        edge_density = np.sum(edges > 0) / edges.size
        quality_metrics['edge_density'] = edge_density
        
        if BALANCED_MODE:
            # Very low edge density threshold in balanced mode
            if edge_density < 0.001:  # Almost blank image
                return 0.0, {'error': 'Almost blank image', 'edge_density': edge_density}
        else:
            if edge_density < 0.01:
                return 0.0, {'error': 'Low edge density', 'edge_density': edge_density}
        
        # Calculate overall quality score (relaxed for balanced mode)
        if BALANCED_MODE:
            # More lenient scoring for balanced mode
            quality_score = min(1.0, (
                (contrast / 30.0) * 0.3 +  # More lenient contrast requirement
                min(1.0, laplacian_var / 50.0) * 0.3 +  # More lenient sharpness requirement
                (edge_density * 5) * 0.2 +  # More lenient edge density
                (1.0 - abs(brightness - 115) / 100) * 0.2  # More lenient brightness range
            ))
        else:
            # Original strict scoring
            quality_score = min(1.0, (
                (contrast / 50.0) * 0.3 +
                min(1.0, laplacian_var / 100.0) * 0.3 +
                (edge_density * 10) * 0.2 +
                (1.0 - abs(brightness - 115) / 85) * 0.2
            ))
        
        return quality_score, quality_metrics
    
    def enhanced_preprocess_image(self, image_crop):
        """
        Enhanced image preprocessing for better OCR results
        """
        if image_crop.ndim == 3:
            gray = cv2.cvtColor(image_crop, cv2.COLOR_BGR2GRAY)
        else:
            gray = image_crop
        
        # 1. Resize for better recognition (but not too much)
        height, width = gray.shape
        if height < 40 or width < 120:
            scale = max(40/height, 120/width)
            new_width = int(width * scale)
            new_height = int(height * scale)
            gray = cv2.resize(gray, (new_width, new_height), interpolation=cv2.INTER_CUBIC)
        
        # 2. Noise reduction with bilateral filter
        gray = cv2.bilateralFilter(gray, 9, 75, 75)
        
        # 3. Contrast enhancement using CLAHE
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        gray = clahe.apply(gray)
        
        # 4. Adaptive threshold for better text separation
        binary = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                     cv2.THRESH_BINARY, 11, 2)
        
        # 5. Morphological operations to clean up
        kernel = np.ones((2, 2), np.uint8)
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
        binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)
        
        return binary
    
    def extract_text(self, image_crop):
        """
        Enhanced text extraction with multi-stage validation
        Returns 3 values for full details (backwards compatible with extract_text_legacy)
        """
        if image_crop.size == 0:
            return "", 0.0, {'error': 'Empty image'}
        
        # Stage 1: Image quality assessment (bypassed in balanced mode for extreme cases)
        quality_score, quality_metrics = self.assess_image_quality(image_crop)
        
        if BALANCED_MODE:
            # In balanced mode, only reject if quality is extremely poor (score = 0.000)
            # This allows processing even low-quality images that might contain readable text
            if quality_score == 0.0:
                rejection_reason = f"Extremely poor image quality (score: {quality_score:.3f})"
                print(f"⚠️  OCR Rejection: {rejection_reason}")
                return "", 0.0, {'error': rejection_reason, 'quality_score': quality_score}
            else:
                # Use the actual quality score for confidence adjustment
                quality_threshold = 0.0  # No minimum threshold in balanced mode
        else:
            quality_threshold = IMAGE_QUALITY_THRESHOLD
        
        if quality_score < quality_threshold:
            rejection_reason = f"Low quality image (score: {quality_score:.3f} < {quality_threshold:.3f})"
            print(f"⚠️  OCR Rejection: {rejection_reason}")
            return "", 0.0, {'error': rejection_reason, 'quality_score': quality_score}
        
        try:
            # Stage 2: Enhanced preprocessing
            processed_image = self.enhanced_preprocess_image(image_crop)
            
            # Stage 3: OCR with detailed results
            ocr_results = self.reader.readtext(processed_image, detail=1, paragraph=False)
            
            if not ocr_results:
                return "", 0.0, {'error': 'No OCR results'}
            
            # Stage 4: Multi-result analysis
            results_analysis = self._analyze_multiple_results(ocr_results)
            
            if not results_analysis['valid_results']:
                return "", 0.0, {'error': 'No valid OCR results', 'analysis': results_analysis}
            
            # Stage 5: Select best result and validate
            best_result = self._select_best_result(results_analysis['valid_results'])
            extracted_text = best_result['text']
            confidence = best_result['confidence']
            
            # Stage 6: Final validation
            is_valid, validation_details = self._enhanced_validation(extracted_text, confidence, quality_score)
            
            if not is_valid:
                return "", 0.0, {'error': 'Failed validation', 'validation': validation_details}
            
            return extracted_text, confidence, {
                'quality_score': quality_score,
                'quality_metrics': quality_metrics,
                'validation_details': validation_details
            }
            
        except Exception as e:
            print(f"❌ Enhanced OCR Error: {e}")
            return "", 0.0, {'error': str(e)}
    
    def extract_text_legacy(self, image_crop):
        """
        Legacy method for compatibility with existing code (returns only 2 values)
        """
        extracted_text, confidence, details = self.extract_text(image_crop)
        return extracted_text, confidence
    
    def _analyze_multiple_results(self, ocr_results):
        """
        Analyze multiple OCR results to find patterns and inconsistencies
        """
        results_analysis = {
            'valid_results': [],
            'all_texts': [],
            'confidence_scores': [],
            'bbox_areas': [],
            'inconsistencies': 0
        }
        
        for result in ocr_results:
            bbox, text, confidence = result
            
            # Skip low confidence results
            if confidence < self.min_confidence_threshold:
                continue
            
            # Process text
            processed_text = self._process_single_text(text)
            
            if processed_text:
                # Calculate bbox area
                bbox_area = self._calculate_bbox_area(bbox)
                
                result_data = {
                    'text': processed_text,
                    'confidence': confidence,
                    'bbox_area': bbox_area,
                    'original_bbox': bbox
                }
                
                results_analysis['valid_results'].append(result_data)
                results_analysis['all_texts'].append(processed_text)
                results_analysis['confidence_scores'].append(confidence)
                results_analysis['bbox_areas'].append(bbox_area)
        
        # Check for inconsistencies
        if len(results_analysis['valid_results']) > 1:
            # Count frequency of each text
            text_counter = Counter(results_analysis['all_texts'])
            most_common = text_counter.most_common()
            
            # Check if there's a dominant result
            if most_common:
                dominant_text, dominant_count = most_common[0]
                total_results = len(results_analysis['valid_results'])
                
                if dominant_count < total_results * 0.6:  # Less than 60% agreement
                    results_analysis['inconsistencies'] = 1
        
        return results_analysis
    
    def _process_single_text(self, text):
        """Process single OCR text result"""
        if not text or not isinstance(text, str):
            return ""
        
        # Extract numbers and dashes only
        extracted_number = ""
        
        for char in text:
            if char == '-':
                extracted_number += '-'
            elif char in self.bengali_digits or char in self.english_digits:
                extracted_number += char
        
        return extracted_number
    
    def _calculate_bbox_area(self, bbox):
        """Calculate bounding box area"""
        if len(bbox) < 4:
            return 0
        
        # bbox format: [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
        x_coords = [point[0] for point in bbox]
        y_coords = [point[1] for point in bbox]
        
        width = max(x_coords) - min(x_coords)
        height = max(y_coords) - min(y_coords)
        
        return width * height
    
    def _select_best_result(self, valid_results):
        """
        Select the best OCR result based on multiple criteria
        """
        if len(valid_results) == 1:
            return valid_results[0]
        
        # Score each result based on confidence, text length, and bbox area
        scored_results = []
        
        for result in valid_results:
            text = result['text']
            confidence = result['confidence']
            bbox_area = result['bbox_area']
            
            # Score calculation
            score = confidence * 0.6  # Primary factor: confidence
            
            # Bonus for valid length
            clean_text = text.replace('-', '')
            if len(clean_text) == self.exact_plate_length:
                score += 0.2
            
            # Bonus for standard format
            if len(clean_text) == 6:
                score += 0.1
            
            # Penalty for very small bbox (might be noise)
            if bbox_area < 1000:
                score -= 0.1
            
            scored_results.append((score, result))
        
        # Return highest scoring result
        scored_results.sort(reverse=True)
        return scored_results[0][1]
    
    def _enhanced_validation(self, plate_number, confidence, quality_score):
        """
        Enhanced validation with multiple checks (balanced to reduce false rejections)
        """
        validation_details = {}
        
        if not plate_number:
            validation_details['error'] = 'Empty plate number'
            return False, validation_details
        
        clean_plate = plate_number.replace('-', '')
        
        # 1. Length validation (most important - must be 6 digits)
        if len(clean_plate) != self.exact_plate_length:
            validation_details['error'] = f'Invalid length: {len(clean_plate)} != {self.exact_plate_length}'
            return False, validation_details
        
        validation_details['length_check'] = 'PASS'
        
        # 2. Character composition validation (more lenient)
        valid_chars = self.english_digits  # After normalization, should be only digits
        invalid_chars = [char for char in clean_plate if char not in valid_chars]
        
        if invalid_chars:
            validation_details['error'] = f'Invalid characters: {invalid_chars}'
            return False, validation_details
        
        validation_details['character_check'] = 'PASS'
        
        # 3. Suspicious pattern detection (relaxed in balanced mode)
        if BALANCED_MODE:
            # Only check for the most obvious fake patterns in balanced mode
            if clean_plate in ['000000', '111111', '222222', '333333', '444444', 
                             '555555', '666666', '777777', '888888', '999999']:
                validation_details['warning'] = 'Suspicious repeated digits pattern (accepted in balanced mode)'
                print(f"⚠️  OCR Warning: Repeated digits pattern '{clean_plate}' accepted due to balanced mode")
            # Don't reject for other patterns in balanced mode
        else:
            # Strict mode - check all patterns
            if clean_plate in self.suspicious_patterns:
                validation_details['error'] = 'Suspicious pattern detected'
                return False, validation_details
        
        validation_details['pattern_check'] = 'PASS'
        
        # 4. Dynamic confidence threshold (much more lenient in balanced mode)
        if BALANCED_MODE:
            # Very lenient confidence requirement - accept most OCR results
            effective_threshold = max(MIN_CONFIDENCE_THRESHOLD, 0.1)  # Minimum 0.1 threshold
            if confidence >= effective_threshold:
                validation_details['confidence_check'] = 'PASS'
            else:
                validation_details['warning'] = f'Low confidence accepted in balanced mode: {confidence:.3f} < {effective_threshold:.3f}'
                print(f"⚠️  OCR Warning: Low confidence '{clean_plate}' ({confidence:.3f}) accepted due to balanced mode")
        else:
            # Original strict threshold
            effective_threshold = self.ocr_confidence * (1.0 - quality_score * 0.3)
            if confidence < effective_threshold:
                validation_details['error'] = f'Low confidence: {confidence:.3f} < {effective_threshold:.3f}'
                return False, validation_details
            validation_details['confidence_check'] = 'PASS'
        
        validation_details['confidence_check'] = 'PASS'
        
        # 5. Character distribution analysis (relaxed for balanced mode)
        if BALANCED_MODE:
            # Only flag very extreme cases in balanced mode
            char_freq = Counter(clean_plate)
            most_common_count = char_freq.most_common(1)[0][1]
            
            if most_common_count >= 5:  # Changed from 4 to 5 (more lenient)
                validation_details['warning'] = 'High character repetition (accepted in balanced mode)'
                print(f"⚠️  OCR Warning: High repetition '{clean_plate}' accepted due to balanced mode")
        else:
            # Original strict check
            char_freq = Counter(clean_plate)
            most_common_count = char_freq.most_common(1)[0][1]
            
            if most_common_count >= 4:
                validation_details['error'] = 'Suspicious character distribution'
                return False, validation_details
        
        validation_details['distribution_check'] = 'PASS'
        
        # 6. Sequence analysis (relaxed for balanced mode)
        if BALANCED_MODE:
            # Only check for the most obvious sequences in balanced mode
            obvious_sequences = ['012345', '123456', '654321']
            rejected = False
            for seq in obvious_sequences:
                if seq in clean_plate or seq[::-1] in clean_plate:
                    validation_details['warning'] = 'Obvious sequential pattern (accepted in balanced mode)'
                    print(f"⚠️  OCR Warning: Sequential pattern '{clean_plate}' accepted due to balanced mode")
                    rejected = True
                    break
            
            if not rejected:
                validation_details['sequence_check'] = 'PASS'
        else:
            # Original strict sequence check
            sequences = ['012345', '123456', '654321', '135790']
            for seq in sequences:
                if seq in clean_plate or seq[::-1] in clean_plate:
                    validation_details['error'] = 'Suspicious sequential pattern'
                    return False, validation_details
            
            validation_details['sequence_check'] = 'PASS'
        
        return True, validation_details
    
    def _format_plate_number(self, plate_number):
        """Format plate number to standard format"""
        digits_only = plate_number.replace('-', '')
        
        if len(digits_only) == 6:
            return digits_only[:2] + '-' + digits_only[2:]
        
        return plate_number
    
    def extract_text_legacy(self, image_crop):
        """Legacy method for compatibility"""
        extracted_text, confidence, details = self.extract_text(image_crop)
        return extracted_text, confidence
    
    def is_valid_plate(self, plate_number, confidence):
        """Legacy validation method"""
        if not plate_number:
            return False
        
        clean_plate = plate_number.replace('-', '')
        
        return (len(clean_plate) == self.exact_plate_length and 
                confidence >= self.ocr_confidence)
    
    def get_detection_confidence_score(self, plate_number, ocr_confidence, image_quality_score):
        """
        Calculate overall detection confidence score combining multiple factors
        
        Returns score between 0 and 1 where higher is better
        """
        if not plate_number:
            return 0.0
        
        score = ocr_confidence * 0.5  # Base OCR confidence
        score += image_quality_score * 0.3  # Image quality contribution
        score += (1.0 - abs(len(plate_number.replace('-', '')) - 6) / 6) * 0.1  # Length bonus
        score += 0.1  # Base bonus for non-empty result
        
        # Penalties for suspicious patterns
        clean_plate = plate_number.replace('-', '')
        if clean_plate in self.suspicious_patterns:
            score -= 0.3
        
        char_freq = Counter(clean_plate)
        most_common_count = char_freq.most_common(1)[0][1] if char_freq else 0
        if most_common_count >= 4:
            score -= 0.2
        
        return max(0.0, min(1.0, score))
    
    def get_rejection_statistics(self):
        """
        Get statistics about rejection patterns (for debugging and tuning)
        """
        return {
            'min_confidence_threshold': self.min_confidence_threshold,
            'high_confidence_threshold': self.high_confidence_threshold,
            'image_quality_threshold': IMAGE_QUALITY_THRESHOLD,
            'balanced_mode': BALANCED_MODE,
            'suspicious_patterns_count': len(self.suspicious_patterns),
            'min_image_area': self.min_image_area,
            'min_aspect_ratio': self.min_aspect_ratio,
            'max_aspect_ratio': self.max_aspect_ratio,
            'min_brightness': self.min_brightness,
            'max_brightness': self.max_brightness
        }
    
    def is_balanced_mode_enabled(self):
        """Check if balanced mode is enabled"""
        return BALANCED_MODE
    
    def print_configuration_summary(self):
        """Print current configuration for debugging"""
        print("\n" + "="*60)
        print("🔧 ENHANCED OCR CONFIGURATION SUMMARY")
        print("="*60)
        stats = self.get_rejection_statistics()
        for key, value in stats.items():
            print(f"{key:.<30} {value}")
        print("="*60)