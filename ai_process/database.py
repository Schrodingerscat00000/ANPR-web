import sqlite3
import pandas as pd
from datetime import datetime
import json
import os

class ANPRDatabase:
    def __init__(self, db_path='anpr_system.db'):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize database tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Plate detections table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS plate_detections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                plate_number TEXT NOT NULL,
                confidence REAL,
                in_time DATETIME,
                out_time DATETIME,
                duration_minutes REAL,
                status TEXT,
                image_path TEXT,
                source TEXT DEFAULT 'live',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Vehicle information table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS vehicle_info (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                plate_number TEXT UNIQUE NOT NULL,
                owner_name TEXT,
                department TEXT,
                designation TEXT,
                phone_number TEXT,
                vehicle_type TEXT,
                vehicle_model TEXT,
                vehicle_color TEXT,
                is_authorized BOOLEAN DEFAULT 1,
                notes TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Users table for web authentication
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name TEXT,
                role TEXT DEFAULT 'user',
                is_active BOOLEAN DEFAULT 1,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Video processing jobs table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS video_jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_path TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                total_frames INTEGER,
                processed_frames INTEGER,
                plates_detected INTEGER,
                start_time DATETIME,
                end_time DATETIME,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Insert default admin user
        try:
            from werkzeug.security import generate_password_hash
            password_hash = generate_password_hash('admin123')
            cursor.execute('''
                INSERT OR IGNORE INTO users (username, password_hash, full_name, role)
                VALUES (?, ?, ?, ?)
            ''', ('admin', password_hash, 'System Administrator', 'admin'))
        except:
            pass
        
        conn.commit()
        conn.close()
    
    def add_plate_detection(self, plate_number, confidence, in_time, out_time=None, 
                          duration_minutes=None, status='IN', source='video', image_path=None):
        """Add plate detection to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO plate_detections 
            (plate_number, confidence, in_time, out_time, duration_minutes, status, source, image_path)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (plate_number, confidence, in_time, out_time, duration_minutes, status, source, image_path))
        
        conn.commit()
        conn.close()
        return cursor.lastrowid
    
    def update_plate_out_time(self, plate_number, out_time):
        """Update OUT time for a plate detection"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE plate_detections 
            SET out_time = ?, duration_minutes = ROUND((JULIANDAY(?) - JULIANDAY(in_time)) * 24 * 60, 2)
            WHERE plate_number = ? AND out_time IS NULL
            ORDER BY in_time DESC LIMIT 1
        ''', (out_time, out_time, plate_number))
        
        conn.commit()
        conn.close()
    
    def get_recent_detections_with_out_time(self, limit=10):
        """Get recent detections including OUT time"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT d.*, v.owner_name, v.department, v.designation
            FROM plate_detections d
            LEFT JOIN vehicle_info v ON d.plate_number = v.plate_number
            ORDER BY d.in_time DESC LIMIT ?
        ''', (limit,))
        
        results = cursor.fetchall()
        columns = [description[0] for description in cursor.description]
        
        conn.close()
        return [dict(zip(columns, row)) for row in results]
    
    def search_detections_by_datetime(self, start_datetime, end_datetime):
        """Search detections by datetime range"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT d.*, v.owner_name, v.department, v.designation
            FROM plate_detections d
            LEFT JOIN vehicle_info v ON d.plate_number = v.plate_number
            WHERE d.in_time BETWEEN ? AND ?
            ORDER BY d.in_time DESC
        ''', (start_datetime, end_datetime))
        
        results = cursor.fetchall()
        columns = [description[0] for description in cursor.description]
        
        conn.close()
        return [dict(zip(columns, row)) for row in results]
    
    # Keep all other existing methods (get_vehicle_info, get_all_vehicles, etc.)
    # ... [previous methods remain the same] ...
    
    def add_vehicle_info(self, plate_number, owner_name, department, designation, 
                        phone_number, vehicle_type, vehicle_model, vehicle_color, notes=""):
        """Add vehicle information to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO vehicle_info 
            (plate_number, owner_name, department, designation, phone_number, 
             vehicle_type, vehicle_model, vehicle_color, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (plate_number, owner_name, department, designation, phone_number,
              vehicle_type, vehicle_model, vehicle_color, notes))
        
        conn.commit()
        conn.close()
    
    def get_vehicle_info(self, plate_number):
        """Get vehicle information by plate number"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM vehicle_info WHERE plate_number = ?
        ''', (plate_number,))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            columns = [description[0] for description in cursor.description]
            return dict(zip(columns, result))
        return None
    
    def get_all_vehicles(self):
        """Get all vehicle information"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM vehicle_info ORDER BY owner_name')
        results = cursor.fetchall()
        columns = [description[0] for description in cursor.description]
        
        conn.close()
        return [dict(zip(columns, row)) for row in results]
    
    def get_detections_by_date(self, start_date, end_date):
        """Get detections within date range"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT d.*, v.owner_name, v.department, v.designation
            FROM plate_detections d
            LEFT JOIN vehicle_info v ON d.plate_number = v.plate_number
            WHERE DATE(d.in_time) BETWEEN ? AND ?
            ORDER BY d.in_time DESC
        ''', (start_date, end_date))
        
        results = cursor.fetchall()
        columns = [description[0] for description in cursor.description]
        
        conn.close()
        return [dict(zip(columns, row)) for row in results]
    
    def get_recent_detections(self, limit=50):
        """Get recent detections"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT d.*, v.owner_name, v.department, v.designation
            FROM plate_detections d
            LEFT JOIN vehicle_info v ON d.plate_number = v.plate_number
            ORDER BY d.in_time DESC LIMIT ?
        ''', (limit,))
        
        results = cursor.fetchall()
        columns = [description[0] for description in cursor.description]
        
        conn.close()
        return [dict(zip(columns, row)) for row in results]
    
    def get_dashboard_stats(self):
        """Get statistics for dashboard"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        stats = {}
        
        # Total unique vehicles
        cursor.execute('SELECT COUNT(DISTINCT plate_number) FROM plate_detections')
        stats['total_vehicles'] = cursor.fetchone()[0]
        
        # Today's entries
        cursor.execute('SELECT COUNT(*) FROM plate_detections WHERE DATE(in_time) = DATE("now")')
        stats['today_entries'] = cursor.fetchone()[0]
        
        # Active vehicles today
        cursor.execute('SELECT COUNT(DISTINCT plate_number) FROM plate_detections WHERE DATE(in_time) = DATE("now")')
        stats['active_today'] = cursor.fetchone()[0]
        
        # Total registered vehicles
        cursor.execute('SELECT COUNT(*) FROM vehicle_info')
        stats['registered_vehicles'] = cursor.fetchone()[0]
        
        conn.close()
        return stats