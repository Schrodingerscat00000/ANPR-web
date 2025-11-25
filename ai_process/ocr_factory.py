"""
Factory class to easily switch between EasyOCR and PaddleOCR
"""

from .text_recognizer import TextRecognizer
from .paddle_recognizer import PaddleTextRecognizer
from .enhanced_text_recognizer import EnhancedTextRecognizer
from .config import USE_PADDLE_OCR, USE_ENHANCED_OCR

class OCRFactory:
    @staticmethod
    def create_recognizer(ocr_type=None):
        """
        Create OCR recognizer based on configuration
        
        Args:
            ocr_type: 'paddle', 'easyocr', 'enhanced_easyocr', or None (uses config)
            
        Returns:
            Base OCR recognizer instance
        """
        if ocr_type is None:
            if USE_ENHANCED_OCR:
                ocr_type = 'enhanced_easyocr'
            elif USE_PADDLE_OCR:
                ocr_type = 'paddle'
            else:
                ocr_type = 'easyocr'
        
        if ocr_type.lower() == 'enhanced_easyocr':
            print("🎯 Using Enhanced EasyOCR for text recognition (Anti-false-positive mode)")
            return EnhancedTextRecognizer()
        elif ocr_type.lower() == 'paddle':
            print("🎯 Using PaddleOCR for text recognition")
            return PaddleTextRecognizer()
        elif ocr_type.lower() == 'easyocr':
            print("🎯 Using Standard EasyOCR for text recognition")
            return TextRecognizer()
        else:
            raise ValueError(f"Unknown OCR type: {ocr_type}")
    
    @staticmethod
    def get_available_ocr_types():
        """Get list of available OCR types"""
        return ['paddle', 'easyocr', 'enhanced_easyocr']