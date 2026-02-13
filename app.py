from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from models.database import db, User, Attendance, Leave
from models.face_recognizer import FaceRecognizer
from datetime import datetime, timedelta, date
import os
import cv2
from flask_socketio import SocketIO, emit
from flask_socketio import SocketIO, emit, join_room, leave_room
from flask import session  # Required for SocketIO auth
from models.database import User

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-change-in-production'

# SQL Server Configuration
SERVER_NAME = 'DESKTOP-BUGKGO7'
DATABASE_NAME = 'smart_attendance'
app.config['SQLALCHEMY_DATABASE_URI'] = f'mssql+pyodbc://{SERVER_NAME}/{DATABASE_NAME}?driver=ODBC+Driver+17+for+SQL+Server&trusted_connection=yes'

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/images/known_faces'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Initialize extensions
db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
recognizer = FaceRecognizer()
# Initialize SocketIO for real-time updates
socketio = SocketIO(app, cors_allowed_origins="*")

# Create database tables
with app.app_context():
    db.create_all()

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# ========== HELPER: Get Indian Holidays Dynamically ==========
def get_indian_holidays(current_date):
    """Return holidays for current year and next year based on current date"""
    current_year = current_date.year
    next_year = current_year + 1
    
    # Indian Public Holidays for current and next year (static data with dynamic years)
    holidays_data = [
        # ===== CURRENT YEAR HOLIDAYS =====
        {'date': f'{current_year}-01-14', 'name': 'Makar Sankranti', 'description': 'Harvest festival celebrated across India'},
        {'date': f'{current_year}-01-26', 'name': 'Republic Day', 'description': 'National holiday - Constitution adoption'},
        {'date': f'{current_year}-03-08', 'name': 'Maha Shivaratri', 'description': 'Hindu festival for Lord Shiva'},
        {'date': f'{current_year}-03-13', 'name': 'Holi', 'description': 'Festival of Colors celebrating spring'},
        {'date': f'{current_year}-04-03', 'name': 'Good Friday', 'description': 'Christian observance of crucifixion'},
        {'date': f'{current_year}-04-14', 'name': 'Dr. Babasaheb Ambedkar Jayanti', 'description': 'B.R. Ambedkar\'s birthday'},
        {'date': f'{current_year}-04-14', 'name': 'Tamil New Year (Puthandu)', 'description': 'Tamil New Year celebration'},
        {'date': f'{current_year}-04-14', 'name': 'Vishu', 'description': 'Malayali New Year'},
        {'date': f'{current_year}-04-14', 'name': 'Baisakhi', 'description': 'Punjabi New Year & harvest festival'},
        {'date': f'{current_year}-05-01', 'name': 'May Day / Labour Day', 'description': 'International Workers\' Day'},
        {'date': f'{current_year}-05-04', 'name': 'Eid al-Fitr', 'description': 'End of Ramadan celebrations'},
        {'date': f'{current_year}-07-18', 'name': 'Muharram', 'description': 'Islamic New Year'},
        {'date': f'{current_year}-08-15', 'name': 'Independence Day', 'description': 'Freedom from British rule'},
        {'date': f'{current_year}-09-03', 'name': 'Janmashtami', 'description': 'Lord Krishna\'s birth celebration'},
        {'date': f'{current_year}-09-25', 'name': 'Ganesh Chaturthi', 'description': 'Lord Ganesha festival'},
        {'date': f'{current_year}-10-02', 'name': 'Gandhi Jayanti', 'description': 'Mahatma Gandhi\'s birthday'},
        {'date': f'{current_year}-10-19', 'name': 'Durga Puja', 'description': 'Goddess Durga celebration'},
        {'date': f'{current_year}-10-20', 'name': 'Dussehra', 'description': 'Victory of good over evil'},
        {'date': f'{current_year}-11-12', 'name': 'Diwali', 'description': 'Festival of Lights'},
        {'date': f'{current_year}-11-13', 'name': 'Govardhan Puja', 'description': 'Day after Diwali'},
        {'date': f'{current_year}-11-14', 'name': 'Bhai Dooj', 'description': 'Brother-sister bond celebration'},
        {'date': f'{current_year}-11-26', 'name': 'Guru Nanak Jayanti', 'description': 'Sikh Guru Nanak Dev\'s birthday'},
        {'date': f'{current_year}-12-25', 'name': 'Christmas', 'description': 'Jesus Christ\'s birth celebration'},
        
        # ===== NEXT YEAR HOLIDAYS =====
        {'date': f'{next_year}-01-14', 'name': 'Makar Sankranti', 'description': 'Harvest festival'},
        {'date': f'{next_year}-01-26', 'name': 'Republic Day', 'description': 'National holiday'},
        {'date': f'{next_year}-02-26', 'name': 'Maha Shivaratri', 'description': 'Lord Shiva festival'},
        {'date': f'{next_year}-03-05', 'name': 'Holi', 'description': 'Festival of Colors'},
        {'date': f'{next_year}-04-02', 'name': 'Good Friday', 'description': 'Christian observance'},
        {'date': f'{next_year}-04-14', 'name': 'Dr. Babasaheb Ambedkar Jayanti', 'description': 'Constitution architect\'s birthday'},
        {'date': f'{next_year}-04-14', 'name': 'Tamil New Year (Puthandu)', 'description': 'Tamil New Year'},
        {'date': f'{next_year}-04-14', 'name': 'Vishu', 'description': 'Malayali New Year'},
        {'date': f'{next_year}-04-14', 'name': 'Baisakhi', 'description': 'Punjabi New Year'},
        {'date': f'{next_year}-05-01', 'name': 'May Day / Labour Day', 'description': 'Workers\' Day'},
        {'date': f'{next_year}-05-23', 'name': 'Eid al-Fitr', 'description': 'End of Ramadan'},
        {'date': f'{next_year}-07-07', 'name': 'Muharram', 'description': 'Islamic New Year'},
        {'date': f'{next_year}-08-15', 'name': 'Independence Day', 'description': 'National holiday'},
        {'date': f'{next_year}-08-23', 'name': 'Janmashtami', 'description': 'Krishna\'s birth'},
        {'date': f'{next_year}-09-15', 'name': 'Ganesh Chaturthi', 'description': 'Ganesha festival'},
        {'date': f'{next_year}-10-02', 'name': 'Gandhi Jayanti', 'description': 'Gandhi\'s birthday'},
        {'date': f'{next_year}-10-09', 'name': 'Durga Puja', 'description': 'Durga celebration'},
        {'date': f'{next_year}-10-11', 'name': 'Dussehra', 'description': 'Good vs evil victory'},
        {'date': f'{next_year}-11-01', 'name': 'Diwali', 'description': 'Festival of Lights'},
        {'date': f'{next_year}-11-02', 'name': 'Govardhan Puja', 'description': 'Post-Diwali'},
        {'date': f'{next_year}-11-03', 'name': 'Bhai Dooj', 'description': 'Sibling celebration'},
        {'date': f'{next_year}-11-15', 'name': 'Guru Nanak Jayanti', 'description': 'Sikh Guru\'s birthday'},
        {'date': f'{next_year}-12-25', 'name': 'Christmas', 'description': 'Christian holiday'}
    ]
    
    # Convert to date objects and filter valid holidays
    holidays_list = []
    for h in holidays_data:
        try:
            h_date = datetime.strptime(h['date'], '%Y-%m-%d').date()
            h_copy = h.copy()
            h_copy['date'] = h_date
            holidays_list.append(h_copy)
        except ValueError:
            continue
    
    # Sort by date
    holidays_list.sort(key=lambda x: x['date'])
    return holidays_list

# ========== ROUTES ==========

@app.route('/')
def index():
    if current_user.is_authenticated:
        # Redirect to appropriate dashboard based on role
        if current_user.role == 'admin':
            return redirect(url_for('admin_dashboard'))
        else:
            return redirect(url_for('dashboard'))
    else:
        return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            flash('Logged in successfully!', 'success')
            # Redirect to role-specific dashboard
            if user.role == 'admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out', 'info')
    return redirect(url_for('index'))

# ========== ADMIN DASHBOARD ==========
@app.route('/admin-dashboard')
@login_required
def admin_dashboard():
    if current_user.role != 'admin':
        flash('Access denied. Admins only.', 'danger')
        return redirect(url_for('dashboard'))
    
    today = datetime.now().date()
    month_start = today.replace(day=1)
    
    # Get all employees (exclude admins)
    employees = User.query.filter_by(role='employee').all()
    total_employees = len(employees)
    
    # Today's attendance records
    today_attendance = Attendance.query.filter_by(date=today).all()
    attendance_dict = {att.user_id: att for att in today_attendance}
    
    # Today's leaves (approved or pending covering today)
    today_leaves = Leave.query.filter(
        Leave.start_date <= today,
        Leave.end_date >= today,
        Leave.status.in_(['Approved', 'Pending'])
    ).all()
    leave_dict = {leave.user_id: leave for leave in today_leaves}
    
    # Statistics
    present_count = sum(1 for att in today_attendance 
                       if att.status in ['Present', 'Late'] and att.user_id in [e.id for e in employees])
    on_leave_count = len(today_leaves)
    absent_count = total_employees - (present_count + on_leave_count)
    pending_leaves_count = Leave.query.filter_by(status='Pending').count()
    
    # Employee status list for table
    employee_status_list = []
    for employee in employees:
        status = 'Absent'
        check_in = None
        check_out = None
        leave = None
        
        if employee.id in attendance_dict:
            att = attendance_dict[employee.id]
            if att.status == 'Present':
                status = 'Present'
            elif att.status == 'Late':
                status = 'Late'
            check_in = att.check_in
            check_out = att.check_out
        
        if employee.id in leave_dict:
            leave = leave_dict[employee.id]
            status = f"On Leave ({leave.status})"
        
        employee_status_list.append({
            'employee': employee,
            'status': status,
            'check_in': check_in,
            'check_out': check_out,
            'leave': leave
        })
    
    # Monthly statistics
    monthly_attendance = Attendance.query.filter(
        Attendance.date >= month_start,
        Attendance.user_id.in_([e.id for e in employees])
    ).all()
    
    total_work_seconds = sum(
        (att.check_out - att.check_in).total_seconds() 
        for att in monthly_attendance 
        if att.check_out and att.check_in
    )
    total_hours = round(total_work_seconds / 3600, 1)
    
    # Get holidays for calendar
    all_holidays = get_indian_holidays(today)
    upcoming_holidays = [h for h in all_holidays if h['date'] >= today][:5]
    
    return render_template('admin_dashboard.html',
                         today=today,
                         total_employees=total_employees,
                         present_count=present_count,
                         absent_count=absent_count,
                         on_leave_count=on_leave_count,
                         pending_leaves_count=pending_leaves_count,
                         employee_status_list=employee_status_list,
                         total_hours=total_hours,
                         upcoming_holidays=upcoming_holidays,
                         all_holidays=all_holidays,
                         current_year=today.year)

# ========== EMPLOYEE DASHBOARD ==========
@app.route('/dashboard')
@login_required
def dashboard():
    # Redirect admins to admin dashboard
    if current_user.role == 'admin':
        return redirect(url_for('admin_dashboard'))
    
    today = datetime.now().date()
    
    # Today's attendance
    today_attendance = Attendance.query.filter(
        Attendance.user_id == current_user.id,
        Attendance.date == today
    ).first()
    
    # Monthly stats
    month_start = today.replace(day=1)
    monthly_records = Attendance.query.filter(
        Attendance.user_id == current_user.id,
        Attendance.date >= month_start
    ).all()
    
    # Calculate total work hours this month
    total_seconds = 0
    for record in monthly_records:
        if record.check_out and record.check_in:
            total_seconds += (record.check_out - record.check_in).total_seconds()
    total_hours = round(total_seconds / 3600, 1)
    
    # Calculate attendance percentage
    total_days = today.day
    present_days = len([r for r in monthly_records if r.status != 'Leave'])
    attendance_pct = round((present_days / total_days * 100), 1) if total_days > 0 else 0
    
    # Calculate worked hours today
    worked_hours = "00:00"
    worked_hours_float = 0
    if today_attendance and today_attendance.check_in and today_attendance.check_out:
        diff = today_attendance.check_out - today_attendance.check_in
        hours = diff.seconds // 3600
        minutes = (diff.seconds % 3600) // 60
        worked_hours = f"{hours}h {minutes}m"
        worked_hours_float = diff.seconds / 3600
    
    # GET REAL LEAVE DATA FROM DATABASE
    my_leaves = Leave.query.filter_by(user_id=current_user.id).order_by(Leave.applied_on.desc()).all()
    pending_leaves_count = Leave.query.filter_by(user_id=current_user.id, status='Pending').count()
    approved_leaves_count = Leave.query.filter_by(user_id=current_user.id, status='Approved').count()
    
    # Leave balance
    leave_balance = {
        'sick': 10,
        'casual': 7,
        'earned': 15,
        'emergency': 3
    }
    
    # GET INDIAN HOLIDAYS DYNAMICALLY
    all_holidays = get_indian_holidays(today)
    upcoming_holidays = [h for h in all_holidays if h['date'] >= today][:5]
    current_year = today.year
    
    return render_template('dashboard.html', 
                         today_attendance=today_attendance,
                         monthly_records=monthly_records,
                         total_work_hours=total_hours,
                         attendance_percentage=attendance_pct,
                         worked_hours=worked_hours,
                         worked_hours_float=worked_hours_float,
                         leave_balance=leave_balance,
                         pending_leaves_count=pending_leaves_count,
                         approved_leaves_count=approved_leaves_count,
                         upcoming_holidays=upcoming_holidays,
                         all_holidays=all_holidays,
                         current_year=current_year,
                         today=today,
                         camera_started=True if today_attendance and not today_attendance.check_out else False,
                         my_leaves=my_leaves)

# ========== ATTENDANCE & LEAVE ROUTES (UNCHANGED) ==========
@app.route('/mark-attendance', methods=['POST'])
@login_required
def mark_attendance():
    if 'image' not in request.files:
        return jsonify({'success': False, 'message': 'No image provided'})
    
    file = request.files['image']
    
    if file.filename == '':
        return jsonify({'success': False, 'message': 'No file selected'})
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    temp_path = f"temp_capture_{timestamp}.jpg"
    file.save(temp_path)
    
    try:
        frame = cv2.imread(temp_path)
        if frame is None:
            return jsonify({'success': False, 'message': 'Invalid image format'})
        
        locations, names, confidences = recognizer.recognize_face(frame)
        
        if len(names) == 0:
            return jsonify({'success': False, 'message': 'No face detected'})
        
        name = names[0]
        confidence = confidences[0]
        
        if name == "Unknown" or confidence < 0.5:
            return jsonify({
                'success': False, 
                'message': f'Face not recognized. Confidence: {confidence:.2%}'
            })
        
        face_user = User.query.filter_by(username=name).first()
        if not face_user:
            return jsonify({'success': False, 'message': 'User not found in system'})

        if face_user.username != current_user.username:
            return jsonify({
                'success': False, 
                'message': f'Face does not match your account. Detected: {face_user.full_name}, Expected: {current_user.full_name}'
            })

        user = current_user
        today = datetime.now().date()
        existing = Attendance.query.filter_by(user_id=user.id, date=today).first()
        
        if existing:
            existing.check_out = datetime.now()
            db.session.commit()
            # ✅ EMIT REAL-TIME CHECKOUT EVENT
            emit_attendance_event(current_user, 'checkout', existing)
            return jsonify({
                'success': True, 
                'message': 'Check-out recorded',
                'action': 'checkout'
            })
        
        attendance = Attendance(
            user_id=user.id,
            check_in=datetime.now(),
            image_path=temp_path,
            status="Present"
        )
        
        db.session.add(attendance)
        db.session.commit()
        # ✅ EMIT REAL-TIME CHECKIN EVENT
        emit_attendance_event(current_user, 'checkin', attendance)
        return jsonify({
            'success': True,
            'message': f'Attendance marked for {user.full_name}',
            'action': 'checkin',
            'confidence': f'{confidence:.2%}'
        })
    
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

@app.route('/checkout', methods=['POST'])
@login_required
def checkout():
    """Handle employee checkout without requiring camera/image"""
    today = datetime.now().date()
    
    attendance = Attendance.query.filter_by(
        user_id=current_user.id,
        date=today
    ).first()
    
    if not attendance:
        return jsonify({'success': False, 'message': 'No check-in record found for today'})
    
    if attendance.check_out:
        return jsonify({'success': False, 'message': 'Already checked out today'})
    
    attendance.check_out = datetime.now()
    db.session.commit()
     # ✅ EMIT REAL-TIME CHECKOUT EVENT
    emit_attendance_event(current_user, 'checkout', attendance)
    
    worked_hours = (attendance.check_out - attendance.check_in).total_seconds() / 3600
    
    return jsonify({
        'success': True,
        'message': 'Check-out successful',
        'action': 'checkout',
        'worked_hours': round(worked_hours, 2)
    })

@app.route('/apply-leave', methods=['POST'])
@login_required
def apply_leave():
    """Handle employee leave application"""
    try:
        if request.is_json:
            data = request.get_json()
            leave_type = data.get('leave_type')
            start_date_str = data.get('start_date')
            end_date_str = data.get('end_date')
            reason = data.get('reason')
        else:
            leave_type = request.form.get('leave_type')
            start_date_str = request.form.get('start_date')
            end_date_str = request.form.get('end_date')
            reason = request.form.get('reason')
        
        if not all([leave_type, start_date_str, end_date_str, reason]):
            return jsonify({'success': False, 'message': 'All fields are required'})
        
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'success': False, 'message': 'Invalid date format. Use YYYY-MM-DD'})
        
        if start_date > end_date:
            return jsonify({'success': False, 'message': 'Start date cannot be after end date'})
        
        if start_date < datetime.now().date():
            return jsonify({'success': False, 'message': 'Cannot apply for leave in the past'})
        
        existing_leave = Leave.query.filter(
            Leave.user_id == current_user.id,
            Leave.status.in_(['Pending', 'Approved']),
            Leave.start_date <= end_date,
            Leave.end_date >= start_date
        ).first()
        
        if existing_leave:
            return jsonify({'success': False, 'message': 'You already have a leave application for this period'})
        
        leave = Leave(
            user_id=current_user.id,
            leave_type=leave_type,
            start_date=start_date,
            end_date=end_date,
            reason=reason,
            status='Pending'
        )
        
        db.session.add(leave)
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Leave application submitted successfully!'})
    
    except Exception as e:
        print(f"Error in apply_leave: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': 'An error occurred. Please try again.'})

def mark_leave_in_attendance(leave):
    """Mark attendance as Leave for all dates in the leave period"""
    current_date = leave.start_date
    while current_date <= leave.end_date:
        attendance = Attendance.query.filter_by(
            user_id=leave.user_id,
            date=current_date
        ).first()
        
        if attendance:
            attendance.status = 'Leave'
        else:
            new_attendance = Attendance(
                user_id=leave.user_id,
                date=current_date,
                check_in=None,
                check_out=None,
                status='Leave'
            )
            db.session.add(new_attendance)
        
        current_date += timedelta(days=1)
    
    db.session.commit()

# ========== ADMIN MANAGEMENT ROUTES (UNCHANGED) ==========
@app.route('/admin', endpoint='admin')
@login_required
def admin():
    if current_user.role != 'admin':
        flash('Access denied. Admins only.', 'danger')
        return redirect(url_for('dashboard'))
    
    search_query = request.args.get('search', '').strip()
    query = User.query
    
    if search_query:
        query = query.filter(
            db.or_(
                User.username.ilike(f'%{search_query}%'),
                User.full_name.ilike(f'%{search_query}%'),
                User.email.ilike(f'%{search_query}%')
            )
        )
    
    users = query.order_by(User.created_at.desc()).all()
    
    return render_template('admin.html', 
                         users=users, 
                         search_query=search_query,
                         total_users=User.query.count(),
                         filtered_count=len(users))

@app.route('/admin/search')
@login_required
def admin_search():
    if current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    search_query = request.args.get('q', '').strip()
    query = User.query
    
    if search_query:
        query = query.filter(
            db.or_(
                User.username.ilike(f'%{search_query}%'),
                User.full_name.ilike(f'%{search_query}%'),
                User.email.ilike(f'%{search_query}%')
            )
        )
    
    users = query.order_by(User.created_at.desc()).all()
    
    users_data = [{
        'id': user.id,
        'username': user.username,
        'full_name': user.full_name,
        'email': user.email,
        'role': user.role,
        'created_at': user.created_at.strftime('%b %d, %Y %I:%M %p'),
        'date_only': user.created_at.strftime('%b %d, %Y'),
        'time_only': user.created_at.strftime('%I:%M %p')
    } for user in users]
    
    return jsonify({
        'success': True,
        'users': users_data,
        'count': len(users_data),
        'total': User.query.count(),
        'query': search_query
    })

@app.route('/admin/register-face', methods=['POST'])
@login_required
def register_face():
    if current_user.role != 'admin':
        return jsonify({'success': False, 'message': 'Unauthorized'})
    
    if 'image' not in request.files:
        return jsonify({'success': False, 'message': 'No image provided'})
    
    file = request.files['image']
    username = request.form.get('username')
    
    if not username:
        return jsonify({'success': False, 'message': 'Username required'})
    
    user = User.query.filter_by(username=username).first()
    if not user:
        return jsonify({'success': False, 'message': 'User not found'})
    
    ext = os.path.splitext(file.filename)[1].lower() or '.jpg'
    image_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{username}{ext}")
    os.makedirs(os.path.dirname(image_path), exist_ok=True)
    file.save(image_path)
    
    recognizer.load_known_faces()
    
    return jsonify({'success': True, 'message': 'Face registered successfully'})

@app.route('/admin/add-user', methods=['POST'])
@login_required
def add_user():
    if current_user.role != 'admin':
        return jsonify({'success': False, 'message': 'Unauthorized'})
    
    username = request.form.get('username')
    email = request.form.get('email')
    password = request.form.get('password')
    full_name = request.form.get('full_name')
    role = request.form.get('role', 'employee')
    
    if not all([username, email, password, full_name]):
        return jsonify({'success': False, 'message': 'All fields are required'})
    
    if User.query.filter_by(username=username).first():
        return jsonify({'success': False, 'message': 'Username already exists'})
    
    if User.query.filter_by(email=email).first():
        return jsonify({'success': False, 'message': 'Email already exists'})
    
    user = User(
        username=username,
        email=email,
        password=password,
        full_name=full_name,
        role=role
    )
    
    db.session.add(user)
    db.session.commit()
    
    flash(f'User {username} added successfully!', 'success')
    return jsonify({'success': True, 'message': 'User added successfully'})

@app.route('/attendance-logs')
@login_required
def attendance_logs():
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    # Get filter parameters
    start_date_str = request.args.get('start_date', '')
    end_date_str = request.args.get('end_date', '')
    status_filter = request.args.get('status', '')
    search_query = request.args.get('search', '').strip()
    
    # Build base query based on user role
    if current_user.role == 'admin':
        query = Attendance.query.order_by(Attendance.check_in.desc())
        
        # Apply employee search filter (admin only)
        if search_query:
            query = query.join(User).filter(
                db.or_(
                    User.full_name.ilike(f'%{search_query}%'),
                    User.username.ilike(f'%{search_query}%'),
                    User.email.ilike(f'%{search_query}%')
                )
            )
    else:
        query = Attendance.query.filter_by(user_id=current_user.id)\
            .order_by(Attendance.check_in.desc())
    
    # Apply date range filter
    if start_date_str:
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            query = query.filter(Attendance.date >= start_date)
        except ValueError:
            flash('Invalid start date format', 'danger')
    
    if end_date_str:
        try:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
            query = query.filter(Attendance.date <= end_date)
        except ValueError:
            flash('Invalid end date format', 'danger')
    
    # Apply status filter
    if status_filter and status_filter != 'all':
        query = query.filter(Attendance.status == status_filter)
    
    # Pagination
    attendance_records = query.paginate(page=page, per_page=per_page, error_out=False)
    
    # Get unique statuses for filter dropdown
    if current_user.role == 'admin':
        statuses = ['all', 'Present', 'Late', 'Absent', 'Leave']
    else:
        statuses = ['all', 'Present', 'Late', 'Leave']  # Employees don't see "Absent" for themselves
    
    return render_template('attendance_log.html', 
                         records=attendance_records,
                         start_date=start_date_str,
                         end_date=end_date_str,
                         status_filter=status_filter,
                         search_query=search_query,
                         statuses=statuses,
                         is_admin=(current_user.role == 'admin'))

@app.route('/export-csv')
@login_required
def export_csv():
    if current_user.role != 'admin':
        flash('Access denied. Admins only.', 'danger')
        return redirect(url_for('dashboard'))
    
    from io import StringIO
    import csv
    from flask import Response
    
    records = db.session.query(Attendance, User).join(User).order_by(Attendance.check_in.desc()).all()
    
    si = StringIO()
    cw = csv.writer(si)
    cw.writerow(['Date', 'User', 'Email', 'Check-in', 'Check-out', 'Status'])
    
    for attendance, user in records:
        cw.writerow([
            attendance.date.strftime('%Y-%m-%d') if attendance.date else '',
            user.full_name,
            user.email,
            attendance.check_in.strftime('%Y-%m-%d %H:%M:%S') if attendance.check_in else '',
            attendance.check_out.strftime('%Y-%m-%d %H:%M:%S') if attendance.check_out else '',
            attendance.status
        ])
    
    output = si.getvalue()
    return Response(
        output,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=attendance_export.csv"}
    )

@app.route('/admin/edit-user/<int:user_id>', methods=['GET', 'POST'])
@login_required
def edit_user(user_id):
    if current_user.role != 'admin':
        flash('Access denied. Admins only.', 'danger')
        return redirect(url_for('dashboard'))
    
    user = User.query.get_or_404(user_id)
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        full_name = request.form.get('full_name')
        role = request.form.get('role')
        password = request.form.get('password')
        
        if not all([username, email, full_name]):
            flash('All fields are required', 'danger')
            return render_template('edit_user.html', user=user, os=os)
        
        existing_user = User.query.filter_by(username=username).first()
        if existing_user and existing_user.id != user.id:
            flash('Username already exists', 'danger')
            return render_template('edit_user.html', user=user, os=os)
        
        existing_email = User.query.filter_by(email=email).first()
        if existing_email and existing_email.id != user.id:
            flash('Email already exists', 'danger')
            return render_template('edit_user.html', user=user, os=os)
        
        user.username = username
        user.email = email
        user.full_name = full_name
        user.role = role
        
        if password:
            user.password = password
        
        db.session.commit()
        
        if 'face_image' in request.files:
            face_file = request.files['face_image']
            if face_file.filename != '':
                for ext in ['.jpg', '.jpeg', '.png']:
                    existing_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{user.username}{ext}")
                    if os.path.exists(existing_path):
                        os.remove(existing_path)
                
                ext = os.path.splitext(face_file.filename)[1].lower() or '.jpg'
                image_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{user.username}{ext}")
                face_file.save(image_path)
                
                recognizer.load_known_faces()
                flash('Face photo updated successfully!', 'success')
        
        flash(f'User {username} updated successfully!', 'success')
        return redirect(url_for('admin'))
    
    return render_template('edit_user.html', user=user, os=os)

@app.route('/admin/delete-user/<int:user_id>', methods=['POST'])
@login_required
def delete_user(user_id):
    if current_user.role != 'admin':
        return jsonify({'success': False, 'message': 'Unauthorized'})
    
    user = User.query.get_or_404(user_id)
    
    if user.id == current_user.id:
        return jsonify({'success': False, 'message': 'Cannot delete your own account'})
    
    Attendance.query.filter_by(user_id=user.id).delete()
    
    face_image_path = None
    for ext in ['.jpg', '.jpeg', '.png']:
        potential_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{user.username}{ext}")
        if os.path.exists(potential_path):
            face_image_path = potential_path
            break
    
    if face_image_path:
        os.remove(face_image_path)
    
    db.session.delete(user)
    db.session.commit()
    
    recognizer.load_known_faces()
    
    return jsonify({'success': True, 'message': 'User deleted successfully'})

# ========== ADMIN LEAVE MANAGEMENT ROUTES ==========

@app.route('/admin/pending-leaves')
@login_required
def get_pending_leaves():
    """AJAX endpoint to get pending leave requests for admin"""
    if current_user.role != 'admin':
        return jsonify({'success': False, 'message': 'Unauthorized'}), 403
    
    pending_leaves = Leave.query.filter_by(status='Pending').order_by(Leave.applied_on.desc()).all()
    
    leaves_data = []
    for leave in pending_leaves:
        user = User.query.get(leave.user_id)
        if user:
            total_days = (leave.end_date - leave.start_date).days + 1
            leaves_data.append({
                'id': leave.id,
                'full_name': user.full_name,
                'username': user.username,
                'email': user.email,
                'leave_type': leave.leave_type,
                'start_date': leave.start_date.strftime('%b %d, %Y'),
                'end_date': leave.end_date.strftime('%b %d, %Y'),
                'total_days': total_days,
                'reason': leave.reason,
                'applied_on': leave.applied_on.strftime('%b %d, %Y %I:%M %p')
            })
    
    return jsonify({'success': True, 'leaves': leaves_data})

@app.route('/admin/leave/<int:leave_id>/approve', methods=['POST'])
@login_required
def approve_leave_route(leave_id):
    """Approve a leave request"""
    if current_user.role != 'admin':
        return jsonify({'success': False, 'message': 'Unauthorized'}), 403
    
    leave = Leave.query.get_or_404(leave_id)
    
    if leave.status != 'Pending':
        return jsonify({'success': False, 'message': 'Leave request is not pending'}), 400
    
    leave.status = 'Approved'
    leave.approved_by = current_user.id
    leave.approved_on = datetime.now()
    
    db.session.commit()
    
    # Mark attendance as Leave for the dates
    mark_leave_in_attendance(leave)
    
    return jsonify({
        'success': True, 
        'message': f'Leave approved for {leave.user.full_name}',
        'employee': leave.user.full_name
    })

@app.route('/admin/leave/<int:leave_id>/reject', methods=['POST'])
@login_required
def reject_leave_route(leave_id):
    """Reject a leave request"""
    if current_user.role != 'admin':
        return jsonify({'success': False, 'message': 'Unauthorized'}), 403
    
    leave = Leave.query.get_or_404(leave_id)
    
    if leave.status != 'Pending':
        return jsonify({'success': False, 'message': 'Leave request is not pending'}), 400
    
    data = request.get_json() or {}
    rejection_reason = data.get('reason', 'No reason provided')
    
    leave.status = 'Rejected'
    leave.rejection_reason = rejection_reason
    
    db.session.commit()
    
    return jsonify({
        'success': True, 
        'message': f'Leave rejected for {leave.user.full_name}',
        'employee': leave.user.full_name
    })

# ========== REAL-TIME ATTENDANCE EVENTS ==========
@socketio.on('connect')
def handle_connect():
    print(f'✅ Client connected: {request.sid}')

@socketio.on('disconnect')
def handle_disconnect():
    print(f'⚠️ Client disconnected: {request.sid}')
    # Optional: leave_room('admins', sid=request.sid)

@socketio.on('join_admin_room')
def handle_join_admin_room():
    """Admin joins the admin room to receive live updates"""
    try:
        # Get user ID from Flask session (SocketIO has access to session)
        user_id = session.get('_user_id')  # Flask-Login stores user ID here
        
        if not user_id:
            emit('error', {'message': 'Authentication required. Please login again.'})
            print('❌ SocketIO: User not authenticated')
            return
        
        # Query user from database
        user = User.query.get(int(user_id))
        
        if not user or user.role != 'admin':
            emit('error', {'message': 'Admin access required'})
            print(f'⚠️ SocketIO: Non-admin user {user_id} tried to join admin room')
            return
        
        # Join admin room
        join_room('admins', sid=request.sid)
        print(f'✅ Admin {user.username} (SID: {request.sid}) joined admin room')
        emit('room_joined', {
            'room': 'admins', 
            'user': user.full_name,
            'timestamp': datetime.now().strftime('%I:%M:%S %p')
        })
        
    except Exception as e:
        print(f'❌ SocketIO Error in join_admin_room: {str(e)}')
        emit('error', {'message': 'Server error joining room'})

def emit_attendance_event(user, event_type, attendance_record):
    """Emit real-time attendance event to all admins"""
    if event_type not in ['checkin', 'checkout']:
        return
    
    try:
        event_data = {
            'user_id': user.id,
            'username': user.username,
            'full_name': user.full_name,
            'email': user.email,
            'event_type': event_type,
            'timestamp': datetime.now().strftime('%I:%M:%S %p'),
            'date': attendance_record.date.strftime('%Y-%m-%d'),
            'check_in': attendance_record.check_in.strftime('%I:%M %p') if attendance_record.check_in else None,
            'check_out': attendance_record.check_out.strftime('%I:%M %p') if attendance_record.check_out else None,
            'status': attendance_record.status
        }
        
        # Emit ONLY to admins in 'admins' room
        socketio.emit('attendance_event', event_data, room='admins')
        print(f'📡 Emitted {event_type.upper()} event for {user.full_name} to admins room')
    
    except Exception as e:
        print(f'❌ Error emitting attendance event: {str(e)}')

if __name__ == '__main__':
     socketio.run(app, debug=True, host='0.0.0.0', port=5000, allow_unsafe_werkzeug=True)