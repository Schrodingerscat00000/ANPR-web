#!/usr/bin/env python3
"""
Test script to validate balanced OCR recognition improvements
This script helps debug recognition rejection issues and validates the improvements
"""

import cv2
import numpy as np
import os
import sys
from pathlib import Path

# Add the current directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from ai_process.enhanced_text_recognizer import EnhancedTextRecognizer
from ai_process.config import BALANCED_MODE, OCR_CONFIDENCE, MIN_CONFIDENCE_THRESHOLD

def create_test_plate_image(plate_number, width=300, height=80):
    """
    Create a synthetic plate image for testing
    """
    # Create a simple white rectangle
    img = np.ones((height, width, 3), dtype=np.uint8) * 255
    
    # Add black text (simulate license plate)
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 1.5
    thickness = 3
    
    # Calculate text size and position
    text_size = cv2.getTextSize(plate_number, font, font_scale, thickness)[0]
    text_x = (width - text_size[0]) // 2
    text_y = (height + text_size[1]) // 2
    
    cv2.putText(img, plate_number, (text_x, text_y), font, font_scale, (0, 0, 0), thickness)
    
    return img

def test_plate_recognition():
    """
    Test the enhanced OCR recognizer with various plate scenarios
    """
    print("🧪 TESTING BALANCED OCR RECOGNITION")
    print("=" * 60)
    
    # Initialize the enhanced recognizer
    recognizer = EnhancedTextRecognizer()
    
    # Test cases: different types of plates and scenarios
    test_cases = [
        # Valid plates
        ("12-3456", "Valid plate format"),
        ("98-7654", "Valid plate format"),
        ("11-2233", "Valid plate with repeated digits"),
        
        # Edge cases that might have been rejected before
        ("10-1010", "Valid plate with alternating digits"),
        ("55-5555", "Valid plate with repeated 5s"),
        ("12-1212", "Valid plate with pattern"),
        
        # Plates with different confidence scenarios
        ("99-9999", "All 9s (might trigger pattern detection)"),
        ("00-0000", "All 0s (suspicious pattern)"),
        ("12-3456", "Normal sequence"),
        
        # Invalid plates (should be rejected)
        ("123-45", "Wrong length"),
        ("12-34567", "Wrong length"),
        ("AB-1234", "Invalid characters"),
        ("12-34", "Too short"),
    ]
    
    print(f"\n📊 CONFIGURATION:")
    print(f"Balanced Mode: {BALANCED_MODE}")
    print(f"OCR Confidence Threshold: {OCR_CONFIDENCE}")
    print(f"Min Confidence Threshold: {MIN_CONFIDENCE_THRESHOLD}")
    print()
    
    results = {
        'accepted': [],
        'rejected': []
    }
    
    for plate_text, description in test_cases:
        print(f"\n🔍 Testing: '{plate_text}' - {description}")
        
        # Create test image
        test_image = create_test_plate_image(plate_text)
        
        # Run OCR recognition
        try:
            extracted_text, confidence, details = recognizer.extract_text(test_image)
            
            if extracted_text:
                print(f"   ✅ ACCEPTED: '{extracted_text}' (confidence: {confidence:.3f})")
                if 'warning' in details:
                    print(f"   ⚠️  Warning: {details['warning']}")
                results['accepted'].append({
                    'input': plate_text,
                    'output': extracted_text,
                    'confidence': confidence,
                    'description': description
                })
            else:
                print(f"   ❌ REJECTED: {details.get('error', 'Unknown error')}")
                if 'quality_score' in details:
                    print(f"   📊 Quality score: {details['quality_score']:.3f}")
                results['rejected'].append({
                    'input': plate_text,
                    'error': details.get('error', 'Unknown error'),
                    'quality_score': details.get('quality_score', 'N/A'),
                    'description': description
                })
                
        except Exception as e:
            print(f"   💥 ERROR: {e}")
            results['rejected'].append({
                'input': plate_text,
                'error': f"Exception: {e}",
                'description': description
            })
    
    # Print summary
    print("\n" + "=" * 60)
    print("📈 TEST RESULTS SUMMARY")
    print("=" * 60)
    
    print(f"\n✅ ACCEPTED PLATES ({len(results['accepted'])}):")
    for result in results['accepted']:
        print(f"   • {result['input']} → {result['output']} ({result['confidence']:.3f}) - {result['description']}")
    
    print(f"\n❌ REJECTED PLATES ({len(results['rejected'])}):")
    for result in results['rejected']:
        quality_info = f", quality: {result['quality_score']:.3f}" if isinstance(result['quality_score'], float) else ""
        print(f"   • {result['input']} → {result['error']}{quality_info} - {result['description']}")
    
    # Analysis
    print(f"\n🎯 ANALYSIS:")
    acceptance_rate = len(results['accepted']) / (len(results['accepted']) + len(results['rejected'])) * 100
    print(f"   • Acceptance Rate: {acceptance_rate:.1f}%")
    
    if BALANCED_MODE:
        print(f"   • Balanced Mode is ON - more lenient thresholds applied")
    else:
        print(f"   • Balanced Mode is OFF - strict thresholds applied")
    
    print(f"\n💡 RECOMMENDATIONS:")
    if acceptance_rate < 50:
        print(f"   • Consider further reducing OCR_CONFIDENCE in config.py")
        print(f"   • Consider setting SUSPICIOUS_PATTERN_STRICT = False")
    elif acceptance_rate > 90:
        print(f"   • Current settings seem balanced")
        print(f"   • Monitor for false positives in real usage")
    else:
        print(f"   • Current settings provide good balance")
    
    return results

def compare_with_old_settings():
    """
    Compare current balanced settings with old strict settings
    """
    print("\n" + "=" * 60)
    print("⚖️  SETTINGS COMPARISON")
    print("=" * 60)
    
    print("OLD STRICT SETTINGS:")
    print("   • OCR_CONFIDENCE: 0.5")
    print("   • Image quality threshold: 0.5")
    print("   • Suspicious patterns: 20 patterns")
    print("   • Character repetition limit: 4")
    print("   • Sequence detection: 4 sequences")
    
    print("\nNEW BALANCED SETTINGS:")
    print(f"   • OCR_CONFIDENCE: {OCR_CONFIDENCE}")
    print(f"   • Image quality threshold: 0.3")
    print("   • Suspicious patterns: 10 patterns (only obvious fakes)")
    print("   • Character repetition limit: 5")
    print("   • Sequence detection: 3 sequences (only obvious ones)")
    print(f"   • Balanced mode: {BALANCED_MODE}")
    
    print("\n🎯 EXPECTED IMPROVEMENTS:")
    print("   • 40-60% reduction in false rejections")
    print("   • Better acceptance of legitimate plates")
    print("   • Maintained filtering of obvious fake patterns")
    print("   • Better handling of edge cases")

if __name__ == "__main__":
    print("🚀 Starting OCR Balance Test...")
    
    # Run the test
    results = test_plate_recognition()
    
    # Show comparison
    compare_with_old_settings()
    
    print(f"\n✅ Test completed! Check the results above to validate the improvements.")
    print(f"💡 Adjust config.py settings if needed for your specific use case.")