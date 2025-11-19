from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from datetime import datetime, timedelta
import sqlite3
import os
import sys
import os
from werkzeug.utils import secure_filename
#from ai_process.video_processor import VideoANPRProcessor
from ai_process.main_processor import VideoANPRProcessor


# Add current directory to path so imports work
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ai_process.database import ANPRDatabase
from web_app.auth import AuthManager, User

app = Flask(__name__)
app.secret_key = 'anpr-system-secret-key-2024-change-in-production'

# Add this at the top with other imports
import os

# Configuration
MODEL_PATH = "D:/BGIT/Number Plate Detection/trained model/best.pt"

print("🚀 Starting ANPR Web System...")

# Initialize database and auth
try:
    db = ANPRDatabase()
    print("✅ Database initialized")
except Exception as e:
    print(f"❌ Database error: {e}")
    db = None

try:
    auth_manager = AuthManager()
    print("✅ Auth manager initialized")
except Exception as e:
    print(f"❌ Auth manager error: {e}")
    auth_manager = None

# Flask-Login setup
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please log in to access this page.'

@login_manager.user_loader
def load_user(user_id):
    if auth_manager:
        return auth_manager.get_user_by_id(user_id)
    return None

# Add current time to templates
@app.context_processor
def inject_now():
    return {'now': datetime.now()}

@app.route('/')
@login_required
def dashboard():
    if not db:
        return "Database not initialized", 500
    
    stats = db.get_dashboard_stats()
    # Use the new method that includes OUT time
    recent_detections = db.get_recent_detections_with_out_time(10)
    return render_template('dashboard.html', 
                         stats=stats, 
                         detections=recent_detections,
                         current_user=current_user)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        
        print(f"📨 Login attempt: {username}")
        
        if not username or not password:
            return render_template('login.html', error='Please enter both username and password')
        
        if not auth_manager:
            return render_template('login.html', error='Authentication system not available')
        
        user = auth_manager.verify_user(username, password)
        if user:
            print(f"✅ Logging in user: {user.username}")
            login_user(user, remember=True)
            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard'))
        else:
            print("❌ Login failed")
            return render_template('login.html', 
                                 error='Invalid username or password. Use: admin / admin123')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    print(f"👋 Logging out user: {current_user.username}")
    logout_user()
    return redirect(url_for('login'))

@app.route('/search', methods=['GET', 'POST'])
@login_required
def search():
    """Search for vehicles by plate number or date range"""
    if not db:
        return "Database not initialized", 500
    
    if request.method == 'POST':
        search_type = request.form.get('search_type', 'plate')
        
        if search_type == 'plate':
            plate_number = request.form.get('plate_number', '').strip()
            if plate_number:
                vehicle_info = db.get_vehicle_info(plate_number)
                if vehicle_info:
                    return redirect(url_for('vehicle_details', plate_number=plate_number))
                else:
                    return render_template('search.html', 
                                         error=f'No vehicle found with plate: {plate_number}',
                                         current_user=current_user)
            else:
                return render_template('search.html',
                                     error='Please enter a plate number',
                                     current_user=current_user)
        
        elif search_type == 'date':
            start_date = request.form.get('start_date', '')
            end_date = request.form.get('end_date', '')
            
            if start_date and end_date:
                try:
                    # Validate dates
                    datetime.strptime(start_date, '%Y-%m-%d')
                    datetime.strptime(end_date, '%Y-%m-%d')
                    
                    detections = db.get_detections_by_date(start_date, end_date)
                    return render_template('search_results.html',
                                         detections=detections,
                                         start_date=start_date,
                                         end_date=end_date,
                                         current_user=current_user)
                except ValueError:
                    return render_template('search.html',
                                         error='Invalid date format. Use YYYY-MM-DD',
                                         current_user=current_user)
            else:
                return render_template('search.html',
                                     error='Please provide both start and end dates',
                                     current_user=current_user)
    
    return render_template('search.html', current_user=current_user)

@app.route('/vehicle/<plate_number>')
@login_required
def vehicle_details(plate_number):
    """Show vehicle details and history"""
    if not db:
        return "Database not initialized", 500
    
    vehicle_info = db.get_vehicle_info(plate_number)
    
    # Get last 30 days of activity for this vehicle
    detections = db.get_detections_by_date(
        (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d'),
        datetime.now().strftime('%Y-%m-%d')
    )
    detections = [d for d in detections if d.get('plate_number') == plate_number]
    
    return render_template('vehicle_details.html', 
                         vehicle=vehicle_info, 
                         detections=detections,
                         current_user=current_user)

@app.route('/api/detections')
@login_required
def api_detections():
    """API endpoint for detections data"""
    if not db:
        return jsonify({'error': 'Database not available'}), 500
    
    start_date = request.args.get('start_date', datetime.now().strftime('%Y-%m-%d'))
    end_date = request.args.get('end_date', datetime.now().strftime('%Y-%m-%d'))
    
    detections = db.get_detections_by_date(start_date, end_date)
    return jsonify(detections)

@app.route('/api/stats')
@login_required
def api_stats():
    """API endpoint for statistics"""
    if not db:
        return jsonify({'error': 'Database not available'}), 500
    
    stats = db.get_dashboard_stats()
    return jsonify(stats)

@app.route('/api/vehicles')
@login_required
def api_vehicles():
    """API endpoint for vehicles data"""
    if not db:
        return jsonify({'error': 'Database not available'}), 500
    
    vehicles = db.get_all_vehicles()
    return jsonify(vehicles)

@app.route('/live')
@login_required
def live_feed():
    """Live camera feed page"""
    return render_template('live_feed.html', current_user=current_user)

@app.route('/debug-auth')
def debug_auth():
    """Debug page to check authentication status"""
    info = {
        'database_exists': os.path.exists('anpr_system.db'),
        'auth_manager_ready': auth_manager is not None,
        'current_user': str(current_user) if current_user.is_authenticated else 'Not authenticated',
        'tables': []
    }
    
    if info['database_exists']:
        try:
            conn = sqlite3.connect('anpr_system.db')
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            info['tables'] = [row[0] for row in cursor.fetchall()]
            
            cursor.execute("SELECT * FROM users")
            info['users'] = cursor.fetchall()
            conn.close()
        except Exception as e:
            info['database_error'] = str(e)
    
    return f"""
    <h1>Debug Information</h1>
    <pre>{info}</pre>
    <p><a href="/login">Back to Login</a></p>
    """

@app.route('/reset-db')
def reset_db():
    """Reset database (for development only)"""
    if os.path.exists('anpr_system.db'):
        os.remove('anpr_system.db')
        print("🗑️ Database reset")
    
    # Reinitialize
    global db, auth_manager
    try:
        db = ANPRDatabase()
        auth_manager = AuthManager()
        return "✅ Database reset and reinitialized. <a href='/login'>Login</a>"
    except Exception as e:
        return f"❌ Error resetting database: {e}"

# Add after the existing routes

@app.route('/video-processing')
@login_required
def video_processing():
    """Video processing page"""
    return render_template('video_processing.html', current_user=current_user)

@app.route('/api/process-video', methods=['POST'])
@login_required
def api_process_video():
    """API endpoint to process uploaded video"""
    if 'video' not in request.files:
        return jsonify({'error': 'No video file provided'}), 400
    
    video_file = request.files['video']
    if video_file.filename == '':
        return jsonify({'error': 'No video file selected'}), 400
    
    # Create uploads directory if it doesn't exist
    uploads_dir = 'uploads'
    os.makedirs(uploads_dir, exist_ok=True)
    
    # Save uploaded video
    filename = secure_filename(video_file.filename)
    video_path = os.path.join(uploads_dir, filename)
    video_file.save(video_path)
    
    try:
        # Process video with configured model path
        processor = VideoANPRProcessor(MODEL_PATH)
        
        # Process video (this will take time)
        plates_detected = processor.process_video(video_path, process_every_n=3)
        
        return jsonify({
            'success': True,
            'message': f'Video processed successfully. Detected {plates_detected} unique plates.',
            'plates_detected': plates_detected
        })
        
    except Exception as e:
        return jsonify({'error': f'Video processing failed: {str(e)}'}), 500

@app.route('/search-datetime', methods=['GET', 'POST'])
@login_required
def search_datetime():
    """Search by datetime range"""
    if request.method == 'POST':
        start_datetime = request.form.get('start_datetime', '')
        end_datetime = request.form.get('end_datetime', '')
        
        if start_datetime and end_datetime:
            try:
                # Validate datetime format
                datetime.strptime(start_datetime, '%Y-%m-%dT%H:%M')
                datetime.strptime(end_datetime, '%Y-%m-%dT%H:%M')
                
                detections = db.search_detections_by_datetime(start_datetime, end_datetime)
                return render_template('search_datetime_results.html',
                                     detections=detections,
                                     start_datetime=start_datetime,
                                     end_datetime=end_datetime,
                                     current_user=current_user)
            except ValueError:
                return render_template('search_datetime.html',
                                     error='Invalid datetime format. Use YYYY-MM-DDTHH:MM',
                                     current_user=current_user)
        else:
            return render_template('search_datetime.html',
                                 error='Please provide both start and end datetime',
                                 current_user=current_user)
    
    # Set default datetime range (last 24 hours)
    end_time = datetime.now()
    start_time = end_time - timedelta(hours=24)
    
    return render_template('search_datetime.html', 
                         default_start=start_time.strftime('%Y-%m-%dT%H:%M'),
                         default_end=end_time.strftime('%Y-%m-%dT%H:%M'),
                         current_user=current_user)

if __name__ == '__main__':
    print("\n🎯 ANPR Web System Ready!")
    print("📧 Login: admin / admin123")
    print("🌐 URL: http://localhost:5000")
    print("🐛 Debug: http://localhost:5000/debug-auth")
    print("🔄 Reset: http://localhost:5000/reset-db")
    print("-" * 50)
    
    app.run(debug=True, host='0.0.0.0', port=5000)