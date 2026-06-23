Weekly Report System

Flask-based web system.

Features

Authentication & User Management
Report Management
Admin Dashboard
AI-Powered Summarization
Modern UI/UX
- Responsive Bootstrap-based design
- Clean and intuitive interface
- Real-time feedback and notifications
- Mobile-friendly responsive layout

Technology Stack

- Backend: Python Flask
- Database: SQLite with SQLAlchemy ORM
- Frontend: HTML5, CSS3, Bootstrap 5, JavaScript
- AI/ML: Hugging Face Transformers (BART model)
- PDF Generation: ReportLab
- Authentication: Werkzeug security utilities

Quick Start

Option 1: Automated Setup (Windows)
1. Download this repository
2. Double-click `run.bat` to automatically:
   - Install dependencies
   - Set up sample data
   - Start the application
3. Open your browser and go to `http://127.0.0.1:5000`

Option 2: Manual Setup
1. Download this repository
2. Install dependencies:
   pip install -r requirements.txt
3. Run the application in cmd inside the folder location:
   python main.py
5. Open your browser and go to `http://127.0.0.1:5000`

Prerequisites
- Python 3.8 or higher
- pip (Python package installer)

Note: The first time you run the application, it will download the AI model (approximately 1.6GB). This is a one-time download.

Usage Guide
For Regular Users

1. Registration: Create a new account on the registration page
2. Login: Access your dashboard with your credentials
3. Submit Reports: 
   - Write your weekly report in the text area
   - Save as draft for later editing
   - Submit when ready for admin review
4. Manage Reports: View, edit, or delete your report history

For Administrators
1. Login: Use admin credentials to access the admin dashboard
2. View Reports See all submitted reports from all users
3. Search & Filter: Use advanced search to find specific reports
4. Generate Summaries: 
   - Click "Generate Summary" to create AI-powered summaries
   - Export summaries as PDF for sharing
5. User Management: Monitor user activity and report submissions

Intelligent Summarization
The system uses advanced text processing for intelligent report summarization:
- Approach: Keyword-based categorization and pattern recognition
- Categories: Accomplishments, Work in Progress, Issues & Blockers, Upcoming Plans
- Features: Removes duplicates, extracts key points, organizes by importance
- Benefits: Fast, reliable, and doesn't require heavy AI dependencies

File Structure
weekly-report-system/
│
├── main.py                # Main Flask application
├── config.py             # Configuration settings
├── setup.py              # Sample data setup script
├── test_app.py           # Test suite
├── run.bat               # Windows automated setup
├── requirements.txt       # Python dependencies
├── README.md             # This file
├── reports.db            # SQLite database 
│
└── templates/            # HTML templates
    ├── base.html         # Base template with common layout
    ├── index.html        # Home page
    ├── login.html        # Login page
    ├── register.html     # Registration page
    ├── dashboard.html    # User dashboard
    ├── admin_dashboard.html  # Admin dashboard
    ├── edit_report.html  # Report editing page
    └── quarterly_summary.html # AI summary display

Database Schema
Users Table
- id: Primary key
- username: Unique username
- password_hash: Hashed password
- is_admin: Boolean flag for admin privileges
- created_at: Account creation timestamp

Reports Table
- `id`: Primary key
- `user_id`: Foreign key to Users table
- `report_text`: Report content
- `status`: 'draft' or 'submitted'
- `timestamp`: Last modification time
- `created_at`: Report creation time

Configuration
Security Considerations
1. Change Default Credentials: Update admin password immediately
2. Secret Key: Use a strong, random secret key in production
3. HTTPS: Deploy with HTTPS in production environments
4. Database: Consider PostgreSQL or MySQL for production
Troubleshooting
Common Issues

1. AI Model Download Fails:
   - Ensure stable internet connection
   - Check available disk space (need 2GB)
   - Try running: `pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu`
2. Database Errors:
   - Delete `reports.db` and restart the application
   - Check file permissions in the application directory
3. Port Already in Use:
   - Change the port in `main.py`: `app.run(debug=True, port=5001)`
   - Or kill the process using port 5000
4. Import Errors:
   - Ensure virtual environment is activated
   - Reinstall requirements: `pip install -r requirements.txt --force-reinstal
`
Performance Optimization
1. AI Model: First summarization may take 30-60 seconds due to model loading
2. Database: Consider indexing for large datasets
3. Caching: Implement Redis for session storage in production

Test Coverage
- Authentication: Login, logout, registration
- User Management: User creation, role verification
- Report Management: Creation, editing, draft/submit functionality
- Access Control: Admin vs user permissions
- Summarization: Text processing and categorization
- UI Components: Page loading and form submissions

Development

Code Structure
- Models: User and Report classes with SQLAlchemy
- Routes: Organized by functionality (auth, dashboard, admin)
- Templates: Responsive Bootstrap-based UI
- Security: Password hashing, session management, role-based access
- Configuration: Centralized settings in `config.py`
