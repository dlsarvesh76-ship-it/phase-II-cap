"""
Database Setup Script for Banking Policy Website
================================================
This script:
1. Tests your MySQL connection
2. Creates the database and all tables
3. Seeds demo users (client, employee, admin)

Run: python setup_database.py
Then enter your MySQL root password when prompted.
"""
import sys
import os
import getpass

sys.path.insert(0, os.path.dirname(__file__))


def update_env_password(new_password: str):
    """Update MYSQL_PASSWORD in .env file."""
    env_path = os.path.join(os.path.dirname(__file__), '.env')
    with open(env_path, 'r') as f:
        content = f.read()
    import re
    content = re.sub(r'^MYSQL_PASSWORD=.*$', f'MYSQL_PASSWORD={new_password}', content, flags=re.MULTILINE)
    with open(env_path, 'w') as f:
        f.write(content)
    print(f"  Updated .env MYSQL_PASSWORD to: '{new_password}'")


def test_connection(host, port, user, password):
    """Test raw MySQL connection."""
    import pymysql
    conn = pymysql.connect(
        host=host,
        port=int(port),
        user=user,
        password=password,
        connect_timeout=5,
        cursorclass=pymysql.cursors.DictCursor
    )
    conn.close()
    return True


def setup_database(host, port, user, password, db_name):
    """Create DB, tables, and seed demo data."""
    import pymysql
    from utils.security import hash_password

    conn = pymysql.connect(
        host=host,
        port=int(port),
        user=user,
        password=password,
        connect_timeout=5,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True
    )
    cursor = conn.cursor()

    print(f"\n  Creating database '{db_name}' if it does not exist...")
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
    cursor.execute(f"USE `{db_name}`;")

    print("  Creating tables...")

    tables = [
        """
        CREATE TABLE IF NOT EXISTS `banks` (
            `bank_id` INT AUTO_INCREMENT PRIMARY KEY,
            `bank_name` VARCHAR(150) NOT NULL,
            `bank_code` VARCHAR(20) NOT NULL UNIQUE,
            `headquarters` VARCHAR(200),
            `established_year` INT,
            `status` ENUM('active','inactive') DEFAULT 'active',
            `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """,
        """
        CREATE TABLE IF NOT EXISTS `clients` (
            `client_id` INT AUTO_INCREMENT PRIMARY KEY,
            `full_name` VARCHAR(150) NOT NULL,
            `email` VARCHAR(200) NOT NULL UNIQUE,
            `phone` VARCHAR(15),
            `password_hash` VARCHAR(512) NOT NULL,
            `date_of_birth` DATE,
            `occupation` VARCHAR(100) DEFAULT 'Salaried Professional',
            `annual_income` DECIMAL(15,2) DEFAULT 0.00,
            `address` TEXT,
            `status` ENUM('active','inactive','suspended') DEFAULT 'active',
            `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """,
        """
        CREATE TABLE IF NOT EXISTS `employees` (
            `employee_id` INT AUTO_INCREMENT PRIMARY KEY,
            `bank_id` INT NOT NULL,
            `employee_code` VARCHAR(50) NOT NULL UNIQUE,
            `full_name` VARCHAR(150) NOT NULL,
            `email` VARCHAR(200) NOT NULL UNIQUE,
            `phone` VARCHAR(15),
            `password_hash` VARCHAR(512) NOT NULL,
            `department` VARCHAR(100) DEFAULT 'Policy Management',
            `status` ENUM('active','inactive','suspended') DEFAULT 'active',
            `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (`bank_id`) REFERENCES `banks`(`bank_id`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """,
        """
        CREATE TABLE IF NOT EXISTS `admins` (
            `admin_id` INT AUTO_INCREMENT PRIMARY KEY,
            `username` VARCHAR(100) NOT NULL UNIQUE,
            `full_name` VARCHAR(150) NOT NULL,
            `email` VARCHAR(200) NOT NULL UNIQUE,
            `password_hash` VARCHAR(512) NOT NULL,
            `role_level` ENUM('super_admin','admin','moderator') DEFAULT 'admin',
            `status` ENUM('active','inactive') DEFAULT 'active',
            `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """,
        """
        CREATE TABLE IF NOT EXISTS `policies` (
            `policy_id` INT AUTO_INCREMENT PRIMARY KEY,
            `bank_id` INT NOT NULL,
            `employee_id` INT,
            `policy_name` VARCHAR(200) NOT NULL,
            `policy_type` ENUM('Home Loan','Personal Loan','Car Loan','Education Loan','Business Loan','Fixed Deposit','Savings Account','Credit Card','Insurance') NOT NULL,
            `interest_rate` DECIMAL(5,2) NOT NULL,
            `tenure_months` INT NOT NULL,
            `min_amount` DECIMAL(15,2) DEFAULT 0,
            `max_amount` DECIMAL(15,2) DEFAULT 0,
            `benefits` TEXT,
            `eligibility` TEXT,
            `terms_conditions` TEXT,
            `status` ENUM('active','inactive','draft') DEFAULT 'active',
            `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (`bank_id`) REFERENCES `banks`(`bank_id`),
            FOREIGN KEY (`employee_id`) REFERENCES `employees`(`employee_id`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """,
        """
        CREATE TABLE IF NOT EXISTS `policy_selections` (
            `selection_id` INT AUTO_INCREMENT PRIMARY KEY,
            `client_id` INT NOT NULL,
            `policy_id` INT NOT NULL,
            `selection_date` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            `status` ENUM('active','cancelled') DEFAULT 'active',
            UNIQUE KEY `unique_selection` (`client_id`,`policy_id`),
            FOREIGN KEY (`client_id`) REFERENCES `clients`(`client_id`),
            FOREIGN KEY (`policy_id`) REFERENCES `policies`(`policy_id`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """,
        """
        CREATE TABLE IF NOT EXISTS `reviews` (
            `review_id` INT AUTO_INCREMENT PRIMARY KEY,
            `client_id` INT NOT NULL,
            `policy_id` INT NOT NULL,
            `review_title` VARCHAR(200),
            `review_text` TEXT NOT NULL,
            `status` ENUM('pending','approved','flagged') DEFAULT 'pending',
            `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (`client_id`) REFERENCES `clients`(`client_id`),
            FOREIGN KEY (`policy_id`) REFERENCES `policies`(`policy_id`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """,
        """
        CREATE TABLE IF NOT EXISTS `ratings` (
            `rating_id` INT AUTO_INCREMENT PRIMARY KEY,
            `client_id` INT NOT NULL,
            `policy_id` INT NOT NULL,
            `rating_score` TINYINT NOT NULL CHECK(`rating_score` BETWEEN 1 AND 5),
            `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY `unique_rating` (`client_id`,`policy_id`),
            FOREIGN KEY (`client_id`) REFERENCES `clients`(`client_id`),
            FOREIGN KEY (`policy_id`) REFERENCES `policies`(`policy_id`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """,
        """
        CREATE TABLE IF NOT EXISTS `activity_logs` (
            `log_id` INT AUTO_INCREMENT PRIMARY KEY,
            `user_type` ENUM('client','employee','admin') NOT NULL,
            `user_id` INT NOT NULL,
            `action` VARCHAR(100) NOT NULL,
            `details` TEXT,
            `ip_address` VARCHAR(45),
            `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """,
        """
        CREATE TABLE IF NOT EXISTS `chatbot_interactions` (
            `interaction_id` INT AUTO_INCREMENT PRIMARY KEY,
            `client_id` INT,
            `query` TEXT NOT NULL,
            `response` TEXT NOT NULL,
            `policy_id` INT,
            `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (`client_id`) REFERENCES `clients`(`client_id`),
            FOREIGN KEY (`policy_id`) REFERENCES `policies`(`policy_id`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """
    ]

    for sql in tables:
        cursor.execute(sql)
    print("  All tables created successfully.")

    print("\n  Seeding demo banks...")
    banks = [
        ('HDFC Bank', 'HDFC', 'Mumbai', 1994),
        ('State Bank of India', 'SBI', 'Mumbai', 1955),
        ('ICICI Bank', 'ICICI', 'Mumbai', 1994),
        ('Axis Bank', 'AXIS', 'Mumbai', 1993),
        ('Kotak Mahindra Bank', 'KOTAK', 'Mumbai', 2003),
    ]
    for bank in banks:
        cursor.execute(
            "INSERT IGNORE INTO banks (bank_name, bank_code, headquarters, established_year) VALUES (%s, %s, %s, %s);",
            bank
        )

    print("  Seeding demo admin user...")
    admin_hash = hash_password('Admin@123')
    cursor.execute("""
        INSERT IGNORE INTO admins (username, full_name, email, password_hash, role_level, status)
        VALUES ('admin', 'System Administrator', 'admin@bankpolicy.com', %s, 'super_admin', 'active');
    """, (admin_hash,))

    print("  Seeding demo client user...")
    client_hash = hash_password('Client@123')
    cursor.execute("""
        INSERT IGNORE INTO clients (full_name, email, phone, password_hash, occupation, annual_income, status)
        VALUES ('Rahul Sharma', 'rahul.sharma@example.com', '9876543210', %s, 'Salaried Professional', 750000, 'active');
    """, (client_hash,))
    client_id = cursor.lastrowid or 1

    print("  Seeding demo employee user (HDFC)...")
    cursor.execute("SELECT bank_id FROM banks WHERE bank_code='HDFC' LIMIT 1;")
    bank = cursor.fetchone()
    bank_id = bank['bank_id'] if bank else 1

    emp_hash = hash_password('Employee@123')
    cursor.execute("""
        INSERT IGNORE INTO employees (bank_id, employee_code, full_name, email, phone, password_hash, department, status)
        VALUES (%s, 'EMP001', 'Priya Patel', 'priya.employee@hdfcbank.com', '9123456780', %s, 'Policy Management', 'active');
    """, (bank_id, emp_hash))
    cursor.execute("SELECT employee_id FROM employees WHERE employee_code='EMP001' LIMIT 1;")
    emp = cursor.fetchone()
    emp_id = emp['employee_id'] if emp else 1

    print("  Seeding demo policies...")
    policies_data = [
        (bank_id, emp_id, 'HDFC Home Advantage Loan', 'Home Loan', 8.50, 240, 500000, 10000000,
         'Tax benefits, flexible EMI, no prepayment charges after 12 months.',
         'Minimum income Rs. 25,000/month, age 21-65, CIBIL 700+.',
         'Floating rate linked to MCLR. Insurance mandatory.'),
        (bank_id, emp_id, 'HDFC Personal Smart Loan', 'Personal Loan', 10.99, 60, 50000, 1500000,
         'Zero collateral, 48-hour disbursement, balance transfer facility.',
         'Minimum income Rs. 20,000/month, salaried/self-employed, age 21-60.',
         'Fixed EMI. Foreclosure allowed after 12 EMIs with 2% penalty.'),
        (bank_id, emp_id, 'HDFC Education Excellence Loan', 'Education Loan', 9.50, 120, 100000, 2000000,
         'Moratorium period, tax benefit under 80E, repayment starts after course completion.',
         'Admission confirmation required, co-borrower (parent/guardian) mandatory.',
         'Simple interest during moratorium. Collateral required above Rs. 7.5 lakh.'),
    ]

    # Add SBI policies
    cursor.execute("SELECT bank_id FROM banks WHERE bank_code='SBI' LIMIT 1;")
    sbi = cursor.fetchone()
    sbi_id = sbi['bank_id'] if sbi else 2

    policies_data += [
        (sbi_id, None, 'SBI Max Gain Home Loan', 'Home Loan', 8.40, 360, 1000000, 75000000,
         'Overdraft facility, interest waiver on higher deposits, transparent processing.',
         'Minimum salary Rs. 30,000/month, age 18-70, CIBIL 650+.',
         'Rate linked to RBI repo. NRI loans available.'),
        (sbi_id, None, 'SBI Car Loan Express', 'Car Loan', 9.15, 84, 100000, 5000000,
         'Up to 90% on-road funding, zero processing fee, doorstep service.',
         'Salaried/self-employed, minimum income Rs. 15,000/month, age 21-65.',
         'Hypothecation of vehicle. Comprehensive insurance mandatory.'),
    ]

    for pol in policies_data:
        cursor.execute("""
            INSERT IGNORE INTO policies
              (bank_id, employee_id, policy_name, policy_type, interest_rate, tenure_months,
               min_amount, max_amount, benefits, eligibility, terms_conditions)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s);
        """, pol)

    conn.close()
    print("\n  Database setup complete!")
    return True


# ============================================================
# MAIN
# ============================================================
if __name__ == '__main__':
    print("=" * 60)
    print("  Banking Policy Website — Database Setup")
    print("=" * 60)

    # Load current .env config
    from dotenv import load_dotenv
    load_dotenv()
    host = os.getenv('MYSQL_HOST', 'localhost')
    port = os.getenv('MYSQL_PORT', '3306')
    user = os.getenv('MYSQL_USER', 'root')
    current_pw = os.getenv('MYSQL_PASSWORD', '')
    db_name = os.getenv('MYSQL_DB', 'banking_policy_db')

    print(f"\n  Current config: {user}@{host}:{port}/{db_name}")
    print(f"  Current password in .env: '{current_pw}'")

    # Try current password first
    connected = False
    password = current_pw
    try:
        test_connection(host, port, user, password)
        connected = True
        print(f"\n  Connected with existing password '{password}'. ")
    except Exception:
        print(f"\n  Cannot connect with password '{current_pw}'. ")

    # Ask for correct password if not connected
    if not connected:
        print("  Please enter your MySQL root password:")
        for attempt in range(3):
            try:
                pw_input = getpass.getpass(f"  MySQL password for '{user}': ")
                test_connection(host, port, user, pw_input)
                password = pw_input
                connected = True
                print(f"  Connected successfully!")
                # Update .env with correct password
                update_env_password(password)
                break
            except Exception as e:
                print(f"  Wrong password ({attempt+1}/3). Try again.")
                if attempt == 2:
                    print("  Could not connect to MySQL. Please check MySQL is running.")
                    sys.exit(1)

    # Run setup
    print("\n  Setting up database...")
    try:
        setup_database(host, port, user, password, db_name)
    except Exception as e:
        print(f"  Setup failed: {e}")
        sys.exit(1)

    print("\n" + "=" * 60)
    print("  SETUP COMPLETE! Demo login credentials:")
    print("=" * 60)
    print("  CLIENT   : rahul.sharma@example.com  / Client@123")
    print("  EMPLOYEE : priya.employee@hdfcbank.com / Employee@123")
    print("  ADMIN    : admin@bankpolicy.com       / Admin@123")
    print("=" * 60)
    print("\n  Now run: cd backend && .\\venv\\Scripts\\python.exe app.py")
    print("  Then open: http://127.0.0.1:5000")
