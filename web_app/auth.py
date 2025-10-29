from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
from flask_login import UserMixin

class User(UserMixin):
    def __init__(self, user_id, username, role, full_name):
        self.id = user_id
        self.username = username
        self.role = role
        self.full_name = full_name

    def __repr__(self):
        return f"<User {self.username}>"

class AuthManager:
    def __init__(self, db_path='anpr_system.db'):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize database and admin user"""
        print("🔧 Initializing database...")
        
        # Create directory if it doesn't exist
        os.makedirs(os.path.dirname(self.db_path) if os.path.dirname(self.db_path) else '.', exist_ok=True)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create users table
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
        
        # Check if admin exists
        cursor.execute('SELECT id FROM users WHERE username = ?', ('admin',))
        admin_exists = cursor.fetchone()
        
        if not admin_exists:
            password_hash = generate_password_hash('admin123')
            cursor.execute('''
                INSERT INTO users (username, password_hash, full_name, role)
                VALUES (?, ?, ?, ?)
            ''', ('admin', password_hash, 'System Administrator', 'admin'))
            print("✅ Admin user created: username='admin', password='admin123'")
        else:
            print("✅ Admin user already exists")
        
        conn.commit()
        conn.close()
    
    def verify_user(self, username, password):
        """Verify user credentials"""
        print(f"🔐 Verifying user: {username}")
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, username, password_hash, role, full_name 
            FROM users 
            WHERE username = ? AND is_active = 1
        ''', (username,))
        
        user_data = cursor.fetchone()
        conn.close()
        
        if user_data:
            user_id, db_username, password_hash, role, full_name = user_data
            print(f"📋 User found: {db_username}, checking password...")
            
            if check_password_hash(password_hash, password):
                print("✅ Password verified successfully!")
                return User(user_id, db_username, role, full_name)
            else:
                print("❌ Password verification failed!")
        else:
            print("❌ User not found or inactive")
        
        return None
    
    def get_user_by_id(self, user_id):
        """Get user by ID"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, username, password_hash, role, full_name 
            FROM users WHERE id = ?
        ''', (user_id,))
        
        user_data = cursor.fetchone()
        conn.close()
        
        if user_data:
            user_id, username, password_hash, role, full_name = user_data
            return User(user_id, username, role, full_name)
        return None