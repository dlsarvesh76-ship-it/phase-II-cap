# REST API Specification Document

## Project: POLICY INFO WEBSITE FOR BANKING CLIENTS

This document provides formal API specifications for all backend endpoints across the platform.

---

### Global API Conventions

* **Base URL:** `http://127.0.0.1:5000`
* **Default Content-Type:** `application/json`
* **Authentication Header:** `Authorization: Bearer <token>`
* **Standard Success Envelope:**
  ```json
  {
    "success": true,
    "message": "Descriptive success message",
    "data": { ... } or [ ... ],
    "error": null
  }
  ```
* **Standard Error Envelope:**
  ```json
  {
    "success": false,
    "message": "Descriptive error message",
    "data": null,
    "error": "ERROR_CODE"
  }
  ```

---

## 1. Authentication APIs (`/api/auth`)

### 1.1 Client Registration
* **Endpoint:** `/api/auth/register`
* **HTTP Method:** `POST`
* **Purpose:** Register a new retail client account.
* **Authentication Required:** No (Public)
* **Required Role:** None
* **Request Body:**
  ```json
  {
    "full_name": "Rohan Sharma",
    "email": "rohan.sharma@example.com",
    "phone": "9876543210",
    "password": "SecurePassword@123",
    "date_of_birth": "1995-05-15",
    "occupation": "Software Engineer",
    "annual_income": 950000.00,
    "address": "Mumbai, Maharashtra"
  }
  ```
* **Success Response (201 Created):**
  ```json
  {
    "success": true,
    "message": "Client account registered successfully.",
    "data": {
      "token": "eyJ1c2VyX2lkIjoyLCJyb2xlIjoiY2xpZW50Ii...<signature>",
      "user": {
        "client_id": 2,
        "full_name": "Rohan Sharma",
        "email": "rohan.sharma@example.com",
        "phone": "9876543210",
        "role": "client"
      }
    }
  }
  ```
* **Error Response (400 / 409):**
  ```json
  {
    "success": false,
    "message": "An account with this email address already exists.",
    "error": "REGISTRATION_FAILED"
  }
  ```

---

### 1.2 User Login (Multi-Role)
* **Endpoint:** `/api/auth/login`
* **HTTP Method:** `POST`
* **Purpose:** Authenticate users across Client, Employee, or Administrator roles.
* **Authentication Required:** No (Public)
* **Required Role:** None
* **Request Body:**
  ```json
  {
    "identifier": "rohan.sharma@example.com",
    "password": "SecurePassword@123",
    "role": "client"
  }
  ```
* **Success Response (200 OK):**
  ```json
  {
    "success": true,
    "message": "Client authenticated successfully.",
    "data": {
      "token": "<bearer_token>",
      "user": {
        "client_id": 2,
        "full_name": "Rohan Sharma",
        "email": "rohan.sharma@example.com",
        "role": "client"
      }
    }
  }
  ```
* **Error Response (401 Unauthorized):**
  ```json
  {
    "success": false,
    "message": "Invalid login credentials. Incorrect password.",
    "error": "LOGIN_FAILED"
  }
  ```

---

### 1.3 User Logout
* **Endpoint:** `/api/auth/logout`
* **HTTP Method:** `POST`
* **Purpose:** Invalidate session token and record `LOGOUT` audit log.
* **Authentication Required:** Yes
* **Required Role:** Any (`client`, `employee`, `admin`)
* **Success Response (200 OK):**
  ```json
  {
    "success": true,
    "message": "Logged out successfully.",
    "data": null
  }
  ```

---

### 1.4 Get Profile (`/me`)
* **Endpoint:** `/api/auth/me`
* **HTTP Method:** `GET`
* **Purpose:** Fetch current authenticated user's profile based on Bearer token.
* **Authentication Required:** Yes
* **Required Role:** Any (`client`, `employee`, `admin`)
* **Success Response (200 OK):**
  ```json
  {
    "success": true,
    "message": "User profile retrieved successfully.",
    "data": {
      "client_id": 2,
      "full_name": "Rohan Sharma",
      "email": "rohan.sharma@example.com",
      "role": "client"
    }
  }
  ```

---

## 2. Policy APIs (`/api/policies`)

### 2.1 Discover & Search Policies
* **Endpoints:**
  * `GET /api/policies`
  * `GET /api/policies/search`
* **HTTP Method:** `GET`
* **Purpose:** Discover, filter, and search active banking policies with pagination.
* **Authentication Required:** No (Optional for tracking search history)
* **Query Parameters:**
  * `bank` (string) - Bank name match (e.g. `SBI`)
  * `bank_id` (integer) - Institution ID
  * `policy_type` (string) - Category (`Home Loan`, `Fixed Deposit`, etc.)
  * `keyword` (string) - Free-text query
  * `min_rate` / `max_rate` (float) - Interest rate filter
  * `sort_by` (string) - `rate_asc`, `rate_desc`, `rating_desc`, `newest`
  * `page` (integer) - Page number (default: 1)
  * `limit` (integer) - Results per page (default: 20)
* **Success Response (200 OK):**
  ```json
  {
    "success": true,
    "message": "Found 12 matching policies.",
    "data": {
      "policies": [
        {
          "policy_id": 1,
          "bank_name": "HDFC Bank",
          "policy_name": "HDFC Home Loan",
          "policy_type": "Home Loan",
          "interest_rate": 8.45,
          "tenure_months": 240,
          "average_rating": 4.6
        }
      ],
      "pagination": {
        "total": 12,
        "page": 1,
        "limit": 20,
        "total_pages": 1
      }
    }
  }
  ```

---

### 2.2 Get Policy Specifications
* **Endpoint:** `/api/policies/<id>`
* **HTTP Method:** `GET`
* **Purpose:** Retrieve comprehensive terms, benefits, eligibility, and verified reviews.
* **Authentication Required:** No
* **Success Response (200 OK):**
  ```json
  {
    "success": true,
    "message": "Policy specifications retrieved successfully.",
    "data": {
      "policy_id": 1,
      "policy_name": "HDFC Home Loan",
      "benefits": "Zero foreclosure penalty...",
      "eligibility": "Salaried individuals min 50k...",
      "terms_conditions": "Linked to external repo rate...",
      "reviews": [ ... ]
    }
  }
  ```

---

### 2.3 Select Policy (Canonical)
* **Endpoint:** `/api/policies/<id>/select`
* **HTTP Method:** `POST`
* **Purpose:** Client records enrollment in a policy.
* **Authentication Required:** Yes
* **Required Role:** `client`
* **Request Body:**
  ```json
  {
    "client_notes": "Selected for home purchase in Pune."
  }
  ```
* **Success Response (201 Created):**
  ```json
  {
    "success": true,
    "message": "Policy successfully added to your enrolled portfolio.",
    "data": {
      "selection_id": 5,
      "policy_id": 1,
      "policy_name": "HDFC Home Loan",
      "status": "active"
    }
  }
  ```

---

## 3. Client Portal APIs (`/api/client`)

* `GET /api/client/dashboard` - Client overview metrics, recent selections, recommendations.
* `GET /api/client/profile` - Full client profile.
* `PUT /api/client/profile` - Update full name, phone, occupation, income, address.
* `GET /api/client/my-policies` - List all enrolled policies taken by this client.
* `GET /api/client/activities` - View caller's activity audit feed.

---

## 4. Bank Employee APIs (`/api/employee`)

* `POST /api/employee/login` - Dedicated staff login.
* `GET  /api/employee/profile` - Staff profile & bank institution info.
* `GET  /api/employee/dashboard` - Bank operational metrics.
* `GET  /api/employee/policies` - List policies belonging to employee's bank.
* `POST /api/employee/policies` - Create policy (strictly bound to employee's bank).
* `PUT  /api/employee/policies/<id>` - Update policy (enforces bank ownership).
* `DELETE /api/employee/policies/<id>` - Archive policy (enforces bank ownership).
* `GET  /api/employee/activity` - Stream of client activity on the bank's policies.
* `POST /api/employee/logout` - Staff logout.

---

## 5. Administrator Governance APIs (`/api/admin`)

* `GET  /api/admin/dashboard` - Platform KPIs, recent clients, system audit logs.
* `GET  /api/admin/statistics` - Precise counts (clients, staff, policies, reviews, ratings).
* `GET  /api/admin/clients` - Directory of registered retail clients.
* `PUT  /api/admin/clients/<id>/status` - Toggle client status (`active` / `suspended`).
* `GET  /api/admin/employees` - Directory of staff across all banks.
* `POST /api/admin/employees` - Provision a new staff account.
* `PUT  /api/admin/employees/<id>/status` - Toggle employee status (`active` / `suspended`).
* `GET  /api/admin/banks` - List commercial partner banks.
* `GET  /api/admin/reports` - Aggregate analytics by bank and product category.

---

## 6. Policy Selections & Comparisons (`/api/selections`)

* `POST /api/selections` - Record policy enrollment.
* `GET  /api/selections/my-policies` - Retrieve enrolled portfolio.
* `DELETE /api/selections/<id>` - Un-enroll policy from client portfolio.
* `POST /api/selections/compare` - Side-by-side comparison for 2 to 4 policy IDs.
  * Request Body: `{"policy_ids": [1, 2, 3]}`
* `GET  /api/selections/recommendations` - Profile-aligned policy recommendations.

---

## 7. Ratings & Reviews APIs (`/api/ratings` & `/api/reviews`)

* `POST /api/ratings` - Submit 1–5 star rating for an active policy.
* `GET  /api/ratings/<policy_id>` - Star distribution breakdown and average.
* `POST /api/reviews` - Submit qualitative review with optional score.
* `GET  /api/reviews/policy/<policy_id>` - Approved reviews feed.
* `GET  /api/reviews/my` - Client's personal review history.
* `GET  /api/reviews/admin` - Admin moderation queue.
* `PUT  /api/reviews/<id>/status` - Moderate review (`approved`, `flagged`).

---

## 8. AI Chatbot Assistant APIs (`/api/chatbot`)

### 8.1 Ask AI Assistant
* **Endpoint:** `/api/chatbot/message`
* **HTTP Method:** `POST`
* **Purpose:** Natural language policy inquiries with policy context injection and guaranteed offline deterministic fallback.
* **Authentication Required:** Optional (Records client interaction if logged in)
* **Request Body:**
  ```json
  {
    "query": "What are the eligibility criteria and interest rates?",
    "policy_id": 1
  }
  ```
* **Success Response (200 OK):**
  ```json
  {
    "success": true,
    "message": "AI response generated successfully.",
    "data": {
      "interaction_id": 4,
      "query": "What are the eligibility criteria and interest rates?",
      "response": "**Interest Rate & Tenure for HDFC Home Loan (HDFC Bank):**\n\n• Annual Interest Rate: **8.45% p.a.**\n• Maximum Contract Tenure: **240 Months** (20.0 Years)\n\n*Notice: This response is for educational and informational purposes based on registered banking terms. This system is not a certified financial advisor or legal counsel. The final financial commitment rests solely with the client.*",
      "intent_detected": "policy_interest_rate",
      "confidence_score": 0.95,
      "engine_used": "deterministic_fallback_engine",
      "policy_id": 1
    }
  }
  ```

### 8.2 Client Chat History
* **Endpoint:** `/api/chatbot/history`
* **HTTP Method:** `GET`
* **Purpose:** Retrieve client's past conversation exchanges.
* **Authentication Required:** Yes (`client`)
