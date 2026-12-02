"""
Quick diagnostic: check DB connection and seed data.
Run: python check_db.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from database.db_connection import get_db_cursor

try:
    with get_db_cursor(commit=False) as cur:
        cur.execute('SELECT COUNT(*) as cnt FROM clients')
        print('Clients in DB:', cur.fetchone()['cnt'])

        cur.execute('SELECT COUNT(*) as cnt FROM employees')
        print('Employees in DB:', cur.fetchone()['cnt'])

        cur.execute('SELECT COUNT(*) as cnt FROM admins')
        print('Admins in DB:', cur.fetchone()['cnt'])

        cur.execute('SELECT email, status FROM clients LIMIT 5')
        rows = cur.fetchall()
        print('Client rows:', [(r['email'], r['status']) for r in rows])

        cur.execute('SELECT email, employee_code, status FROM employees LIMIT 5')
        rows = cur.fetchall()
        print('Employee rows:', [(r['email'], r['employee_code'], r['status']) for r in rows])

        cur.execute('SELECT email, username, status FROM admins LIMIT 5')
        rows = cur.fetchall()
        print('Admin rows:', [(r['email'], r['username'], r['status']) for r in rows])

    print('\nDB connection OK and has data.')

except Exception as e:
    print(f'DB ERROR: {e}')
    print('\nMySQL is NOT running or no seed data exists.')
    print('You need to:')
    print('  1. Start MySQL')
    print('  2. Import your database schema')
    print('  3. Insert seed demo users')
