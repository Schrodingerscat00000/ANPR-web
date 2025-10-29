#!/usr/bin/env python3
"""
Debug script to check authentication issues
"""

import sqlite3
from werkzeug.security import check_password_hash

def check_database():
    print("🔍 Checking database and authentication...")
    
    try:
        # Connect to database
        conn = sqlite3.connect('anpr_system.db')
        cursor = conn.cursor()
        
        # Check if users table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
        users_table = cursor.fetchone()
        
        if not users_table:
            print("❌ Users table doesn't exist!")
            return False
        
        print("✅ Users table exists")
        
        # Check admin user
        cursor.execute("SELECT * FROM users WHERE username = 'admin'")
        admin_user = cursor.fetchone()
        
        if not admin_user:
            print("❌ Admin user doesn't exist!")
            return False
        
        print("✅ Admin user exists:")
        print(f"   ID: {admin_user[0]}")
        print(f"   Username: {admin_user[1]}")
        print(f"   Password Hash: {admin_user[2][:50]}...")
        print(f"   Full Name: {admin_user[3]}")
        print(f"   Role: {admin_user[4]}")
        
        # Test password verification
        test_password = 'admin123'
        password_hash = admin_user[2]
        is_valid = check_password_hash(password_hash, test_password)
        
        print(f"🔐 Password verification: {'✅ SUCCESS' if is_valid else '❌ FAILED'}")
        
        conn.close()
        return is_valid
        
    except Exception as e:
        print(f"❌ Database error: {e}")
        return False

def recreate_admin():
    """Force recreate admin user"""
    print("\n🛠️  Recreating admin user...")
    
    import sqlite3
    from werkzeug.security import generate_password_hash
    
    conn = sqlite3.connect('anpr_system.db')
    cursor = conn.cursor()
    
    # Delete existing admin user
    cursor.execute("DELETE FROM users WHERE username = 'admin'")
    
    # Create new admin user
    password_hash = generate_password_hash('admin123')
    cursor.execute('''
        INSERT INTO users (username, password_hash, full_name, role)
        VALUES (?, ?, ?, ?)
    ''', ('admin', password_hash, 'System Administrator', 'admin'))
    
    conn.commit()
    conn.close()
    
    print("✅ Admin user recreated with password: admin123")

if __name__ == '__main__':
    print("ANPR System - Authentication Debug")
    print("=" * 50)
    
    if not check_database():
        print("\nAttempting to fix...")
        recreate_admin()
        print("\nChecking again...")
        check_database()