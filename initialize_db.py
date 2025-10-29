#!/usr/bin/env python3
"""
Database initialization script for ANPR System
"""

from ai_process.database import ANPRDatabase
from web_app.auth import AuthManager

def initialize_system():
    print("🔧 Initializing ANPR System Database...")
    
    # Initialize database
    db = ANPRDatabase()
    print("✅ Database tables created")
    
    # Initialize authentication
    auth = AuthManager()
    print("✅ Admin user created")
    
    # Add sample vehicle data
    sample_vehicles = [
        {
            'plate_number': '12-3456',
            'owner_name': 'John Doe',
            'department': 'IT',
            'designation': 'Software Engineer',
            'phone_number': '01712345678',
            'vehicle_type': 'Sedan',
            'vehicle_model': 'Toyota Corolla',
            'vehicle_color': 'White'
        },
        {
            'plate_number': '11-2233',
            'owner_name': 'Jane Smith',
            'department': 'HR',
            'designation': 'HR Manager',
            'phone_number': '01787654321',
            'vehicle_type': 'SUV',
            'vehicle_model': 'Honda CR-V',
            'vehicle_color': 'Black'
        },
        {
            'plate_number': '33-4455',
            'owner_name': 'Mike Johnson',
            'department': 'Finance',
            'designation': 'Accountant',
            'phone_number': '01755556666',
            'vehicle_type': 'Hatchback',
            'vehicle_model': 'Suzuki Swift',
            'vehicle_color': 'Red'
        }
    ]
    
    for vehicle in sample_vehicles:
        db.add_vehicle_info(**vehicle)
        print(f"✅ Added vehicle: {vehicle['plate_number']}")
    
    print("\n🎉 System initialization completed!")
    print("📧 Login credentials: admin / admin123")
    print("🌐 Run: python run_web.py to start the web server")

if __name__ == '__main__':
    initialize_system()