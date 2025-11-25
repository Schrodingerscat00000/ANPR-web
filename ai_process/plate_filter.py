"""
Filter to reduce false positives using temporal consistency
"""

from collections import defaultdict, deque
from datetime import datetime, timedelta

class PlateFilter:
    def __init__(self, min_occurrences=2, time_window=5):
        """
        Args:
            min_occurrences: Minimum times plate must be detected
            time_window: Time window in seconds to consider detections
        """
        self.min_occurrences = min_occurrences
        self.time_window = time_window
        self.plate_history = defaultdict(lambda: deque(maxlen=10))
    
    def should_accept_plate(self, plate_number, confidence, timestamp=None):
        """
        Decide if plate should be accepted based on temporal consistency
        """
        if timestamp is None:
            timestamp = datetime.now()
        
        # Clean the plate number for comparison
        clean_plate = plate_number.replace('-', '')
        
        # Add current detection to history
        self.plate_history[clean_plate].append((timestamp, confidence))
        
        # Get recent detections within time window
        recent_detections = [
            (ts, conf) for ts, conf in self.plate_history[clean_plate]
            if (timestamp - ts).total_seconds() <= self.time_window
        ]
        
        # Check if we have enough occurrences
        if len(recent_detections) >= self.min_occurrences:
            # Calculate average confidence of recent detections
            avg_confidence = sum(conf for _, conf in recent_detections) / len(recent_detections)
            
            # Only accept if average confidence is good
            if avg_confidence >= 0.6:  # Higher threshold for repeated detections
                # Clear history after acceptance to avoid duplicate logging
                self.plate_history[clean_plate].clear()
                return True
        
        return False
    
    def get_plate_frequency(self, plate_number):
        """Get how many times a plate has been detected recently"""
        clean_plate = plate_number.replace('-', '')
        return len(self.plate_history[clean_plate])