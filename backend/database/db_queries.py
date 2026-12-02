"""
Centralized SQL Queries Repository.
Contains parameterized, injection-safe SQL statements for authentication, users, policies, and activities.
"""

# ---------------------------------------------------------
# AUTHENTICATION & USER QUERIES
# ---------------------------------------------------------
FIND_CLIENT_BY_EMAIL = """
    SELECT client_id, full_name, email, phone, password_hash, date_of_birth, occupation, annual_income, address, status, created_at
    FROM clients
    WHERE email = %s;
"""

FIND_CLIENT_BY_ID = """
    SELECT client_id, full_name, email, phone, date_of_birth, occupation, annual_income, address, status, created_at
    FROM clients
    WHERE client_id = %s;
"""

INSERT_CLIENT = """
    INSERT INTO clients (full_name, email, phone, password_hash, date_of_birth, occupation, annual_income, address, status)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'active');
"""

UPDATE_CLIENT_PROFILE = """
    UPDATE clients
    SET full_name = %s, phone = %s, date_of_birth = %s, occupation = %s, annual_income = %s, address = %s
    WHERE client_id = %s;
"""

FIND_EMPLOYEE_BY_IDENTIFIER = """
    SELECT e.employee_id, e.bank_id, e.employee_code, e.full_name, e.email, e.phone, e.password_hash, e.department, e.status,
           b.bank_name, b.bank_code
    FROM employees e
    JOIN banks b ON e.bank_id = b.bank_id
    WHERE e.email = %s OR e.employee_code = %s;
"""

FIND_ADMIN_BY_IDENTIFIER = """
    SELECT admin_id, username, full_name, email, password_hash, role_level, status, created_at
    FROM admins
    WHERE email = %s OR username = %s;
"""

# ---------------------------------------------------------
# CLIENT DASHBOARD QUERIES
# ---------------------------------------------------------
GET_CLIENT_STATS = """
    SELECT 
        (SELECT COUNT(*) FROM policy_selections WHERE client_id = %s) AS total_selected_policies,
        (SELECT COUNT(*) FROM policies WHERE status = 'active') AS total_available_policies,
        (SELECT COUNT(*) FROM reviews WHERE client_id = %s) AS total_reviews_written,
        (SELECT COUNT(*) FROM ratings WHERE client_id = %s) AS total_ratings_given;
"""

GET_CLIENT_RECENT_SELECTIONS = """
    SELECT ps.selection_id, ps.selection_date, ps.status AS selection_status, ps.client_notes,
           p.policy_id, p.policy_name, p.policy_type, p.interest_rate, p.tenure_months,
           b.bank_name, b.bank_code
    FROM policy_selections ps
    JOIN policies p ON ps.policy_id = p.policy_id
    JOIN banks b ON p.bank_id = b.bank_id
    WHERE ps.client_id = %s
    ORDER BY ps.created_at DESC
    LIMIT 5;
"""

GET_RECOMMENDED_POLICIES_PREVIEW = """
    SELECT p.policy_id, p.policy_name, p.policy_type, p.interest_rate, p.tenure_months, p.min_investment,
           b.bank_name, b.bank_code,
           COALESCE(ROUND(AVG(r.score), 1), 0.0) AS average_rating
    FROM policies p
    JOIN banks b ON p.bank_id = b.bank_id
    LEFT JOIN ratings r ON p.policy_id = r.policy_id
    WHERE p.status = 'active'
    GROUP BY p.policy_id, b.bank_id
    ORDER BY p.interest_rate ASC
    LIMIT 4;
"""

# ---------------------------------------------------------
# ACTIVITY AUDIT LOG QUERIES
# ---------------------------------------------------------
INSERT_USER_ACTIVITY = """
    INSERT INTO user_activities (user_type, user_id, action_type, description, ip_address, user_agent)
    VALUES (%s, %s, %s, %s, %s, %s);
"""

GET_CLIENT_ACTIVITIES = """
    SELECT activity_id, action_type, description, created_at
    FROM user_activities
    WHERE user_type = 'client' AND user_id = %s
    ORDER BY created_at DESC
    LIMIT %s;
"""

GET_SYSTEM_ACTIVITIES = """
    SELECT activity_id, user_type, user_id, action_type, description, ip_address, created_at
    FROM user_activities
    ORDER BY created_at DESC
    LIMIT %s;
"""

# ---------------------------------------------------------
# SYSTEM METRICS QUERIES
# ---------------------------------------------------------
GET_ADMIN_SYSTEM_METRICS = """
    SELECT * FROM vw_admin_system_metrics;
"""

# ---------------------------------------------------------
# EMPLOYEE SPECIFIC QUERIES
# ---------------------------------------------------------
GET_EMPLOYEE_DASHBOARD_STATS = """
    SELECT 
        (SELECT COUNT(*) FROM policies WHERE bank_id = %s) AS total_bank_policies,
        (SELECT COUNT(*) FROM policies WHERE bank_id = %s AND status = 'active') AS active_bank_policies,
        (SELECT COUNT(DISTINCT ps.client_id)
         FROM policy_selections ps
         JOIN policies p ON ps.policy_id = p.policy_id
         WHERE p.bank_id = %s) AS enrolled_clients_count,
        (SELECT COALESCE(ROUND(AVG(r.score), 1), 0.0)
         FROM ratings r
         JOIN policies p ON r.policy_id = p.policy_id
         WHERE p.bank_id = %s) AS average_policy_rating;
"""

GET_BANK_POLICIES = """
    SELECT p.policy_id, p.bank_id, p.policy_name, p.policy_code, p.policy_type,
           p.description, p.benefits, p.eligibility, p.terms_conditions,
           p.min_investment, p.max_investment, p.interest_rate, p.tenure_months,
           p.status, p.created_at, p.updated_at,
           b.bank_name, b.bank_code,
           COALESCE(ROUND(AVG(r.score), 1), 0.0) AS average_rating,
           COUNT(DISTINCT ps.selection_id) AS total_enrolled
    FROM policies p
    JOIN banks b ON p.bank_id = b.bank_id
    LEFT JOIN ratings r ON p.policy_id = r.policy_id
    LEFT JOIN policy_selections ps ON p.policy_id = ps.policy_id
    WHERE p.bank_id = %s
    GROUP BY p.policy_id, b.bank_id
    ORDER BY p.created_at DESC;
"""

GET_BANK_CLIENT_ACTIVITIES = """
    SELECT ua.activity_id, ua.user_type, ua.user_id, ua.action_type, ua.description, ua.created_at,
           COALESCE(c.full_name, 'Anonymous / Guest') AS client_name,
           COALESCE(c.email, 'N/A') AS client_email
    FROM user_activities ua
    LEFT JOIN clients c ON ua.user_id = c.client_id AND ua.user_type = 'client'
    WHERE ua.description LIKE %s OR ua.action_type IN ('POLICY_SELECT', 'SUBMIT_REVIEW', 'SEARCH_POLICY')
    ORDER BY ua.created_at DESC
    LIMIT %s;
"""

# ---------------------------------------------------------
# ADMIN SPECIFIC QUERIES
# ---------------------------------------------------------
GET_ALL_CLIENTS = """
    SELECT client_id, full_name, email, phone, date_of_birth, occupation, annual_income, address, status, created_at
    FROM clients
    ORDER BY created_at DESC;
"""

UPDATE_CLIENT_STATUS = """
    UPDATE clients
    SET status = %s
    WHERE client_id = %s;
"""

GET_ALL_EMPLOYEES = """
    SELECT e.employee_id, e.bank_id, e.employee_code, e.full_name, e.email, e.phone, e.department, e.status, e.created_at,
           b.bank_name, b.bank_code
    FROM employees e
    JOIN banks b ON e.bank_id = b.bank_id
    ORDER BY e.created_at DESC;
"""

INSERT_EMPLOYEE = """
    INSERT INTO employees (bank_id, employee_code, full_name, email, phone, password_hash, department, status)
    VALUES (%s, %s, %s, %s, %s, %s, %s, 'active');
"""

UPDATE_EMPLOYEE_STATUS = """
    UPDATE employees
    SET status = %s
    WHERE employee_id = %s;
"""

GET_ALL_BANKS = """
    SELECT bank_id, bank_name, bank_code, head_office, contact_email, status
    FROM banks
    ORDER BY bank_name ASC;
"""

GET_REPORT_BANK_BREAKDOWN = """
    SELECT b.bank_id, b.bank_name, b.bank_code,
           COUNT(DISTINCT p.policy_id) AS total_policies,
           COUNT(DISTINCT ps.selection_id) AS total_enrolled_clients,
           COALESCE(ROUND(AVG(r.score), 1), 0.0) AS average_rating
    FROM banks b
    LEFT JOIN policies p ON b.bank_id = p.bank_id
    LEFT JOIN policy_selections ps ON p.policy_id = ps.policy_id
    LEFT JOIN ratings r ON p.policy_id = r.policy_id
    GROUP BY b.bank_id
    ORDER BY total_policies DESC;
"""

GET_REPORT_CATEGORY_BREAKDOWN = """
    SELECT policy_type, COUNT(*) AS count,
           ROUND(AVG(interest_rate), 2) AS avg_interest_rate
    FROM policies
    GROUP BY policy_type
    ORDER BY count DESC;
"""

# ---------------------------------------------------------
# RATINGS QUERIES
# ---------------------------------------------------------
UPSERT_RATING = """
    INSERT INTO ratings (client_id, policy_id, score)
    VALUES (%s, %s, %s)
    ON DUPLICATE KEY UPDATE score = VALUES(score), updated_at = CURRENT_TIMESTAMP;
"""

GET_POLICY_RATINGS_SUMMARY = """
    SELECT 
        COALESCE(ROUND(AVG(score), 1), 0.0) AS average_score,
        COUNT(*) AS total_ratings,
        SUM(CASE WHEN score = 5 THEN 1 ELSE 0 END) AS five_stars,
        SUM(CASE WHEN score = 4 THEN 1 ELSE 0 END) AS four_stars,
        SUM(CASE WHEN score = 3 THEN 1 ELSE 0 END) AS three_stars,
        SUM(CASE WHEN score = 2 THEN 1 ELSE 0 END) AS two_stars,
        SUM(CASE WHEN score = 1 THEN 1 ELSE 0 END) AS one_star
    FROM ratings
    WHERE policy_id = %s;
"""

# ---------------------------------------------------------
# REVIEWS QUERIES
# ---------------------------------------------------------
INSERT_REVIEW = """
    INSERT INTO reviews (client_id, policy_id, review_title, review_text, status)
    VALUES (%s, %s, %s, %s, 'approved');
"""

GET_APPROVED_REVIEWS_FOR_POLICY = """
    SELECT rev.review_id, rev.client_id, rev.policy_id, rev.review_title, rev.review_text,
           rev.status, rev.created_at,
           c.full_name AS client_name,
           p.policy_name, b.bank_name,
           COALESCE(r.score, 5) AS rating_score
    FROM reviews rev
    JOIN clients c ON rev.client_id = c.client_id
    JOIN policies p ON rev.policy_id = p.policy_id
    JOIN banks b ON p.bank_id = b.bank_id
    LEFT JOIN ratings r ON rev.client_id = r.client_id AND rev.policy_id = r.policy_id
    WHERE rev.policy_id = %s AND rev.status = 'approved'
    ORDER BY rev.created_at DESC;
"""

GET_CLIENT_REVIEWS = """
    SELECT rev.review_id, rev.client_id, rev.policy_id, rev.review_title, rev.review_text,
           rev.status, rev.created_at,
           p.policy_name, b.bank_name,
           COALESCE(r.score, 5) AS rating_score
    FROM reviews rev
    JOIN policies p ON rev.policy_id = p.policy_id
    JOIN banks b ON p.bank_id = b.bank_id
    LEFT JOIN ratings r ON rev.client_id = r.client_id AND rev.policy_id = r.policy_id
    WHERE rev.client_id = %s
    ORDER BY rev.created_at DESC;
"""

GET_ALL_REVIEWS_FOR_ADMIN = """
    SELECT rev.review_id, rev.client_id, rev.policy_id, rev.review_title, rev.review_text,
           rev.status, rev.created_at,
           c.full_name AS client_name, c.email AS client_email,
           p.policy_name, b.bank_name,
           COALESCE(r.score, 5) AS rating_score
    FROM reviews rev
    JOIN clients c ON rev.client_id = c.client_id
    JOIN policies p ON rev.policy_id = p.policy_id
    JOIN banks b ON p.bank_id = b.bank_id
    LEFT JOIN ratings r ON rev.client_id = r.client_id AND rev.policy_id = r.policy_id
    ORDER BY rev.created_at DESC;
"""

UPDATE_REVIEW_STATUS = """
    UPDATE reviews
    SET status = %s
    WHERE review_id = %s;
"""

# ---------------------------------------------------------
# POLICY SELECTION / ENROLLMENT QUERIES
# ---------------------------------------------------------
INSERT_POLICY_SELECTION = """
    INSERT INTO policy_selections (client_id, policy_id, selection_date, status, client_notes)
    VALUES (%s, %s, CURRENT_DATE(), 'active', %s)
    ON DUPLICATE KEY UPDATE status = 'active', client_notes = VALUES(client_notes);
"""

GET_CLIENT_ENROLLED_POLICIES = """
    SELECT ps.selection_id, ps.client_id, ps.policy_id, ps.selection_date, ps.status AS selection_status, ps.client_notes, ps.created_at,
           p.policy_name, p.policy_code, p.policy_type, p.interest_rate, p.tenure_months, p.min_investment, p.max_investment,
           p.description, p.benefits,
           b.bank_name, b.bank_code,
           COALESCE(ROUND(AVG(r.score), 1), 0.0) AS average_rating
    FROM policy_selections ps
    JOIN policies p ON ps.policy_id = p.policy_id
    JOIN banks b ON p.bank_id = b.bank_id
    LEFT JOIN ratings r ON p.policy_id = r.policy_id
    WHERE ps.client_id = %s
    GROUP BY ps.selection_id, p.policy_id, b.bank_id
    ORDER BY ps.selection_date DESC;
"""

DELETE_POLICY_SELECTION = """
    DELETE FROM policy_selections
    WHERE selection_id = %s AND client_id = %s;
"""

# ---------------------------------------------------------
# CHATBOT INTERACTION QUERIES
# ---------------------------------------------------------
INSERT_CHATBOT_INTERACTION = """
    INSERT INTO chatbot_interactions (client_id, policy_id, query, response, user_query, bot_response, intent_detected, confidence_score)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
"""

GET_CLIENT_CHAT_HISTORY = """
    SELECT ci.interaction_id, ci.client_id, ci.policy_id, ci.user_query, ci.bot_response, ci.intent_detected, ci.created_at,
           COALESCE(p.policy_name, 'General Inquiry') AS policy_name,
           COALESCE(b.bank_name, 'All Banks') AS bank_name
    FROM chatbot_interactions ci
    LEFT JOIN policies p ON ci.policy_id = p.policy_id
    LEFT JOIN banks b ON p.bank_id = b.bank_id
    WHERE ci.client_id = %s
    ORDER BY ci.created_at ASC
    LIMIT %s;
"""

# ---------------------------------------------------------
# ACTIVITY MONITORING QUERIES
# ---------------------------------------------------------
GET_SYSTEM_ACTIVITIES = """
    SELECT ua.activity_id, ua.user_type, ua.user_id, ua.action_type, ua.description,
           ua.ip_address, ua.user_agent, ua.created_at,
           CASE 
               WHEN ua.user_type = 'client' THEN COALESCE(c.full_name, c.email, 'Client')
               WHEN ua.user_type = 'employee' THEN COALESCE(e.full_name, e.email, 'Bank Employee')
               WHEN ua.user_type = 'admin' THEN COALESCE(a.full_name, a.email, 'Administrator')
               ELSE 'System/Guest'
           END AS user_display_name
    FROM user_activities ua
    LEFT JOIN clients c ON ua.user_id = c.client_id AND ua.user_type = 'client'
    LEFT JOIN employees e ON ua.user_id = e.employee_id AND ua.user_type = 'employee'
    LEFT JOIN admins a ON ua.user_id = a.admin_id AND ua.user_type = 'admin'
    ORDER BY ua.created_at DESC
    LIMIT %s OFFSET %s;
"""

COUNT_SYSTEM_ACTIVITIES = """
    SELECT COUNT(*) AS total FROM user_activities;
"""

GET_MY_ACTIVITIES = """
    SELECT activity_id, user_type, user_id, action_type, description, ip_address, created_at
    FROM user_activities
    WHERE user_type = %s AND user_id = %s
    ORDER BY created_at DESC
    LIMIT %s;
"""

GET_DISTINCT_ACTION_TYPES = """
    SELECT DISTINCT action_type FROM user_activities ORDER BY action_type ASC;
"""

CHECK_POLICY_EXISTS_AND_ACTIVE = """
    SELECT policy_id, policy_name, status, bank_id
    FROM policies
    WHERE policy_id = %s;
"""

GET_ADMIN_SYSTEM_METRICS_DIRECT = """
    SELECT 
        (SELECT COUNT(*) FROM clients) AS total_clients,
        (SELECT COUNT(*) FROM employees) AS total_employees,
        (SELECT COUNT(*) FROM policies) AS total_policies,
        (SELECT COUNT(*) FROM ratings) AS total_ratings,
        (SELECT COUNT(*) FROM reviews) AS total_reviews,
        (SELECT COUNT(*) FROM banks) AS total_banks;
"""







