import sys
import os
sys.path.append(os.path.join(os.getcwd(), 'src'))
from database import DatabaseManager

db = DatabaseManager()
try:
    if db.connect():
        print("SUCCESS: Connected to MongoDB Atlas")
        # Test user save
        user = {"email": "test@example.com", "name": "Test User"}
        if db.save_user(user):
            print("SUCCESS: User saved")
        # Test order save
        order = {"email": "test@example.com", "total": 100}
        if db.save_order(order):
            print("SUCCESS: Order saved")
    else:
        print("FAILURE: Could not connect to MongoDB Atlas")
except Exception as e:
    print(f"EXCEPTION: {e}")
