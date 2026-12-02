import os
from dotenv import load_dotenv
import pymysql

load_dotenv(os.path.join(r'd:\Banking-policy-website\backend', '.env'))

conn = pymysql.connect(
    host='localhost', 
    user='root', 
    password=os.environ.get('MYSQL_PASSWORD'), 
    database='banking_policy_db'
)
cursor = conn.cursor()

cursor.execute("ALTER TABLE policies MODIFY COLUMN status ENUM('active','inactive','draft','archived') DEFAULT 'active'")
conn.commit()
print("Success! 'archived' added to policies.status ENUM.")

conn.close()
