-- init_schema.sql – creates the full database for Banking‑Policy‑Website
-- ------------------------------------------------------------
-- 1. Create database (if not exists)
-- ------------------------------------------------------------
CREATE DATABASE IF NOT EXISTS `banking_policy_db`
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
USE `banking_policy_db`;

-- ------------------------------------------------------------
-- 2. Tables
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `banks` (
    `bank_id` INT AUTO_INCREMENT PRIMARY KEY,
    `bank_name` VARCHAR(150) NOT NULL,
    `bank_code` VARCHAR(20) NOT NULL UNIQUE,
    `headquarters` VARCHAR(200),
    `established_year` INT,
    `status` ENUM('active','inactive') DEFAULT 'active',
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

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
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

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

CREATE TABLE IF NOT EXISTS `policies` (
    `policy_id` INT AUTO_INCREMENT PRIMARY KEY,
    `bank_id` INT NOT NULL,
    `employee_id` INT,
    `policy_name` VARCHAR(200) NOT NULL,
    `policy_code` VARCHAR(50) NOT NULL UNIQUE,
    `policy_type` ENUM('Home Loan','Personal Loan','Fixed Deposit','Savings Account','Vehicle Loan','Education Loan','Insurance & Wealth') NOT NULL,
    `description` TEXT,
    `interest_rate` DECIMAL(5,2) NOT NULL,
    `tenure_months` INT NOT NULL,
    `min_investment` DECIMAL(15,2) DEFAULT 0,
    `max_investment` DECIMAL(15,2) DEFAULT 0,
    `benefits` TEXT,
    `eligibility` TEXT,
    `terms_conditions` TEXT,
    `status` ENUM('active','inactive','draft','archived') DEFAULT 'active',
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (`bank_id`) REFERENCES `banks`(`bank_id`) ON DELETE CASCADE,
    FOREIGN KEY (`employee_id`) REFERENCES `employees`(`employee_id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `policy_selections` (
    `selection_id` INT AUTO_INCREMENT PRIMARY KEY,
    `client_id` INT NOT NULL,
    `policy_id` INT NOT NULL,
    `selection_date` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `status` ENUM('active','cancelled') DEFAULT 'active',
    UNIQUE KEY `unique_selection` (`client_id`,`policy_id`),
    FOREIGN KEY (`client_id`) REFERENCES `clients`(`client_id`) ON DELETE CASCADE,
    FOREIGN KEY (`policy_id`) REFERENCES `policies`(`policy_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `reviews` (
    `review_id` INT AUTO_INCREMENT PRIMARY KEY,
    `client_id` INT NOT NULL,
    `policy_id` INT NOT NULL,
    `review_title` VARCHAR(200),
    `review_text` TEXT NOT NULL,
    `status` ENUM('pending','approved','flagged') DEFAULT 'pending',
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`client_id`) REFERENCES `clients`(`client_id`) ON DELETE CASCADE,
    FOREIGN KEY (`policy_id`) REFERENCES `policies`(`policy_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `ratings` (
    `rating_id` INT AUTO_INCREMENT PRIMARY KEY,
    `client_id` INT NOT NULL,
    `policy_id` INT NOT NULL,
    `rating_score` TINYINT NOT NULL CHECK(`rating_score` BETWEEN 1 AND 5),
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY `unique_rating` (`client_id`,`policy_id`),
    FOREIGN KEY (`client_id`) REFERENCES `clients`(`client_id`) ON DELETE CASCADE,
    FOREIGN KEY (`policy_id`) REFERENCES `policies`(`policy_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `activity_logs` (
    `log_id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_type` ENUM('client','employee','admin') NOT NULL,
    `user_id` INT NOT NULL,
    `action` VARCHAR(100) NOT NULL,
    `details` TEXT,
    `ip_address` VARCHAR(45),
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `chatbot_interactions` (
    `interaction_id` INT AUTO_INCREMENT PRIMARY KEY,
    `client_id` INT,
    `query` TEXT NOT NULL,
    `response` TEXT NOT NULL,
    `policy_id` INT,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`client_id`) REFERENCES `clients`(`client_id`) ON DELETE SET NULL,
    FOREIGN KEY (`policy_id`) REFERENCES `policies`(`policy_id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ------------------------------------------------------------
-- 3. Seed demo data (banks, admin, client, employee, policies)
-- ------------------------------------------------------------
INSERT IGNORE INTO `banks` (`bank_name`,`bank_code`,`headquarters`,`established_year`) VALUES
('HDFC Bank','HDFC','Mumbai',1994),
('State Bank of India','SBI','Mumbai',1955),
('ICICI Bank','ICICI','Mumbai',1994),
('Axis Bank','AXIS','Mumbai',1993),
('Kotak Mahindra Bank','KOTAK','Mumbai',2003);

-- Admin (password will be hashed by setup script – keep placeholder)
INSERT IGNORE INTO `admins` (`username`,`full_name`,`email`,`password_hash`,`role_level`,`status`)
VALUES ('admin','System Administrator','admin@bankpolicy.com','PLACEHOLDER_HASH','super_admin','active');

-- Client (placeholder hash – will be replaced by setup script)
INSERT IGNORE INTO `clients` (`full_name`,`email`,`phone`,`password_hash`,`occupation`,`annual_income`,`status`)
VALUES ('Rahul Sharma','rahul.sharma@example.com','9876543210','PLACEHOLDER_HASH','Salaried Professional',750000,'active');

-- Employee for HDFC (placeholder hash)
INSERT IGNORE INTO `employees` (`bank_id`,`employee_code`,`full_name`,`email`,`phone`,`password_hash`,`department`,`status`)
SELECT b.`bank_id`,'EMP001','Priya Patel','priya.employee@hdfcbank.com','9123456780','PLACEHOLDER_HASH','Policy Management','active'
FROM `banks` b WHERE b.`bank_code`='HDFC' LIMIT 1;

-- Sample policies (will reference the above bank & employee IDs)
-- Note: we use placeholder values for foreign keys; the setup script rewrites them after inserting.
-- These rows are provided for reference; you can re‑run the Python setup script to generate proper hashes & relations.
INSERT IGNORE INTO `policies` (`bank_id`,`employee_id`,`policy_name`,`policy_code`,`policy_type`,`description`,`interest_rate`,`tenure_months`,`min_investment`,`max_investment`,`benefits`,`eligibility`,`terms_conditions`,`status`)
SELECT b.`bank_id`, e.`employee_id`,
    'HDFC Home Advantage Loan','HDFC-HL-01','Home Loan',
    'A premium home loan product from HDFC Bank with competitive rates and flexible repayment options.',
    8.50,240,500000,10000000,
    'Tax benefits, flexible EMI, no prepayment charges after 12 months.',
    'Minimum income Rs. 25,000/month, age 21-65, CIBIL 700+.',
    'Floating rate linked to MCLR. Insurance mandatory.','active'
FROM `banks` b JOIN `employees` e ON b.`bank_id`=e.`bank_id`
WHERE b.`bank_code`='HDFC' AND e.`employee_code`='EMP001' LIMIT 1;

-- ------------------------------------------------------------
-- 4. Important notes
-- ------------------------------------------------------------
-- * The password fields contain the literal string 'PLACEHOLDER_HASH'.
--   The Python `setup_database.py` script will re‑hash the demo passwords
--   (Client@123, Employee@123, Admin@123) and replace those placeholders.
-- * After creating the database run the Python setup script to:
--       1) Hash passwords correctly
--       2) Insert any missing rows safely
--       3) Verify the schema
-- ------------------------------------------------------------
