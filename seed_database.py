"""
Database Seeding Script
=======================
Populates the database with initial users and sample data.
Run this once after creating the database tables.

Usage:
    python seed_database.py
"""

from app import app, db
from models.database import User, Attendance
from datetime import datetime, timedelta

def seed_users():
    """Seed database with initial users"""
    
    with app.app_context():
        # Check if database already has users
        existing_users = User.query.count()
        if existing_users > 0:
            print(f"ℹ️  Database already has {existing_users} users. Skipping user seeding.")
            return False
        
        print("🌱 Seeding users...")
        
        # Sample users with plain text passwords (will be hashed by User model setter)
        users_data = [
            {
                'username': 'admin',
                'email': 'admin@example.com',
                'password': 'admin123',
                'full_name': 'System Administrator',
                'role': 'admin'
            },
            {
                'username': 'jagadeesh',
                'email': 'jagadeesh@company.com',
                'password': 'Jaga123',
                'full_name': 'Jagadeesh Palla',
                'role': 'employee'
            },
            {
                'username': 'priya',
                'email': 'priya@company.com',
                'password': 'priya123',
                'full_name': 'Priya Sharma',
                'role': 'employee'
            },
            {
                'username': 'ramesh',
                'email': 'ramesh@company.com',
                'password': 'ramesh123',
                'full_name': 'Ramesh Reddy',
                'role': 'employee'
            },
            {
                'username': 'sneha',
                'email': 'sneha@company.com',
                'password': 'sneha123',
                'full_name': 'Sneha Patel',
                'role': 'employee'
            },
            {
                'username': 'arjun',
                'email': 'arjun@company.com',
                'password': 'arjun123',
                'full_name': 'Arjun Kumar',
                'role': 'employee'
            }
        ]
        
        # Create user objects
        users = []
        for user_data in users_data:
            # ✅ CORRECT: Use user_data['password'] to trigger the setter
            user = User(
                username=user_data['username'],
                email=user_data['email'],
                password=user_data['password'],  # This triggers @password.setter
                full_name=user_data['full_name'],
                role=user_data['role']
            )
            users.append(user)
            print(f"   ✅ Created user: {user_data['username']} ({user_data['role']})")
        
        # Add to database
        db.session.add_all(users)
        db.session.commit()
        
        print(f"✅ Successfully seeded {len(users)} users!\n")
        return True

def seed_sample_attendance():
    """Seed database with sample attendance records for demonstration"""
    
    with app.app_context():
        # Check if attendance already exists
        existing_attendance = Attendance.query.count()
        if existing_attendance > 0:
            print(f"ℹ️  Database already has {existing_attendance} attendance records. Skipping attendance seeding.")
            return False
        
        print("📊 Seeding sample attendance records...")
        
        # Get all users
        users = User.query.all()
        
        # Generate attendance for last 7 days
        attendance_records = []
        today = datetime.now().date()
        
        for user in users:
            # Admin doesn't get sample attendance
            if user.role == 'admin':
                continue
            
            # Create attendance for last 7 days (skip weekends for realism)
            for i in range(1, 8):
                date = today - timedelta(days=i)
                
                # Skip weekends
                if date.weekday() >= 5:  # 5 = Saturday, 6 = Sunday
                    continue
                
                # Random check-in time between 9:00-9:30 AM
                hour = 9
                minute = i * 4 % 30  # Vary minutes
                check_in = datetime.combine(date, datetime.min.time().replace(hour=hour, minute=minute))
                
                # Random check-out time between 5:30-6:30 PM (or None for today)
                if i > 1:  # Don't set checkout for most recent day
                    hour = 17 + (i % 2)
                    minute = i * 7 % 60
                    check_out = datetime.combine(date, datetime.min.time().replace(hour=hour, minute=minute))
                else:
                    check_out = None
                
                # Determine status
                status = "Present"
                if check_in.hour > 9:
                    status = "Late"
                
                attendance = Attendance(
                    user_id=user.id,
                    date=date,
                    check_in=check_in,
                    check_out=check_out,
                    status=status
                )
                attendance_records.append(attendance)
        
        # Add to database
        db.session.add_all(attendance_records)
        db.session.commit()
        
        print(f"✅ Successfully seeded {len(attendance_records)} attendance records!\n")
        return True

def display_credentials():
    """Display login credentials for testing"""
    
    print("=" * 60)
    print("🔑 LOGIN CREDENTIALS")
    print("=" * 60)
    print()
    print("📋 Admin Account:")
    print("   Username: admin")
    print("   Password: admin123")
    print()
    print("👥 Employee Accounts:")
    print("   Username: jagadeesh      | Password: Jaga123")
    print("   Username: priya          | Password: priya123")
    print("   Username: ramesh         | Password: ramesh123")
    print("   Username: sneha          | Password: sneha123")
    print("   Username: arjun          | Password: arjun123")
    print()
    print("=" * 60)
    print("💡 Tip: Use these credentials to test the application")
    print("=" * 60)
    print()

def main():
    """Main seeding function"""
    
    print()
    print("🚀 SMART ATTENDANCE SYSTEM - DATABASE SEEDER")
    print("=" * 60)
    print()
    
    try:
        # Seed users
        users_seeded = seed_users()
        
        # Seed sample attendance if users were created
        if users_seeded:
            seed_sample_attendance()
        
        # Display credentials
        display_credentials()
        
        print("✅ Database seeding completed successfully!")
        print()
        
    except Exception as e:
        print(f"❌ Error during seeding: {str(e)}")
        print()
        import traceback
        traceback.print_exc()
        return False
    
    return True

if __name__ == '__main__':
    success = main()
    exit(0 if success else 1)