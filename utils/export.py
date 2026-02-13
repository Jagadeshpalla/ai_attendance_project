from models.database import Attendance, User, db
from datetime import datetime
import csv
from io import StringIO
from flask import Response

def generate_csv(start_date=None, end_date=None):
    """Generate CSV export of attendance records"""
    
    query = Attendance.query
    
    if start_date:
        query = query.filter(Attendance.date >= start_date)
    if end_date:
        query = query.filter(Attendance.date <= end_date)
    
    records = query.order_by(Attendance.date.desc()).all()
    
    # Create CSV
    output = StringIO()
    writer = csv.writer(output)
    
    # Header
    writer.writerow([
        'ID', 'Name', 'Date', 'Check-In', 'Check-Out', 
        'Status', 'Duration (hours)'
    ])
    
    # Data
    for record in records:
        user = User.query.get(record.user_id)
        duration = 0
        if record.check_out:
            delta = record.check_out - record.check_in
            duration = round(delta.total_seconds() / 3600, 2)
        
        writer.writerow([
            record.id,
            user.full_name,
            record.date.strftime('%Y-%m-%d'),
            record.check_in.strftime('%I:%M %p'),
            record.check_out.strftime('%I:%M %p') if record.check_out else 'N/A',
            record.status,
            duration
        ])
    
    output.seek(0)
    
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=attendance_export.csv"}
    )