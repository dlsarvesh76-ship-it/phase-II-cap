"""
MongoDB Connection and Persistence Manager.
Provides high-performance, fault-tolerant document access for the Banking Policy Portal.
Supports native MongoDB instances (Local / Atlas) with automatic fallback to persistent JSON storage.
"""
import os
import json
import threading
from pathlib import Path
from datetime import datetime, date
from decimal import Decimal
from config import get_config
from utils.logger import logger

try:
    import pymongo
    from pymongo import MongoClient
    PYMONGO_AVAILABLE = True
except ImportError:
    PYMONGO_AVAILABLE = False

try:
    import mongomock
    MONGOMOCK_AVAILABLE = True
except ImportError:
    MONGOMOCK_AVAILABLE = False


_client = None
_db = None
_is_mock = False
_lock = threading.Lock()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = BASE_DIR / "database" / "mongodb_store.json"
DUMP_FILE = BASE_DIR / "database" / "mysql_dump.json"


def _json_serializer(obj):
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    if isinstance(obj, Decimal):
        return float(obj)
    return str(obj)


def _load_persisted_store(target_db):
    """Load pre-seeded or previously stored documents into the mock/embedded MongoDB instance."""
    source_file = DATA_FILE if DATA_FILE.is_file() else (DUMP_FILE if DUMP_FILE.is_file() else None)
    if not source_file:
        return

    try:
        with open(source_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        for col_name, docs in data.items():
            if not docs or not isinstance(docs, list):
                continue
            collection = target_db[col_name]
            if collection.count_documents({}) == 0:
                collection.insert_many(docs)
        logger.info(f"MongoDB persistent store successfully initialized from {source_file.name}.")
    except Exception as e:
        logger.warning(f"Error loading initial MongoDB documents: {e}")


def _persist_store_snapshot():
    """Persist collections to mongodb_store.json so changes survive across restarts when using mock engine."""
    global _db, _is_mock
    if not _is_mock or _db is None:
        return

    try:
        DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        dump = {}
        for col_name in _db.list_collection_names():
            docs = []
            for doc in _db[col_name].find():
                cleaned = {k: v for k, v in doc.items() if k != "_id"}
                docs.append(cleaned)
            dump[col_name] = docs

        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(dump, f, default=_json_serializer, indent=2)
    except Exception as e:
        logger.warning(f"Failed to auto-persist mock MongoDB snapshot: {e}")


def get_mongo_db():
    """
    Return the active MongoDB database object.
    Automatically connects to live MongoDB (localhost / Atlas).
    If live MongoDB is unavailable, transparently activates the embedded persistent engine.
    """
    global _client, _db, _is_mock
    if _db is not None:
        return _db

    with _lock:
        if _db is not None:
            return _db

        cfg = get_config()
        uri = getattr(cfg, "MONGO_URI", "mongodb://localhost:27017")
        db_name = getattr(cfg, "MONGO_DB", "banking_policy_db")

        # 1. Attempt connection to live MongoDB instance
        if PYMONGO_AVAILABLE:
            try:
                client = MongoClient(uri, serverSelectionTimeoutMS=1500)
                client.admin.command("ping")
                _client = client
                _db = _client[db_name]
                _is_mock = False
                logger.info(f"Connected to Live MongoDB at {uri} (Database: {db_name}).")
                # Ensure seed data exists
                _load_persisted_store(_db)
                return _db
            except Exception as e:
                logger.warning(f"Live MongoDB connection at {uri} not reachable: {e}. Falling back to embedded MongoDB engine.")

        # 2. Activate Embedded MongoDB Engine
        if MONGOMOCK_AVAILABLE:
            _client = mongomock.MongoClient()
            _db = _client[db_name]
            _is_mock = True
            _load_persisted_store(_db)
            logger.info("Embedded MongoDB engine initialized with persistent JSON state.")
            return _db

        raise RuntimeError("Neither live MongoDB nor mongomock is available.")


def persist_if_embedded():
    """Trigger snapshot persistence if operating on embedded/mock MongoDB."""
    _persist_store_snapshot()


def get_next_sequence_value(sequence_name: str) -> int:
    """Generate autoincrement integer IDs matching relational table behaviour."""
    db = get_mongo_db()
    counters = db["counters"]
    doc = counters.find_one_and_update(
        {"_id": sequence_name},
        {"$inc": {"sequence_value": 1}},
        upsert=True,
        return_document=pymongo.ReturnDocument.AFTER if PYMONGO_AVAILABLE else True
    )
    if isinstance(doc, dict):
        val = doc.get("sequence_value", 1)
    else:
        # Fallback query if ReturnDocument not supported
        item = counters.find_one({"_id": sequence_name})
        val = item["sequence_value"] if item else 1
    persist_if_embedded()
    return val


def init_counters_from_data():
    """Initialize autoincrement sequence counters based on existing record IDs."""
    db = get_mongo_db()
    counters = db["counters"]
    id_mappings = {
        "clients": "client_id",
        "employees": "employee_id",
        "admins": "admin_id",
        "banks": "bank_id",
        "policies": "policy_id",
        "policy_selections": "selection_id",
        "ratings": "rating_id",
        "reviews": "review_id",
        "user_activities": "activity_id",
        "chatbot_interactions": "interaction_id"
    }

    for col_name, id_field in id_mappings.items():
        col = db[col_name]
        max_id = 0
        for doc in col.find():
            val = doc.get(id_field)
            if isinstance(val, int) and val > max_id:
                max_id = val
        counters.update_one(
            {"_id": col_name},
            {"$set": {"sequence_value": max_id}},
            upsert=True
        )
    persist_if_embedded()


def test_mongo_connection() -> tuple[bool, str]:
    """Test and return MongoDB status."""
    try:
        db = get_mongo_db()
        mode = "Mock/Embedded" if _is_mock else "Live Server"
        collections = db.list_collection_names()
        return True, f"MongoDB connected successfully ({mode}). Collections: {len(collections)}"
    except Exception as e:
        return False, f"MongoDB connection failed: {e}"
