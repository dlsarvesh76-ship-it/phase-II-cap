"""
migrate_full_schema.py
Applies all schema updates to MySQL `banking_policy_db` so that all database
tables, columns, and views match the queries in `db_queries.py` and service files.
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


def table_exists(cursor, table):
    cursor.execute(
        "SELECT COUNT(*) AS cnt FROM information_schema.TABLES "
        "WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s",
        (DB_NAME, table)
    )
    return cursor.fetchone()['cnt'] > 0


def run_full_migration():
    conn = get_connection()
    cur = conn.cursor()
    changes = []

    # 1. Update `ratings` table: add `score` and `updated_at`
    if table_exists(cur, 'ratings'):
        if not column_exists(cur, 'ratings', 'score'):
            try:
                cur.execute("ALTER TABLE `ratings` DROP CHECK `ratings_chk_1`")
            except Exception:
                pass
            if column_exists(cur, 'ratings', 'rating_score'):
                cur.execute("ALTER TABLE `ratings` CHANGE COLUMN `rating_score` `score` TINYINT NOT NULL CHECK(`score` BETWEEN 1 AND 5)")
                changes.append("ratings: renamed column rating_score -> score with check constraint")
            else:
                cur.execute("ALTER TABLE `ratings` ADD COLUMN `score` TINYINT NOT NULL DEFAULT 5 CHECK(`score` BETWEEN 1 AND 5)")
                changes.append("ratings: added column score with check constraint")

        if not column_exists(cur, 'ratings', 'updated_at'):
            cur.execute("ALTER TABLE `ratings` ADD COLUMN `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP")
            changes.append("ratings: added column updated_at")

    # 2. Update `policy_selections` table: add `client_notes`, `created_at`
    if table_exists(cur, 'policy_selections'):
        if not column_exists(cur, 'policy_selections', 'client_notes'):
            cur.execute("ALTER TABLE `policy_selections` ADD COLUMN `client_notes` TEXT NULL AFTER `status`")
            changes.append("policy_selections: added column client_notes")
        if not column_exists(cur, 'policy_selections', 'created_at'):
            cur.execute("ALTER TABLE `policy_selections` ADD COLUMN `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP AFTER `client_notes`")
            changes.append("policy_selections: added column created_at")

    # 3. Update `banks` table: add `head_office`, `contact_email`, `logo_url`, `website_url`
    if table_exists(cur, 'banks'):
        if column_exists(cur, 'banks', 'headquarters') and not column_exists(cur, 'banks', 'head_office'):
            cur.execute("ALTER TABLE `banks` ADD COLUMN `head_office` VARCHAR(200) NULL AFTER `headquarters`")
            cur.execute("UPDATE `banks` SET `head_office` = `headquarters` WHERE `head_office` IS NULL")
            changes.append("banks: added column head_office (populated from headquarters)")
        elif not column_exists(cur, 'banks', 'head_office'):
            cur.execute("ALTER TABLE `banks` ADD COLUMN `head_office` VARCHAR(200) NULL")
            changes.append("banks: added column head_office")

        if not column_exists(cur, 'banks', 'contact_email'):
            cur.execute("ALTER TABLE `banks` ADD COLUMN `contact_email` VARCHAR(200) NULL")
            changes.append("banks: added column contact_email")

        if not column_exists(cur, 'banks', 'logo_url'):
            cur.execute("ALTER TABLE `banks` ADD COLUMN `logo_url` VARCHAR(255) NULL")
            changes.append("banks: added column logo_url")

        if not column_exists(cur, 'banks', 'website_url'):
            cur.execute("ALTER TABLE `banks` ADD COLUMN `website_url` VARCHAR(255) NULL")
            changes.append("banks: added column website_url")

    # 4. Update `chatbot_interactions` table: add `user_query`, `bot_response`, `intent_detected`, `confidence_score`
    if table_exists(cur, 'chatbot_interactions'):
        if column_exists(cur, 'chatbot_interactions', 'query') and not column_exists(cur, 'chatbot_interactions', 'user_query'):
            cur.execute("ALTER TABLE `chatbot_interactions` ADD COLUMN `user_query` TEXT NULL AFTER `query`")
            cur.execute("UPDATE `chatbot_interactions` SET `user_query` = `query` WHERE `user_query` IS NULL")
            changes.append("chatbot_interactions: added column user_query")
        elif not column_exists(cur, 'chatbot_interactions', 'user_query'):
            cur.execute("ALTER TABLE `chatbot_interactions` ADD COLUMN `user_query` TEXT NULL")
            changes.append("chatbot_interactions: added column user_query")

        if column_exists(cur, 'chatbot_interactions', 'response') and not column_exists(cur, 'chatbot_interactions', 'bot_response'):
            cur.execute("ALTER TABLE `chatbot_interactions` ADD COLUMN `bot_response` TEXT NULL AFTER `response`")
            cur.execute("UPDATE `chatbot_interactions` SET `bot_response` = `response` WHERE `bot_response` IS NULL")
            changes.append("chatbot_interactions: added column bot_response")
        elif not column_exists(cur, 'chatbot_interactions', 'bot_response'):
            cur.execute("ALTER TABLE `chatbot_interactions` ADD COLUMN `bot_response` TEXT NULL")
            changes.append("chatbot_interactions: added column bot_response")

        if not column_exists(cur, 'chatbot_interactions', 'intent_detected'):
            cur.execute("ALTER TABLE `chatbot_interactions` ADD COLUMN `intent_detected` VARCHAR(100) DEFAULT 'General'")
            changes.append("chatbot_interactions: added column intent_detected")

        if not column_exists(cur, 'chatbot_interactions', 'confidence_score'):
            cur.execute("ALTER TABLE `chatbot_interactions` ADD COLUMN `confidence_score` FLOAT DEFAULT 0.95")
            changes.append("chatbot_interactions: added column confidence_score")

    # 5. Create `user_activities` table if missing
    if not table_exists(cur, 'user_activities'):
        cur.execute("""
            CREATE TABLE `user_activities` (
                `activity_id` INT AUTO_INCREMENT PRIMARY KEY,
                `user_type` ENUM('client','employee','admin','guest') NOT NULL DEFAULT 'client',
                `user_id` INT NULL,
                `action_type` VARCHAR(100) NOT NULL,
                `description` TEXT,
                `ip_address` VARCHAR(45) NULL,
                `user_agent` TEXT NULL,
                `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """)
        changes.append("Created table user_activities")

        # Copy any rows from activity_logs if present
        if table_exists(cur, 'activity_logs'):
            cur.execute("""
                INSERT INTO `user_activities` (`user_type`, `user_id`, `action_type`, `description`, `ip_address`, `created_at`)
                SELECT `user_type`, `user_id`, `action`, `details`, `ip_address`, `created_at`
                FROM `activity_logs`;
            """)
            changes.append("Migrated rows from activity_logs to user_activities")

    # 6. Create `vw_admin_system_metrics` view if missing
    try:
        cur.execute("""
            CREATE OR REPLACE VIEW `vw_admin_system_metrics` AS
            SELECT 
                (SELECT COUNT(*) FROM clients) AS total_clients,
                (SELECT COUNT(*) FROM employees) AS total_employees,
                (SELECT COUNT(*) FROM policies) AS total_policies,
                (SELECT COUNT(*) FROM ratings) AS total_ratings,
                (SELECT COUNT(*) FROM reviews) AS total_reviews,
                (SELECT COUNT(*) FROM banks) AS total_banks;
        """)
        changes.append("Created/updated view vw_admin_system_metrics")
    except Exception as e:
        print(f"[WARN] View creation warning: {e}")

    conn.close()

    if changes:
        print("\n[SUCCESS] Full Schema Migration completed successfully!")
        for c in changes:
            print(f"  - {c}")
    else:
        print("\n[SUCCESS] No schema changes needed.")


if __name__ == '__main__':
    print(f"Running full schema migration on {DB_USER}@{DB_HOST}:{DB_PORT}/{DB_NAME} ...")
    run_full_migration()
