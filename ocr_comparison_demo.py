"""
Demo script to compare standard vs enhanced OCR performance
"""

import cv2
import numpy as np
import time
from pathlib import Path
from ai_process.text_recognizer import TextRecognizer
from ai_process.enhanced_text_recognizer import EnhancedTextRecognizer
from ai_process.config import BENGALI_TO_ARABIC

def create_test_images():
    """Create test images with various quality levels"""
    test_images = []
    
    # Test 1: Clear, good quality plate
    clear_plate = np.ones((60, 180, 3), dtype=np.uint8) * 255
    cv2.putText(clear_plate, "31-4567", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    test_images.append(("Clear Plate", clear_plate))
    
    # Test 2: Blurry/low quality plate
    blurry_plate = cv2.GaussianBlur(clear_plate, (15, 15), 0)
    test_images.append(("Blurry Plate", blurry_plate))
    
    # Test 3: Dark/low contrast plate
    dark_plate = clear_plate * 0.3
    test_images.append(("Dark Plate", dark_plate))
    
    # Test 4: Small plate (potential false positive area)
    small_plate = np.ones((30, 90, 3), dtype=np.uint8) * 255
    cv2.putText(small_plate, "12", (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    test_images.append(("Small Plate", small_plate))
    
    # Test 5: Noisy background
    noisy_plate = clear_plate.copy()
    noise = np.random.normal(0, 25, noisy_plate.shape).astype(np.uint8)
    noisy_plate = cv2.add(noisy_plate, noise)
    test_images.append(("Noisy Plate", noisy_plate))
    
    return test_images

def test_ocr_comparison():
    """Test and compare standard vs enhanced OCR"""
    print("🔬 OCR Comparison Test: Standard vs Enhanced EasyOCR")
    print("=" * 60)
    
    # Initialize both recognizers
    print("\n📡 Initializing OCR engines...")
    standard_ocr = TextRecognizer()
    enhanced_ocr = EnhancedTextRecognizer()
    
    # Create test images
    test_images = create_test_images()
    
    results = {
        'standard': {'total': 0, 'valid': 0, 'false_positives': 0},
        'enhanced': {'total': 0, 'valid': 0, 'false_positives': 0}
    }
    
    for test_name, test_image in test_images:
        print(f"\n🧪 Testing: {test_name}")
        print("-" * 40)
        
        # Test standard OCR
        try:
            start_time = time.time()
            standard_text, standard_confidence = standard_ocr.extract_text(test_image)
            standard_time = time.time() - start_time
            
            standard_valid = standard_ocr.is_valid_plate(standard_text, standard_confidence)
            
            results['standard']['total'] += 1
            if standard_valid:
                results['standard']['valid'] += 1
            
            print(f"Standard OCR:")
            print(f"  Text: '{standard_text}' | Confidence: {standard_confidence:.3f}")
            print(f"  Valid: {'✅' if standard_valid else '❌'} | Time: {standard_time:.3f}s")
            
        except Exception as e:
            print(f"Standard OCR Error: {e}")
            results['standard']['total'] += 1
        
        # Test enhanced OCR
        try:
            start_time = time.time()
            enhanced_text, enhanced_confidence, enhanced_details = enhanced_ocr.extract_text(test_image)
            enhanced_time = time.time() - start_time
            
            enhanced_valid = bool(enhanced_text and enhanced_confidence > 0.3)
            
            results['enhanced']['total'] += 1
            if enhanced_valid:
                results['enhanced']['valid'] += 1
            
            print(f"Enhanced OCR:")
            print(f"  Text: '{enhanced_text}' | Confidence: {enhanced_confidence:.3f}")
            print(f"  Valid: {'✅' if enhanced_valid else '❌'} | Time: {enhanced_time:.3f}s")
            
            if 'error' in enhanced_details:
                print(f"  Reason: {enhanced_details['error']}")
            else:
                print(f"  Quality Score: {enhanced_details.get('quality_score', 0):.2f}")
            
        except Exception as e:
            print(f"Enhanced OCR Error: {e}")
            results['enhanced']['total'] += 1
    
    # Summary comparison
    print(f"\n📊 PERFORMANCE COMPARISON")
    print("=" * 60)
    
    standard_acc = (results['standard']['valid'] / results['standard']['total']) * 100
    enhanced_acc = (results['enhanced']['valid'] / results['enhanced']['total']) * 100
    
    print(f"Standard OCR:")
    print(f"  Total Tests: {results['standard']['total']}")
    print(f"  Valid Detections: {results['standard']['valid']}")
    print(f"  Accuracy: {standard_acc:.1f}%")
    
    print(f"\nEnhanced OCR:")
    print(f"  Total Tests: {results['enhanced']['total']}")
    print(f"  Valid Detections: {results['enhanced']['valid']}")
    print(f"  Accuracy: {enhanced_acc:.1f}%")
    
    print(f"\n🎯 IMPROVEMENT:")
    print(f"  Accuracy Change: {enhanced_acc - standard_acc:+.1f}%")
    
    if enhanced_acc > standard_acc:
        print("  ✅ Enhanced OCR shows improved accuracy!")
    elif enhanced_acc < standard_acc:
        print("  ⚠️  Enhanced OCR shows lower accuracy (may need tuning)")
    else:
        print("  ➖ Similar accuracy, but enhanced OCR provides more quality metrics")

def demonstrate_false_positive_filtering():
    """Demonstrate how enhanced OCR filters false positives"""
    print(f"\n🚫 FALSE POSITIVE FILTERING DEMO")
    print("=" * 60)
    
    enhanced_ocr = EnhancedTextRecognizer()
    
    # Create test cases that commonly cause false positives
    test_cases = [
        ("Random noise", "12-456"),  # Too short but might pass confidence check
        ("All same digits", "00-000"),  # Suspicious pattern
        ("Sequential numbers", "12-345"),  # Sequential pattern
        ("Valid format", "31-5678"),  # Good example
        ("Invalid length", "1234"),  # Wrong length
    ]
    
    for case_name, test_text in test_cases:
        print(f"\nTest Case: {case_name}")
        print(f"Expected Text: '{test_text}'")
        
        # Test validation logic
        test_confidence = 0.65  # Typical confidence for false positives
        is_valid, validation_details = enhanced_ocr._enhanced_validation(
            test_text, test_confidence, 0.8  # Good quality image
        )
        
        print(f"Result: {'✅ VALID' if is_valid else '❌ REJECTED'}")
        if not is_valid:
            print(f"Reason: {validation_details.get('error', 'Unknown error')}")
        else:
            print("Passed all validation checks")

if __name__ == "__main__":
    try:
        test_ocr_comparison()
        demonstrate_false_positive_filtering()
        
        print(f"\n🎉 Demo completed successfully!")
        print(f"\n💡 RECOMMENDATIONS:")
        print(f"1. Use Enhanced OCR by setting USE_ENHANCED_OCR = True in config")
        print(f"2. Monitor quality scores to identify problematic images")
        print(f"3. Adjust confidence thresholds based on your specific requirements")
        print(f"4. Review false positive cases in your database for further tuning")
        
    except Exception as e:
        print(f"❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()