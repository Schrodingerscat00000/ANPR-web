#!/usr/bin/env python3
"""
Ultra-Balanced OCR Test - validates the most aggressive rejection reduction settings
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

def create_test_plate_image(plate_number, width=300, height=80, quality='normal'):
    """
    Create a synthetic plate image for testing with different quality levels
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
    
    # Apply quality degradation based on 'quality' parameter
    if quality == 'poor':
        # Add noise and blur to simulate poor image quality
        noise = np.random.normal(0, 25, img.shape).astype(np.uint8)
        img = cv2.add(img, noise)
        img = cv2.GaussianBlur(img, (5, 5), 0)
    elif quality == 'very_poor':
        # Severely degrade image
        img = cv2.GaussianBlur(img, (15, 15), 0)
        img = cv2.add(img, np.random.normal(0, 50, img.shape).astype(np.uint8))
        img = np.clip(img, 0, 255)
    
    return img

def test_ultra_balanced_recognition():
    """
    Test the ultra-balanced OCR recognizer
    """
    print("🧪 TESTING ULTRA-BALANCED OCR RECOGNITION")
    print("=" * 70)
    
    # Initialize the enhanced recognizer
    recognizer = EnhancedTextRecognizer()
    
    # Test cases: different quality levels and plate types
    test_cases = [
        # Normal quality plates
        ("12-3456", "normal", "Valid standard plate"),
        ("98-7654", "normal", "Valid standard plate"),
        ("11-2233", "normal", "Valid plate with repeated digits"),
        ("55-5555", "normal", "Valid plate with repeated 5s"),
        ("12-1212", "normal", "Valid plate with pattern"),
        
        # Poor quality plates (should still be accepted now)
        ("99-8888", "poor", "Poor quality plate with repeated digits"),
        ("77-7777", "poor", "Poor quality plate with repeated 7s"),
        ("12-3456", "poor", "Poor quality standard plate"),
        
        # Very poor quality plates
        ("11-1111", "very_poor", "Very poor quality repeated digits"),
        ("98-7654", "very_poor", "Very poor quality standard plate"),
        
        # Edge cases that would have been rejected before
        ("10-1010", "normal", "Alternating digits"),
        ("00-0000", "normal", "All zeros (suspicious)"),
        ("99-9999", "normal", "All nines (suspicious)"),
        ("12-3456", "normal", "Sequential numbers"),
        ("65-4321", "normal", "Reverse sequential"),
        
        # Invalid plates (should still be rejected)
        ("123-45", "normal", "Wrong format"),
        ("AB-1234", "normal", "Invalid characters"),
        ("12-34", "normal", "Too short"),
        ("", "normal", "Empty text"),
    ]
    
    print(f"\n📊 CURRENT CONFIGURATION:")
    print(f"   • Balanced Mode: {BALANCED_MODE}")
    print(f"   • OCR Confidence Threshold: {OCR_CONFIDENCE}")
    print(f"   • Min Confidence Threshold: {MIN_CONFIDENCE_THRESHOLD}")
    print(f"   • Image Quality Threshold: 0.0 (disabled)")
    print()
    
    results = {
        'accepted': [],
        'rejected': [],
        'warnings': []
    }
    
    for plate_text, quality, description in test_cases:
        print(f"\n🔍 Testing: '{plate_text}' ({quality} quality) - {description}")
        
        # Create test image
        test_image = create_test_plate_image(plate_text, quality=quality)
        
        # Run OCR recognition
        try:
            extracted_text, confidence, details = recognizer.extract_text(test_image)
            
            if extracted_text:
                print(f"   ✅ ACCEPTED: '{extracted_text}' (confidence: {confidence:.3f})")
                if 'warning' in details:
                    print(f"   ⚠️  Warning: {details['warning']}")
                    results['warnings'].append({
                        'input': plate_text,
                        'warning': details['warning'],
                        'quality': quality
                    })
                results['accepted'].append({
                    'input': plate_text,
                    'output': extracted_text,
                    'confidence': confidence,
                    'quality': quality,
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
                    'quality': quality,
                    'description': description
                })
                
        except Exception as e:
            print(f"   💥 ERROR: {e}")
            results['rejected'].append({
                'input': plate_text,
                'error': f"Exception: {e}",
                'quality': quality,
                'description': description
            })
    
    # Print summary
    print("\n" + "=" * 70)
    print("📈 ULTRA-BALANCED TEST RESULTS")
    print("=" * 70)
    
    total_tests = len(results['accepted']) + len(results['rejected'])
    acceptance_rate = len(results['accepted']) / total_tests * 100 if total_tests > 0 else 0
    
    print(f"\n✅ ACCEPTED PLATES ({len(results['accepted'])}/{total_tests} = {acceptance_rate:.1f}%):")
    for result in results['accepted']:
        warning_info = f" ⚠️" if result in results['warnings'] else ""
        print(f"   • {result['input']} → {result['output']} ({result['confidence']:.3f}) [{result['quality']}]{warning_info}")
    
    print(f"\n❌ REJECTED PLATES ({len(results['rejected'])}/{total_tests}):")
    for result in results['rejected']:
        quality_info = f", quality: {result['quality_score']:.3f}" if isinstance(result['quality_score'], float) else ""
        print(f"   • {result['input']} → {result['error']}{quality_info} [{result['quality']}]")
    
    # Analysis
    print(f"\n🎯 ANALYSIS:")
    print(f"   • Acceptance Rate: {acceptance_rate:.1f}%")
    print(f"   • Warnings Issued: {len(results['warnings'])}")
    
    # Quality-based analysis
    quality_stats = {}
    for result in results['accepted']:
        q = result['quality']
        if q not in quality_stats:
            quality_stats[q] = {'accepted': 0, 'total': 0}
        quality_stats[q]['accepted'] += 1
    
    for result in results['rejected']:
        q = result['quality']
        if q not in quality_stats:
            quality_stats[q] = {'accepted': 0, 'total': 0}
        quality_stats[q]['total'] += 1
    
    print(f"\n📊 ACCEPTANCE BY QUALITY LEVEL:")
    for quality, stats in quality_stats.items():
        total = stats['accepted'] + (total_tests - stats['accepted'] - stats['total'])  # Simplified
        rate = stats['accepted'] / (stats['accepted'] + stats.get('total', 0)) * 100 if (stats['accepted'] + stats.get('total', 0)) > 0 else 0
        print(f"   • {quality.capitalize()}: {stats['accepted']}/{stats['accepted'] + stats.get('total', 0)} = {rate:.1f}%")
    
    print(f"\n💡 RECOMMENDATIONS:")
    if acceptance_rate >= 90:
        print(f"   ✅ Excellent acceptance rate! System is now much more permissive.")
        print(f"   📝 Consider this as your baseline configuration.")
        print(f"   🔍 Monitor for false positives in real usage.")
    elif acceptance_rate >= 70:
        print(f"   ✅ Good acceptance rate achieved!")
        print(f"   📝 This should resolve most false rejection issues.")
    else:
        print(f"   ⚠️  Still experiencing rejections. Consider:")
        print(f"      • Setting MIN_CONFIDENCE_THRESHOLD even lower (e.g., 0.01)")
        print(f"      • Disabling length validation temporarily for testing")
    
    return results

if __name__ == "__main__":
    print("🚀 Starting Ultra-Balanced OCR Test...")
    print("This test validates the most aggressive rejection reduction settings.")
    print()
    
    # Run the test
    results = test_ultra_balanced_recognition()
    
    print(f"\n✅ Ultra-balanced test completed!")
    print(f"💡 If acceptance rate is still low, the system may need additional tuning.")