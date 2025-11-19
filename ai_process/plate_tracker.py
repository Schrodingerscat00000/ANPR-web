"""
Plate tracking and IN/OUT timing logic
"""

from datetime import datetime, timedelta
from .config import MIN_TIME_BETWEEN_DETECTIONS

class PlateTracker:
    def __init__(self):
        self.detected_plates = {}
        self.min_time_between_detections = MIN_TIME_BETWEEN_DETECTIONS
    
    def should_log_detection(self, plate_number, current_time):
        """
        Determine if a plate detection should be logged
        
        Args:
            plate_number: Detected plate number
            current_time: Current timestamp
            
        Returns:
            tuple: (should_log, is_new_session)
        """
        if plate_number not in self.detected_plates:
            # New plate detection
            self.detected_plates[plate_number] = {
                'last_seen': current_time,
                'in_time': current_time
            }
            return True, True
        
        # Existing plate - check time difference
        last_detection = self.detected_plates[plate_number]
        time_diff = (current_time - last_detection['last_seen']).total_seconds()
        
        if time_diff < self.min_time_between_detections:
            # Update last seen time but don't log
            self.detected_plates[plate_number]['last_seen'] = current_time
            return False, False
        else:
            # New session - update tracking
            self.detected_plates[plate_number] = {
                'last_seen': current_time,
                'in_time': current_time
            }
            return True, False
    
    def get_detection_info(self, plate_number, is_new_session):
        """Get detection information for logging"""
        current_time = datetime.now()
        
        if is_new_session:
            status = 'IN'
            message = f"✅ NEW CAR DETECTED: {plate_number}"
        else:
            status = 'IN'  # Returning car starts new session
            message = f"✅ CAR RETURNED: {plate_number}"
        
        return {
            'plate_number': plate_number,
            'timestamp': current_time,
            'status': status,
            'message': message
        }
    
    def get_stats(self):
        """Get tracking statistics"""
        return {
            'unique_plates': len(self.detected_plates),
            'plates_tracked': list(self.detected_plates.keys())
        }
    
    def reset_tracking(self):
        """Reset plate tracking"""
        self.detected_plates = {}
        print("🔄 Plate tracking reset")