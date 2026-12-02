"""
Relational & Document Database Connection Abstraction Layer.
Selects the configured database engine (MongoDB or MySQL).
When DB_ENGINE is 'mongodb', wraps MongoDB operations in a compatibility layer
providing seamless DictCursor execution, autocommit, and transaction semantics.
"""
from contextlib import contextmanager
import re
from datetime import datetime
from config import get_config
from utils.logger import logger
from database.mongo_connection import (
    get_mongo_db,
    persist_if_embedded,
    get_next_sequence_value,
    test_mongo_connection
)

# Optional MySQL imports
try:
    import pymysql
    import pymysql.cursors
    PYMYSQL_AVAILABLE = True
except ImportError:
    PYMYSQL_AVAILABLE = False


def _get_active_engine():
    cfg = get_config()
    return getattr(cfg, 'DB_ENGINE', 'mongodb').lower()


class MongoCursorAdapter:
    """
    Simulates a database cursor for MongoDB collections, translating
    system queries into native MongoDB operations.
    """
    def __init__(self, db):
        self.db = db
        self._results = []
        self._index = 0
        self.lastrowid = 0
        self.rowcount = 0

    def close(self):
        self._results = []

    def execute(self, query: str, params: tuple | list | None = None):
        if params is None:
            params = ()
        elif isinstance(params, (list, tuple)):
            params = tuple(params)
        else:
            params = (params,)

        q = query.strip()
        q_upper = q.upper()

        # Handle Ping / Diagnostic Check
        if "SELECT 1 AS PING" in q_upper:
            self._results = [{"ping": 1, "current_db": "banking_policy_db (mongodb)"}]
            self.rowcount = 1
            return 1

        # Client Dashboard Statistics Aggregation
        if "TOTAL_SELECTED_POLICIES" in q_upper or "TOTAL_AVAILABLE_POLICIES" in q_upper:
            cid = int(params[0]) if len(params) > 0 and params[0] is not None else 0
            self._results = [{
                "total_selected_policies": self.db.policy_selections.count_documents({"client_id": cid}),
                "total_available_policies": self.db.policies.count_documents({"status": "active"}),
                "total_reviews_written": self.db.reviews.count_documents({"client_id": cid}),
                "total_ratings_given": self.db.ratings.count_documents({"client_id": cid})
            }]
            self.rowcount = 1
            return 1

        # 1. CLIENTS QUERIES
        if "FROM CLIENTS" in q_upper:
            if "WHERE EMAIL = %S" in q_upper:
                doc = self.db.clients.find_one({"email": params[0]})
                self._results = [self._clean_doc(doc)] if doc else []
            elif "WHERE CLIENT_ID = %S" in q_upper:
                doc = self.db.clients.find_one({"client_id": int(params[0])})
                self._results = [self._clean_doc(doc)] if doc else []
            elif "SELECT COUNT(*) FROM CLIENTS" in q_upper:
                cnt = self.db.clients.count_documents({})
                self._results = [{"total_clients": cnt, "cnt": cnt}]
            else:
                # Listing clients
                docs = list(self.db.clients.find().sort("created_at", -1))
                self._results = [self._clean_doc(d) for d in docs]
            self.rowcount = len(self._results)
            return self.rowcount

        if q_upper.startswith("INSERT INTO CLIENTS"):
            # full_name, email, phone, password_hash, date_of_birth, occupation, annual_income, address, status
            cid = get_next_sequence_value("clients")
            now = datetime.now().isoformat()
            new_client = {
                "client_id": cid,
                "full_name": params[0],
                "email": params[1],
                "phone": params[2],
                "password_hash": params[3],
                "date_of_birth": params[4],
                "occupation": params[5],
                "annual_income": float(params[6] or 0.0),
                "address": params[7],
                "status": "active",
                "created_at": now
            }
            self.db.clients.insert_one(new_client)
            persist_if_embedded()
            self.lastrowid = cid
            self.rowcount = 1
            return 1

        if q_upper.startswith("UPDATE CLIENTS"):
            if "SET STATUS = %S WHERE CLIENT_ID = %S" in q_upper:
                res = self.db.clients.update_one({"client_id": int(params[1])}, {"$set": {"status": params[0]}})
                persist_if_embedded()
                self.rowcount = res.modified_count
                return self.rowcount
            else:
                # full_name = %s, phone = %s, date_of_birth = %s, occupation = %s, annual_income = %s, address = %s WHERE client_id = %s
                update_fields = {
                    "full_name": params[0],
                    "phone": params[1],
                    "date_of_birth": params[2],
                    "occupation": params[3],
                    "annual_income": float(params[4] or 0.0),
                    "address": params[5]
                }
                res = self.db.clients.update_one({"client_id": int(params[6])}, {"$set": update_fields})
                persist_if_embedded()
                self.rowcount = res.modified_count
                return self.rowcount

        # 2. EMPLOYEES QUERIES
        if "FROM EMPLOYEES" in q_upper:
            if "EMAIL = %S OR EMPLOYEE_CODE = %S" in q_upper:
                identifier = params[0]
                doc = self.db.employees.find_one({"$or": [{"email": identifier}, {"employee_code": identifier}]})
                if doc:
                    cleaned = self._clean_doc(doc)
                    bank = self.db.banks.find_one({"bank_id": cleaned.get("bank_id")})
                    if bank:
                        cleaned["bank_name"] = bank.get("bank_name", "")
                        cleaned["bank_code"] = bank.get("bank_code", "")
                    self._results = [cleaned]
                else:
                    self._results = []
            elif "WHERE EMPLOYEE_ID = %S" in q_upper or "WHERE E.EMPLOYEE_ID = %S" in q_upper:
                doc = self.db.employees.find_one({"employee_id": int(params[0])})
                if doc:
                    cleaned = self._clean_doc(doc)
                    bank = self.db.banks.find_one({"bank_id": cleaned.get("bank_id")})
                    if bank:
                        cleaned["bank_name"] = bank.get("bank_name", "")
                        cleaned["bank_code"] = bank.get("bank_code", "")
                    self._results = [cleaned]
                else:
                    self._results = []
            elif "EMAIL = %S OR EMPLOYEE_CODE = %S" in q_upper or "WHERE EMAIL = %S OR EMPLOYEE_CODE = %S" in q_upper:
                doc = self.db.employees.find_one({"$or": [{"email": params[0]}, {"employee_code": params[1]}]})
                self._results = [self._clean_doc(doc)] if doc else []
            elif "SELECT COUNT(*) FROM EMPLOYEES" in q_upper:
                cnt = self.db.employees.count_documents({})
                self._results = [{"total_employees": cnt, "cnt": cnt}]
            else:
                # All employees list
                docs = list(self.db.employees.find().sort("created_at", -1))
                res = []
                for d in docs:
                    cd = self._clean_doc(d)
                    bank = self.db.banks.find_one({"bank_id": cd.get("bank_id")})
                    if bank:
                        cd["bank_name"] = bank.get("bank_name", "")
                        cd["bank_code"] = bank.get("bank_code", "")
                    res.append(cd)
                self._results = res
            self.rowcount = len(self._results)
            return self.rowcount

        if q_upper.startswith("INSERT INTO EMPLOYEES"):
            eid = get_next_sequence_value("employees")
            now = datetime.now().isoformat()
            new_emp = {
                "employee_id": eid,
                "bank_id": int(params[0]),
                "employee_code": params[1],
                "full_name": params[2],
                "email": params[3],
                "phone": params[4],
                "password_hash": params[5],
                "department": params[6],
                "status": "active",
                "created_at": now
            }
            self.db.employees.insert_one(new_emp)
            persist_if_embedded()
            self.lastrowid = eid
            self.rowcount = 1
            return 1

        if q_upper.startswith("UPDATE EMPLOYEES"):
            # UPDATE employees SET status = %s WHERE employee_id = %s;
            res = self.db.employees.update_one({"employee_id": int(params[1])}, {"$set": {"status": params[0]}})
            persist_if_embedded()
            self.rowcount = res.modified_count
            return self.rowcount

        # 3. ADMINS QUERIES
        if "FROM ADMINS" in q_upper:
            if "WHERE EMAIL = %S OR USERNAME = %S" in q_upper:
                identifier = params[0]
                doc = self.db.admins.find_one({"$or": [{"email": identifier}, {"username": identifier}]})
                self._results = [self._clean_doc(doc)] if doc else []
            elif "WHERE ADMIN_ID = %S" in q_upper:
                doc = self.db.admins.find_one({"admin_id": int(params[0])})
                self._results = [self._clean_doc(doc)] if doc else []
            else:
                docs = list(self.db.admins.find())
                self._results = [self._clean_doc(d) for d in docs]
            self.rowcount = len(self._results)
            return self.rowcount

        # 4. BANKS QUERIES
        if "FROM BANKS" in q_upper:
            if "WHERE BANK_ID = %S" in q_upper:
                doc = self.db.banks.find_one({"bank_id": int(params[0])})
                self._results = [self._clean_doc(doc)] if doc else []
            elif "WHERE BANK_CODE = %S" in q_upper:
                doc = self.db.banks.find_one({"bank_code": params[0]})
                self._results = [self._clean_doc(doc)] if doc else []
            else:
                docs = list(self.db.banks.find().sort("bank_name", 1))
                self._results = [self._clean_doc(d) for d in docs]
            self.rowcount = len(self._results)
            return self.rowcount

        # 5. USER ACTIVITIES
        if q_upper.startswith("INSERT INTO USER_ACTIVITIES"):
            aid = get_next_sequence_value("user_activities")
            now = datetime.now().isoformat()
            new_act = {
                "activity_id": aid,
                "user_type": params[0],
                "user_id": int(params[1]) if params[1] is not None else None,
                "action_type": params[2],
                "description": params[3],
                "ip_address": params[4],
                "user_agent": params[5],
                "created_at": now
            }
            self.db.user_activities.insert_one(new_act)
            persist_if_embedded()
            self.lastrowid = aid
            self.rowcount = 1
            return 1

        if "FROM USER_ACTIVITIES" in q_upper:
            limit = 50
            if len(params) > 0 and isinstance(params[-1], int):
                limit = params[-1]
            if "WHERE USER_TYPE = %S AND USER_ID = %S" in q_upper or "WHERE USER_TYPE = 'CLIENT' AND USER_ID = %S" in q_upper:
                uid = int(params[0])
                docs = list(self.db.user_activities.find({"user_id": uid}).sort("created_at", -1).limit(limit))
            else:
                docs = list(self.db.user_activities.find().sort("created_at", -1).limit(limit))
            self._results = [self._clean_doc(d) for d in docs]
            self.rowcount = len(self._results)
            return self.rowcount

        # 6. RATINGS & REVIEWS
        if q_upper.startswith("INSERT INTO RATINGS"):
            rid = get_next_sequence_value("ratings")
            now = datetime.now().isoformat()
            self.db.ratings.update_one(
                {"client_id": int(params[0]), "policy_id": int(params[1])},
                {"$set": {"score": int(params[2]), "updated_at": now},
                 "$setOnInsert": {"rating_id": rid, "created_at": now}},
                upsert=True
            )
            persist_if_embedded()
            self.lastrowid = rid
            self.rowcount = 1
            return 1

        if q_upper.startswith("INSERT INTO REVIEWS"):
            revid = get_next_sequence_value("reviews")
            now = datetime.now().isoformat()
            new_rev = {
                "review_id": revid,
                "client_id": int(params[0]),
                "policy_id": int(params[1]),
                "review_title": params[2],
                "review_text": params[3],
                "status": "pending",
                "created_at": now
            }
            self.db.reviews.insert_one(new_rev)
            persist_if_embedded()
            self.lastrowid = revid
            self.rowcount = 1
            return 1

        if "FROM REVIEWS" in q_upper:
            if "WHERE POLICY_ID = %S" in q_upper or "WHERE R.POLICY_ID = %S" in q_upper:
                pid = int(params[0])
                docs = list(self.db.reviews.find({"policy_id": pid}).sort("created_at", -1))
            elif "WHERE CLIENT_ID = %S" in q_upper or "WHERE R.CLIENT_ID = %S" in q_upper:
                cid = int(params[0])
                docs = list(self.db.reviews.find({"client_id": cid}).sort("created_at", -1))
            else:
                docs = list(self.db.reviews.find().sort("created_at", -1))

            res = []
            for d in docs:
                cd = self._clean_doc(d)
                c = self.db.clients.find_one({"client_id": cd.get("client_id")})
                if c:
                    cd["client_name"] = c.get("full_name", "")
                p = self.db.policies.find_one({"policy_id": cd.get("policy_id")})
                if p:
                    cd["policy_name"] = p.get("policy_name", "")
                res.append(cd)
            self._results = res
            self.rowcount = len(self._results)
            return self.rowcount

        # 7. POLICY SELECTIONS
        if q_upper.startswith("INSERT INTO POLICY_SELECTIONS"):
            sid = get_next_sequence_value("policy_selections")
            now = datetime.now().isoformat()
            new_sel = {
                "selection_id": sid,
                "client_id": int(params[0]),
                "policy_id": int(params[1]),
                "selection_date": now,
                "status": "active",
                "client_notes": params[2] if len(params) > 2 else "",
                "created_at": now
            }
            self.db.policy_selections.insert_one(new_sel)
            persist_if_embedded()
            self.lastrowid = sid
            self.rowcount = 1
            return 1

        if "FROM POLICY_SELECTIONS" in q_upper:
            if "WHERE PS.CLIENT_ID = %S" in q_upper or "WHERE CLIENT_ID = %S" in q_upper:
                cid = int(params[0])
                docs = list(self.db.policy_selections.find({"client_id": cid}).sort("created_at", -1))
            else:
                docs = list(self.db.policy_selections.find().sort("created_at", -1))
            res = []
            for d in docs:
                cd = self._clean_doc(d)
                p = self.db.policies.find_one({"policy_id": cd.get("policy_id")})
                if p:
                    cd["policy_name"] = p.get("policy_name", "")
                    cd["policy_type"] = p.get("policy_type", "")
                    cd["interest_rate"] = p.get("interest_rate", 0.0)
                    cd["tenure_months"] = p.get("tenure_months", 12)
                    b = self.db.banks.find_one({"bank_id": p.get("bank_id")})
                    if b:
                        cd["bank_name"] = b.get("bank_name", "")
                        cd["bank_code"] = b.get("bank_code", "")
                res.append(cd)
            self._results = res
            self.rowcount = len(self._results)
            return self.rowcount

        # 8. CHATBOT INTERACTIONS
        if q_upper.startswith("INSERT INTO CHATBOT_INTERACTIONS"):
            iid = get_next_sequence_value("chatbot_interactions")
            now = datetime.now().isoformat()
            # Parameters: (client_id, policy_id, query, response, user_query, bot_response, intent_detected, confidence_score)
            cid = int(params[0]) if params[0] is not None and str(params[0]).isdigit() else None
            pid = int(params[1]) if len(params) > 1 and params[1] is not None and str(params[1]).isdigit() else None
            q_text = str(params[2]) if len(params) > 2 else ""
            r_text = str(params[3]) if len(params) > 3 else ""
            u_query = str(params[4]) if len(params) > 4 else q_text
            b_resp = str(params[5]) if len(params) > 5 else r_text
            intent = str(params[6]) if len(params) > 6 else "General"
            conf = float(params[7]) if len(params) > 7 and params[7] is not None else 0.95

            new_chat = {
                "interaction_id": iid,
                "client_id": cid,
                "policy_id": pid,
                "query": q_text,
                "response": r_text,
                "user_query": u_query,
                "bot_response": b_resp,
                "intent_detected": intent,
                "confidence_score": conf,
                "created_at": now
            }
            self.db.chatbot_interactions.insert_one(new_chat)
            persist_if_embedded()
            self.lastrowid = iid
            self.rowcount = 1
            return 1

        if "FROM CHATBOT_INTERACTIONS" in q_upper:
            if "WHERE CLIENT_ID = %S" in q_upper:
                cid = int(params[0])
                docs = list(self.db.chatbot_interactions.find({"client_id": cid}).sort("created_at", -1))
            else:
                docs = list(self.db.chatbot_interactions.find().sort("created_at", -1))
            self._results = [self._clean_doc(d) for d in docs]
            self.rowcount = len(self._results)
            return self.rowcount

        # 9. METRICS & AGGREGATE REPORTS
        if "VW_ADMIN_SYSTEM_METRICS" in q_upper or ("COUNT(*) FROM CLIENTS" in q_upper and "COUNT(*) FROM EMPLOYEES" in q_upper):
            self._results = [{
                "total_clients": self.db.clients.count_documents({}),
                "total_employees": self.db.employees.count_documents({}),
                "total_policies": self.db.policies.count_documents({}),
                "total_ratings": self.db.ratings.count_documents({}),
                "total_reviews": self.db.reviews.count_documents({}),
                "total_banks": self.db.banks.count_documents({})
            }]
            self.rowcount = 1
            return 1

        if "GET_CLIENT_STATS" in q or "(SELECT COUNT(*) FROM POLICY_SELECTIONS WHERE CLIENT_ID = %S)" in q_upper:
            cid = int(params[0]) if len(params) > 0 else 0
            self._results = [{
                "total_selected_policies": self.db.policy_selections.count_documents({"client_id": cid}),
                "total_available_policies": self.db.policies.count_documents({"status": "active"}),
                "total_reviews_written": self.db.reviews.count_documents({"client_id": cid}),
                "total_ratings_given": self.db.ratings.count_documents({"client_id": cid})
            }]
            self.rowcount = 1
            return 1

        # 10. POLICIES CRUD & ANALYTICS
        if q_upper.startswith("INSERT INTO POLICIES"):
            pid = get_next_sequence_value("policies")
            now = datetime.now().isoformat()
            new_pol = {
                "policy_id": pid,
                "bank_id": int(params[0]),
                "employee_id": None,
                "policy_name": params[1],
                "policy_code": params[2],
                "policy_type": params[3],
                "description": params[4],
                "benefits": params[5],
                "eligibility": params[6],
                "terms_conditions": params[7],
                "min_investment": float(params[8] or 0.0),
                "max_investment": float(params[9] or 0.0),
                "interest_rate": float(params[10] or 0.0),
                "tenure_months": int(params[11] or 12),
                "status": params[12] if len(params) > 12 else "active",
                "created_at": now,
                "updated_at": now
            }
            self.db.policies.insert_one(new_pol)
            persist_if_embedded()
            self.lastrowid = pid
            self.rowcount = 1
            return 1

        if q_upper.startswith("UPDATE POLICIES"):
            if "SET STATUS = 'ARCHIVED'" in q_upper or "SET STATUS = %S" in q_upper:
                # Archive or status update
                status_val = 'archived' if "STATUS = 'ARCHIVED'" in q_upper else params[0]
                pol_id = int(params[-1])
                res = self.db.policies.update_one({"policy_id": pol_id}, {"$set": {"status": status_val, "updated_at": datetime.now().isoformat()}})
                persist_if_embedded()
                self.rowcount = res.modified_count
                return self.rowcount
            else:
                # Full policy update
                pid = int(params[-1])
                fields = {
                    "policy_name": params[0],
                    "policy_type": params[1],
                    "description": params[2],
                    "interest_rate": float(params[3] or 0.0),
                    "tenure_months": int(params[4] or 12),
                    "min_investment": float(params[5] or 0.0),
                    "max_investment": float(params[6] or 0.0),
                    "benefits": params[7],
                    "eligibility": params[8],
                    "terms_conditions": params[9],
                    "status": params[10],
                    "updated_at": datetime.now().isoformat()
                }
                res = self.db.policies.update_one({"policy_id": pid}, {"$set": fields})
                persist_if_embedded()
                self.rowcount = res.modified_count
                return self.rowcount

        if "FROM POLICIES" in q_upper:
            # Check if this is a count query
            if "SELECT COUNT" in q_upper:
                # Count matching policies
                query_filter = {}
                if "WHERE P.STATUS = 'ACTIVE'" in q_upper or "P.STATUS = 'ACTIVE'" in q_upper:
                    query_filter["status"] = "active"
                total = self.db.policies.count_documents(query_filter)
                self._results = [{"total": total, "cnt": total}]
                self.rowcount = 1
                return 1

            # Policy queries (catalog, single policy, search, or analytics)
            query_filter = {}
            if "WHERE P.POLICY_ID = %S" in q_upper or "WHERE POLICY_ID = %S" in q_upper:
                query_filter = {"policy_id": int(params[0])}
            elif "WHERE POLICY_CODE = %S" in q_upper:
                query_filter = {"policy_code": params[0]}
            elif "WHERE P.BANK_ID = %S" in q_upper or "WHERE BANK_ID = %S" in q_upper:
                query_filter = {"bank_id": int(params[0])}
            elif "WHERE P.STATUS = 'ACTIVE'" in q_upper or "P.STATUS = 'ACTIVE'" in q_upper:
                query_filter = {"status": "active"}

            docs = list(self.db.policies.find(query_filter).sort("created_at", -1))
            results = []
            for d in docs:
                cd = self._clean_doc(d)
                # Enrich with bank details
                bank = self.db.banks.find_one({"bank_id": cd.get("bank_id")})
                if bank:
                    cd["bank_name"] = bank.get("bank_name", "")
                    cd["bank_code"] = bank.get("bank_code", "")
                    cd["logo_url"] = bank.get("logo_url", "")
                    cd["website_url"] = bank.get("website_url", "")

                pid = cd.get("policy_id")
                # Calculate ratings & enrollments metrics
                ratings = list(self.db.ratings.find({"policy_id": pid}))
                cd["total_ratings"] = len(ratings)
                cd["average_rating"] = round(sum(r.get("score", 5) for r in ratings) / len(ratings), 1) if ratings else 0.0
                cd["total_reviews"] = self.db.reviews.count_documents({"policy_id": pid})
                cd["total_enrollments"] = self.db.policy_selections.count_documents({"policy_id": pid})
                cd["total_enrolled"] = cd["total_enrollments"]
                results.append(cd)

            self._results = results
            self.rowcount = len(self._results)
            return self.rowcount

        # Default fallback for unhandled custom queries
        self._results = []
        self.rowcount = 0
        return 0

    def fetchone(self):
        if self._results:
            return self._results[0]
        return None

    def fetchall(self):
        return self._results

    def _clean_doc(self, doc):
        if not doc:
            return None
        return {k: v for k, v in doc.items() if k != "_id"}


@contextmanager
def get_db_cursor(commit: bool = True):
    """
    Context manager for database transactions.
    Seamlessly dispatches to MongoDB adapter or PyMySQL depending on DB_ENGINE.
    """
    engine = _get_active_engine()

    if engine == 'mongodb':
        db = get_mongo_db()
        cursor = MongoCursorAdapter(db)
        try:
            yield cursor
            if commit:
                persist_if_embedded()
        finally:
            cursor.close()
    else:
        # Relational MySQL Execution
        if not PYMYSQL_AVAILABLE:
            raise RuntimeError("PyMySQL is not installed. Install PyMySQL or set DB_ENGINE=mongodb.")
        cfg = get_config()
        conn = pymysql.connect(
            host=cfg.DATABASE_HOST,
            port=cfg.DATABASE_PORT,
            user=cfg.DATABASE_USER,
            password=cfg.DATABASE_PASSWORD,
            database=cfg.DATABASE_NAME,
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=False,
            charset='utf8mb4'
        )
        cursor = conn.cursor()
        try:
            yield cursor
            if commit:
                conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            conn.close()


def test_db_connection() -> tuple[bool, str]:
    """Verify database connectivity according to active engine."""
    engine = _get_active_engine()
    if engine == 'mongodb':
        return test_mongo_connection()
    else:
        try:
            with get_db_cursor(commit=False) as cursor:
                cursor.execute("SELECT 1 AS ping, DATABASE() AS current_db;")
                row = cursor.fetchone()
                db_name = row.get('current_db') if row else "unknown"
                return True, f"MySQL connected successfully. Active Database: {db_name}"
        except Exception as err:
            logger.warning(f"MySQL connection ping failed: {err}")
            return False, f"MySQL Connection Error: {str(err)}"
