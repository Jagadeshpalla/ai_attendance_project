from app import app
from models.database import User, db

with app.app_context():
    # Check if users exist
    users = User.query.all()
    print(f"Total users in database: {len(users)}")
    
    if users:
        user = users[0]
        print(f"\nFirst user: {user.username}")
        print(f"Password hash stored: {user.password_hash}")
        print(f"Has check_password method: {hasattr(user, 'check_password')}")
        
        if hasattr(user, 'check_password'):
            test_result = user.check_password('admin123')
            print(f"Password 'admin123' check result: {test_result}")
        else:
            print("❌ User object missing check_password method!")
    else:
        print("No users found in database")