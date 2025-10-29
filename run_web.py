from web_app.app import app

if __name__ == '__main__':
    print("Starting ANPR Web System...")
    print("Access the system at: http://localhost:5000")
    print("Default credentials: admin / admin123")
    
    app.run(debug=True, host='0.0.0.0', port=5000)