"""
migrate_policies_table.py
Adds missing columns (policy_code, description, updated_at) to the live
`policies` table and renames min_amount/max_amount to min_investment/max_investment
so the schema matches what the backend code expects.
"""
import os
import sys
import pymysql
from dotenv import load_dotenv

load_dotenv()

DB_HOST = os.getenv('MYSQL_HOST', 'localhost')
DB_PORT = int(os.getenv('MYSQL_PORT', 3306))
DB_USER = os.getenv('MYSQL_USER', 'root')
DB_PASS = os.getenv('MYSQL_PASSWORD', '')
DB_NAME = os.getenv('MYSQL_DB', 'banking_policy_db')


def get_connection():
    return pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASS,
        database=DB_NAME,
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True
    )


def column_exists(cursor, table, column):
    cursor.execute(
        "SELECT COUNT(*) AS cnt FROM information_schema.COLUMNS "
        "WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s AND COLUMN_NAME=%s",
        (DB_NAME, table, column)
    )
    return cursor.fetchone()['cnt'] > 0


def run_migration():
    conn = get_connection()
    cur = conn.cursor()
    changes = []

    # 1. Add policy_code column
    if not column_exists(cur, 'policies', 'policy_code'):
        cur.execute(
            "ALTER TABLE `policies` ADD COLUMN `policy_code` VARCHAR(50) NOT NULL DEFAULT '' "
            "AFTER `policy_name`"
        )
        changes.append("Added column: policy_code")
        # Back-fill existing rows with auto-generated codes
        cur.execute("SELECT policy_id FROM policies WHERE policy_code = ''")
        rows = cur.fetchall()
        for row in rows:
            code = f"POL-{row['policy_id']:04d}"
            cur.execute("UPDATE policies SET policy_code=%s WHERE policy_id=%s",
                        (code, row['policy_id']))
        if rows:
            changes.append(f"  Back-filled {len(rows)} rows with auto-generated SKU codes")
        # Now add unique index
        try:
            cur.execute("ALTER TABLE `policies` ADD UNIQUE INDEX `uq_policy_code` (`policy_code`)")
            changes.append("  Added UNIQUE index on policy_code")
        except pymysql.err.OperationalError:
            pass  # index may already exist
    else:
        print("[OK] policy_code column already exists")

    # 2. Add description column
    if not column_exists(cur, 'policies', 'description'):
        cur.execute(
            "ALTER TABLE `policies` ADD COLUMN `description` TEXT NULL "
            "AFTER `policy_type`"
        )
        changes.append("Added column: description")
    else:
        print("[OK] description column already exists")

    # 3. Add updated_at column
    if not column_exists(cur, 'policies', 'updated_at'):
        cur.execute(
            "ALTER TABLE `policies` ADD COLUMN `updated_at` TIMESTAMP "
            "DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP "
            "AFTER `created_at`"
        )
        changes.append("Added column: updated_at")
    else:
        print("[OK] updated_at column already exists")

    # 4. Rename min_amount -> min_investment (if old name exists)
    if column_exists(cur, 'policies', 'min_amount') and not column_exists(cur, 'policies', 'min_investment'):
        cur.execute(
            "ALTER TABLE `policies` CHANGE COLUMN `min_amount` `min_investment` DECIMAL(15,2) DEFAULT 0"
        )
        changes.append("Renamed column: min_amount -> min_investment")
    elif column_exists(cur, 'policies', 'min_investment'):
        print("[OK] min_investment column already exists")

    if column_exists(cur, 'policies', 'max_amount') and not column_exists(cur, 'policies', 'max_investment'):
        cur.execute(
            "ALTER TABLE `policies` CHANGE COLUMN `max_amount` `max_investment` DECIMAL(15,2) DEFAULT 0"
        )
        changes.append("Renamed column: max_amount -> max_investment")
    elif column_exists(cur, 'policies', 'max_investment'):
        print("[OK] max_investment column already exists")

    # 5. Update policy_type ENUM to match backend
    # Step A: Expand ENUM to include both old AND new values (so UPDATE won't fail)
    try:
        cur.execute(
            "ALTER TABLE `policies` MODIFY COLUMN `policy_type` "
            "ENUM('Home Loan','Personal Loan','Car Loan','Education Loan',"
            "'Business Loan','Fixed Deposit','Savings Account','Credit Card',"
            "'Insurance','Vehicle Loan','Insurance & Wealth') NOT NULL"
        )
    except Exception as e:
        print(f"[WARN] Could not expand ENUM: {e}")

    # Step B: Remap old values to new values
    remap = {
        'Car Loan': 'Vehicle Loan',
        'Business Loan': 'Personal Loan',
        'Credit Card': 'Savings Account',
        'Insurance': 'Insurance & Wealth',
    }
    for old_val, new_val in remap.items():
        cur.execute("UPDATE `policies` SET `policy_type`=%s WHERE `policy_type`=%s", (new_val, old_val))
        affected = cur.rowcount
        if affected:
            changes.append(f"Remapped {affected} rows: '{old_val}' -> '{new_val}'")

    # Step C: Shrink ENUM to only the new valid values
    try:
        cur.execute(
            "ALTER TABLE `policies` MODIFY COLUMN `policy_type` "
            "ENUM('Home Loan','Personal Loan','Fixed Deposit','Savings Account',"
            "'Vehicle Loan','Education Loan','Insurance & Wealth') NOT NULL"
        )
        changes.append("Updated policy_type ENUM values")
    except pymysql.err.OperationalError as e:
        print(f"[WARN] Could not shrink ENUM: {e}")
    except pymysql.err.DataError as e:
        print(f"[WARN] Data mismatch when shrinking ENUM: {e}")

    conn.close()

    if changes:
        print("\n[SUCCESS] Migration completed successfully!")
        for c in changes:
            print(f"  - {c}")
    else:
        print("\n[SUCCESS] No migration needed - schema is already up to date.")


if __name__ == '__main__':
    print(f"Connecting to MySQL {DB_USER}@{DB_HOST}:{DB_PORT}/{DB_NAME} ...")
    try:
        run_migration()
    except pymysql.err.OperationalError as e:
        print(f"\n[ERROR] Connection error: {e}")
        print("Make sure MySQL is running and MYSQL_PASSWORD in .env is correct.")
        sys.exit(1)
