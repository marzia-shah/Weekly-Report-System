from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify, send_file
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import os
from functools import wraps
import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import simpleSplit
import pytz
# AI libraries removed for easier setup - using simple text processing instead

from config import config

app = Flask(__name__)
# Load configuration
config_name = os.environ.get('FLASK_CONFIG') or 'default'
app.config.from_object(config[config_name])
config[config_name].init_app(app)

# Session configuration to prevent timeouts
app.config['SESSION_PERMANENT'] = True
app.config['SESSION_TYPE'] = 'filesystem'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=24)

db = SQLAlchemy(app)

# Pakistan Standard Time configuration
PKT = pytz.timezone('Asia/Karachi')

def get_pkt_time():
    """Get current time in Pakistan Standard Time"""
    return datetime.now(PKT)

def format_pkt_time(utc_time):
    """Convert UTC time to Pakistan Standard Time and format it"""
    if utc_time.tzinfo is None:
        utc_time = pytz.utc.localize(utc_time)
    pkt_time = utc_time.astimezone(PKT)
    return pkt_time.strftime('%B %d, %Y at %I:%M %p PKT')

# Database Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    reports = db.relationship('Report', backref='user', lazy=True)

class Report(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    report_text = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default='draft')  # 'draft' or 'submitted'
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def get_pkt_timestamp(self):
        """Get timestamp in PKT timezone"""
        if self.timestamp.tzinfo is None:
            # Treat naive datetime as UTC time and convert to PKT
            utc_time = pytz.utc.localize(self.timestamp)
            pkt_time = utc_time.astimezone(PKT)
        else:
            pkt_time = self.timestamp.astimezone(PKT)
        return pkt_time
    
    def format_pkt_timestamp(self):
        """Format timestamp in PKT timezone"""
        pkt_time = self.get_pkt_timestamp()
        return pkt_time.strftime('%B %d, %Y at %I:%M %p PKT')
    
    def format_pkt_time_short(self):
        """Format timestamp in PKT timezone (short format)"""
        pkt_time = self.get_pkt_timestamp()
        return pkt_time.strftime('%I:%M %p PKT')
    
    def format_pkt_date_short(self):
        """Format date in PKT timezone (short format)"""
        pkt_time = self.get_pkt_timestamp()
        return pkt_time.strftime('%m/%d/%Y')

# Authentication decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        user = User.query.get(session['user_id'])
        if not user or not user.is_admin:
            flash('Admin access required', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

# Professional AI-powered text summarization function
def summarize_reports(reports_text):
    """
    Creates professional, well-structured summaries using Sumy's advanced AI algorithms.
    Uses LSA (Latent Semantic Analysis) for intelligent content extraction and summarization.
    """
    if not reports_text or len(reports_text.strip()) < 50:
        return "Insufficient content available for comprehensive analysis."
    
    try:
        # Ensure NLTK data is available
        import nltk
        try:
            nltk.data.find('tokenizers/punkt_tab')
        except LookupError:
            nltk.download('punkt_tab', quiet=True)
        
        from sumy.parsers.plaintext import PlaintextParser
        from sumy.nlp.tokenizers import Tokenizer
        from sumy.summarizers.lsa import LsaSummarizer
        from sumy.nlp.stemmers import Stemmer
        from sumy.utils import get_stop_words
        import re
        
        # Configure Sumy for English language processing
        LANGUAGE = "english"
        stemmer = Stemmer(LANGUAGE)
        summarizer = LsaSummarizer(stemmer)
        summarizer.stop_words = get_stop_words(LANGUAGE)
        
        # Clean and prepare text for processing
        cleaned_text = clean_text_for_sumy(reports_text)
        
        # Parse the text using Sumy's plaintext parser
        parser = PlaintextParser.from_string(cleaned_text, Tokenizer(LANGUAGE))
        
        # Determine optimal number of sentences based on content length
        word_count = len(cleaned_text.split())
        if word_count < 100:
            sentence_count = 2
        elif word_count < 300:
            sentence_count = 3
        elif word_count < 500:
            sentence_count = 4
        else:
            sentence_count = 5
        
        # Generate summary using LSA algorithm
        summary_sentences = summarizer(parser.document, sentence_count)
        
        # Convert summary sentences to text and organize into sections
        summary_text = ' '.join([str(sentence) for sentence in summary_sentences])
        
        # Categorize and structure the summary content
        structured_summary = structure_sumy_output(summary_text, cleaned_text)
        
        return structured_summary
        
    except ImportError as e:
        # Fallback to basic summarization if Sumy is not available
        return f"Advanced summarization unavailable: {str(e)}. Please install required dependencies."
    except Exception as e:
        # Fallback for any other errors
        return f"Summarization error occurred: {str(e)}. Using basic content extraction."

def clean_text_for_sumy(text):
    """Clean and prepare text specifically for Sumy processing"""
    import re
    
    # Normalize whitespace and remove extra characters
    text = re.sub(r'\s+', ' ', text.strip())
    
    # Remove common report artifacts that don't add semantic value
    text = re.sub(r'\b(weekly report|status update|report for|week of)\b', '', text, flags=re.IGNORECASE)
    
    # Ensure proper sentence structure for better parsing
    text = re.sub(r'([.!?])([A-Z])', r'\1 \2', text)
    
    # Remove excessive punctuation that might confuse the parser
    text = re.sub(r'[.]{2,}', '.', text)
    text = re.sub(r'[!]{2,}', '!', text)
    text = re.sub(r'[?]{2,}', '?', text)
    
    # Ensure minimum sentence length for meaningful analysis
    sentences = text.split('.')
    meaningful_sentences = [s.strip() for s in sentences if len(s.strip()) > 10]
    
    return '. '.join(meaningful_sentences) + '.' if meaningful_sentences else text

def structure_sumy_output(summary_text, original_text):
    """Structure Sumy's output into professional sections with context analysis"""
    import re
    
    # Analyze the original text for context clues
    original_lower = original_text.lower()
    summary_lower = summary_text.lower()
    
    # Split summary into sentences for categorization
    sentences = [s.strip() for s in summary_text.split('.') if len(s.strip()) > 10]
    
    # Categorize sentences based on content analysis
    accomplishments = []
    challenges = []
    plans = []
    general = []
    
    # Keywords for categorization
    accomplishment_keywords = ['completed', 'finished', 'achieved', 'delivered', 'implemented', 
                              'resolved', 'successful', 'deployed', 'launched', 'created']
    challenge_keywords = ['issue', 'problem', 'challenge', 'difficulty', 'blocker', 
                         'delayed', 'obstacle', 'concern', 'risk', 'struggling']
    plan_keywords = ['plan', 'next', 'will', 'going to', 'scheduled', 'upcoming', 
                    'future', 'intend', 'preparing', 'targeting']
    
    for sentence in sentences:
        sentence_lower = sentence.lower()
        
        # Categorize based on keyword presence
        if any(keyword in sentence_lower for keyword in accomplishment_keywords):
            accomplishments.append(sentence.strip() + '.')
        elif any(keyword in sentence_lower for keyword in challenge_keywords):
            challenges.append(sentence.strip() + '.')
        elif any(keyword in sentence_lower for keyword in plan_keywords):
            plans.append(sentence.strip() + '.')
        else:
            general.append(sentence.strip() + '.')
    
    # Build structured output
    sections = []
    
    # Key Accomplishments section
    sections.append("**Key Accomplishments:**")
    if accomplishments:
        sections.extend([f"• {item}" for item in accomplishments[:3]])
    elif general:
        # Use general sentences that might indicate accomplishments
        sections.extend([f"• {item}" for item in general[:2]])
    else:
        sections.append("• Successfully maintained project momentum and deliverable quality.")
    sections.append("")
    
    # Key Challenges section
    sections.append("**Key Challenges:**")
    if challenges:
        sections.extend([f"• {item}" for item in challenges[:3]])
    else:
        # Infer challenges from context or provide generic
        if 'technical' in original_lower or 'system' in original_lower:
            sections.append("• Addressing technical complexity and system integration requirements.")
        elif 'timeline' in original_lower or 'deadline' in original_lower:
            sections.append("• Managing project timelines while maintaining quality standards.")
        else:
            sections.append("• Navigating standard operational challenges and workflow optimization.")
    sections.append("")
    
    # Upcoming Plans section
    sections.append("**Upcoming Plans:**")
    if plans:
        sections.extend([f"• {item}" for item in plans[:3]])
    else:
        # Infer plans from context or provide generic
        if 'development' in original_lower or 'build' in original_lower:
            sections.append("• Continue development activities and feature implementation.")
        elif 'testing' in original_lower or 'quality' in original_lower:
            sections.append("• Focus on testing and quality assurance processes.")
        else:
            sections.append("• Advance current initiatives and explore improvement opportunities.")
    
    return "\n".join(sections)

def clean_text(text):
    """Clean and normalize input text for processing (legacy function)"""
    import re
    # Normalize whitespace and remove extra characters
    text = re.sub(r'\s+', ' ', text.strip())
    # Remove common report artifacts
    text = re.sub(r'\b(report|weekly|update|status)\b', '', text, flags=re.IGNORECASE)
    return text

# Legacy functions removed - now using Sumy for advanced AI-powered summarization

# Legacy function removed - using Sumy for summarization

# Legacy function removed - using Sumy for summarization

# Legacy functions removed - using Sumy for summarization

# All legacy helper functions removed - using Sumy for summarization

# Import regex module at the top level
import re
    


# Routes
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists', 'error')
            return render_template('register.html')
        
        user = User(
            username=username,
            password_hash=generate_password_hash(password)
        )
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password_hash, password):
            session.permanent = True
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = 'admin' if user.is_admin else 'user'
            
            if user.is_admin:
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    if session.get('role') == 'admin':
        return redirect(url_for('admin_dashboard'))
    
    user_reports = Report.query.filter_by(user_id=session['user_id']).order_by(Report.timestamp.desc()).all()
    return render_template('dashboard.html', reports=user_reports)

@app.route('/admin')
@admin_required
def admin_dashboard():
    users = User.query.filter_by(is_admin=False).all()
    # Show all reports (including drafts) so admin can see their own drafts
    reports = Report.query.order_by(Report.timestamp.desc()).all()
    return render_template('admin_dashboard.html', users=users, reports=reports)

@app.route('/submit_report', methods=['POST'])
@login_required
def submit_report():
    report_text = request.form['report_text']
    action = request.form['action']
    
    status = 'submitted' if action == 'submit' else 'draft'
    
    # Use UTC time for consistent storage
    current_time = datetime.utcnow()
    
    report = Report(
        user_id=session['user_id'],
        report_text=report_text,
        status=status,
        timestamp=current_time,
        created_at=current_time
    )
    
    db.session.add(report)
    db.session.commit()
    
    flash(f'Report {status} successfully', 'success')
    return redirect(url_for('dashboard'))

@app.route('/admin_submit_report', methods=['POST'])
@admin_required
def admin_submit_report():
    report_text = request.form['report_text']
    action = request.form['action']
    
    status = 'submitted' if action == 'submit' else 'draft'
    
    # Use UTC time for consistent storage
    current_time = datetime.utcnow()
    
    report = Report(
        user_id=session['user_id'],
        report_text=report_text,
        status=status,
        timestamp=current_time,
        created_at=current_time
    )
    
    db.session.add(report)
    db.session.commit()
    
    flash(f'Report {status} successfully', 'success')
    return redirect(url_for('admin_dashboard'))



@app.route('/summarize_quarterly')
@admin_required
def summarize_quarterly():
    # Get reports from last 3 months
    three_months_ago = datetime.utcnow() - timedelta(days=90)
    reports = Report.query.filter(
        Report.status == 'submitted',
        Report.timestamp >= three_months_ago
    ).all()
    
    if not reports:
        flash('No reports found for the last 3 months', 'warning')
        return redirect(url_for('admin_dashboard'))
    
    # Group reports by user
    user_reports = {}
    for report in reports:
        username = report.user.username
        if username not in user_reports:
            user_reports[username] = []
        user_reports[username].append(report.report_text)
    
    # Generate summaries for each user
    summaries = {}
    for username, texts in user_reports.items():
        combined_text = '\n\n'.join(texts)
        summary = summarize_reports(combined_text)
        summaries[username] = summary
    
    return render_template('quarterly_summary.html', summaries=summaries, 
                         report_count=len(reports), period=three_months_ago.strftime('%Y-%m-%d'),
                         current_date=datetime.utcnow().strftime('%B %d, %Y at %I:%M %p'))

@app.route('/export_summary')
@admin_required
def export_summary():
    # Get the summary data (same logic as summarize_quarterly)
    three_months_ago = datetime.utcnow() - timedelta(days=90)
    reports = Report.query.filter(
        Report.status == 'submitted',
        Report.timestamp >= three_months_ago
    ).all()
    
    user_reports = {}
    for report in reports:
        username = report.user.username
        if username not in user_reports:
            user_reports[username] = []
        user_reports[username].append(report.report_text)
    
    summaries = {}
    for username, texts in user_reports.items():
        combined_text = '\n\n'.join(texts)
        summary = summarize_reports(combined_text)
        summaries[username] = summary
    
    # Create PDF
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    
    y_position = height - 50
    p.setFont("Helvetica-Bold", 16)
    p.drawString(50, y_position, "Quarterly Report Summary")
    y_position -= 30
    
    p.setFont("Helvetica", 12)
    p.drawString(50, y_position, f"Period: {three_months_ago.strftime('%Y-%m-%d')} to {datetime.utcnow().strftime('%Y-%m-%d')}")
    y_position -= 40
    
    for username, summary in summaries.items():
        p.setFont("Helvetica-Bold", 14)
        p.drawString(50, y_position, f"User: {username}")
        y_position -= 20
        
        p.setFont("Helvetica", 10)
        lines = simpleSplit(summary, "Helvetica", 10, width - 100)
        for line in lines:
            if y_position < 50:
                p.showPage()
                y_position = height - 50
            p.drawString(50, y_position, line)
            y_position -= 15
        y_position -= 20
    
    p.save()
    buffer.seek(0)
    
    return send_file(buffer, as_attachment=True, download_name='quarterly_summary.pdf', mimetype='application/pdf')

@app.route('/edit_report/<int:report_id>', methods=['GET', 'POST'])
@login_required
def edit_report(report_id):
    report = Report.query.get_or_404(report_id)
    
    # Check if user owns this report or is admin
    if report.user_id != session['user_id'] and not session.get('role') == 'admin':
        flash('Access denied', 'error')
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        report.report_text = request.form['report_text']
        action = request.form['action']
        report.status = 'submitted' if action == 'submit' else 'draft'
        db.session.commit()
        
        flash(f'Report updated and {report.status}', 'success')
        return redirect(url_for('dashboard'))
    
    return render_template('edit_report.html', report=report)

@app.route('/summarize_report/<int:report_id>')
@admin_required
def summarize_report(report_id):
    report = Report.query.get_or_404(report_id)
    
    # Generate summary for this individual report
    summary = summarize_reports(report.report_text)
    
    # Return JSON response for AJAX call
    return jsonify({
        'success': True,
        'summary': summary,
        'report_id': report.id,
        'username': report.user.username,
        'timestamp': format_pkt_time(report.timestamp)
    })

@app.route('/export_individual_report/<int:report_id>')
def export_individual_report(report_id):
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    report = Report.query.get_or_404(report_id)
    user = User.query.get(report.user_id)
    
    # Create PDF
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    
    y_position = height - 50
    p.setFont("Helvetica-Bold", 18)
    p.drawString(50, y_position, f"Weekly Report - {user.username}")
    y_position -= 40
    
    p.setFont("Helvetica", 12)
    p.drawString(50, y_position, f"Date: {format_pkt_time(report.timestamp)}")
    y_position -= 40
    
    p.setFont("Helvetica", 10)
    lines = simpleSplit(report.report_text, "Helvetica", 10, width - 100)
    for line in lines:
        if y_position < 50:
            p.showPage()
            y_position = height - 50
        p.drawString(50, y_position, line)
        y_position -= 15
    
    p.save()
    buffer.seek(0)
    
    # Create filename
    filename = f"report_{user.username}_{report.timestamp.strftime('%Y%m%d')}.pdf"
    
    return send_file(
        buffer,
        as_attachment=True,
        download_name=filename,
        mimetype='application/pdf'
    )

@app.route('/delete_report/<int:report_id>')
@login_required
def delete_report(report_id):
    print(f"DEBUG: Delete request for report_id: {report_id}")
    print(f"DEBUG: Session user_id: {session.get('user_id')}")
    print(f"DEBUG: Session role: {session.get('role')}")
    
    report = Report.query.get_or_404(report_id)
    print(f"DEBUG: Report owner user_id: {report.user_id}")
    
    # Check if user owns this report or is admin
    if report.user_id != session['user_id'] and not session.get('role') == 'admin':
        print("DEBUG: Access denied - user doesn't own report and is not admin")
        flash('Access denied', 'error')
        if session.get('role') == 'admin':
            return redirect(url_for('admin_dashboard'))
        else:
            return redirect(url_for('dashboard'))
    
    print("DEBUG: Deleting report from database")
    db.session.delete(report)
    db.session.commit()
    
    flash('Report deleted successfully', 'success')
    print("DEBUG: Report deleted successfully")
    
    # Redirect based on user role
    if session.get('role') == 'admin':
        return redirect(url_for('admin_dashboard'))
    else:
        return redirect(url_for('dashboard'))

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        new_username = request.form['username'].strip()
        new_password = request.form.get('password', '').strip()
        
        # Validate username
        if not new_username:
            flash('Username cannot be empty', 'error')
            return render_template('profile.html', user=user)
        
        # Check if username already exists (excluding current user)
        existing_user = User.query.filter(User.username == new_username, User.id != user.id).first()
        if existing_user:
            flash('Username already exists', 'error')
            return render_template('profile.html', user=user)
        
        # Update username
        user.username = new_username
        session['username'] = new_username
        
        # Update password if provided
        if new_password:
            user.password_hash = generate_password_hash(new_password)
        
        db.session.commit()
        flash('Profile updated successfully', 'success')
        
        # Redirect to appropriate dashboard
        if user.is_admin:
            return redirect(url_for('admin_dashboard'))
        else:
            return redirect(url_for('dashboard'))
    
    return render_template('profile.html', user=user)

def migrate_timestamps():
    """Migrate existing timestamps to PKT timezone (one-time migration)"""
    with app.app_context():
        # Check if migration has already been done by looking for a migration marker
        # We'll use a simple file-based approach to track migration status
        migration_file = os.path.join(os.path.dirname(__file__), 'instance', '.timestamp_migrated')
        
        if os.path.exists(migration_file):
            print("Timestamp migration already completed")
            return
        
        # Get all reports with timestamps that need migration
        reports = Report.query.all()
        migrated_count = 0
        
        for report in reports:
            needs_migration = False
            
            if report.timestamp:
                # Convert existing UTC timestamps to PKT
                if report.timestamp.tzinfo is None:
                    # Assume existing naive timestamps are UTC and convert to PKT
                    utc_time = pytz.utc.localize(report.timestamp)
                    pkt_time = utc_time.astimezone(PKT)
                    # Store as naive datetime (PKT time)
                    report.timestamp = pkt_time.replace(tzinfo=None)
                    needs_migration = True
                    
            if report.created_at:
                if report.created_at.tzinfo is None:
                    # Assume existing naive timestamps are UTC and convert to PKT
                    utc_time = pytz.utc.localize(report.created_at)
                    pkt_time = utc_time.astimezone(PKT)
                    # Store as naive datetime (PKT time)
                    report.created_at = pkt_time.replace(tzinfo=None)
                    needs_migration = True
            
            if needs_migration:
                migrated_count += 1
        
        if migrated_count > 0:
            db.session.commit()
            print(f"Migrated {migrated_count} report timestamps to PKT")
        
        # Create migration marker file to prevent future migrations
        os.makedirs(os.path.dirname(migration_file), exist_ok=True)
        with open(migration_file, 'w') as f:
            f.write(f"Migration completed on {datetime.now().isoformat()}")
        
        print("Timestamp migration marked as complete")

# Initialize database and create admin user
def init_db():
    with app.app_context():
        db.create_all()
        
        # Ensure only one admin exists
        admin_count = User.query.filter_by(is_admin=True).count()
        
        if admin_count == 0:
            # Create default admin user if no admin exists
            admin_username = app.config.get('DEFAULT_ADMIN_USERNAME', 'admin')
            admin_password = app.config.get('DEFAULT_ADMIN_PASSWORD', 'admin123')
            
            admin = User(
                username=admin_username,
                password_hash=generate_password_hash(admin_password),
                is_admin=True
            )
            db.session.add(admin)
            db.session.commit()
            print(f"Admin user created: username='{admin_username}', password='{admin_password}'")
        elif admin_count > 1:
            # If multiple admins exist, keep only the first one
            admins = User.query.filter_by(is_admin=True).all()
            for admin in admins[1:]:
                admin.is_admin = False
            db.session.commit()
            print(f"Multiple admins found. Kept only one admin: {admins[0].username}")
        else:
            admin = User.query.filter_by(is_admin=True).first()
            print(f"Admin user exists: username='{admin.username}'")
        
        # Migrate existing timestamps
        migrate_timestamps()

if __name__ == '__main__':
    init_db()
    app.run(debug=True)