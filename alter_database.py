import sqlite3

def alter_database():
    conn = sqlite3.connect('anpr_system.db')
    cursor = conn.cursor()
    
    try:
        # Add source column if it doesn't exist
        cursor.execute("PRAGMA table_info(plate_detections)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'source' not in columns:
            cursor.execute('ALTER TABLE plate_detections ADD COLUMN source TEXT DEFAULT "live"')
            print("✅ Added 'source' column to plate_detections table")
        else:
            print("✅ 'source' column already exists")
        
        conn.commit()
        print("✅ Database schema updated successfully")
        
    except Exception as e:
        print(f"❌ Error updating database: {e}")
    
    conn.close()

if __name__ == '__main__':
    alter_database()