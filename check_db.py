import sys, os
sys.path.insert(0, r'C:\Projects\ekis\backend')
os.chdir(r'C:\Projects\ekis')
from app.db.database import check_db_connection
result = check_db_connection()
print(f"Database connection: {'OK' if result else 'FAILED'}")
