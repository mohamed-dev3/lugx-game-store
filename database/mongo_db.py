"""MongoDB connection and logging helpers for chat and contact messages."""

from datetime import datetime, timezone
import os
from pymongo import MongoClient

# Default to local MongoDB (or Docker container URI from .env)
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
DB_NAME = "lugx_store"


def get_mongo_db():
    """Return the MongoDB database instance with a short timeout."""
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=2000)
    return client[DB_NAME]


def save_chat_log(user_message, bot_reply):
    """Save a chatbot conversation turn into the 'chat_logs' collection."""
    try:
        db = get_mongo_db()
        db["chat_logs"].insert_one({
            "user_message": user_message,
            "bot_reply": bot_reply,
            "created_at": datetime.now(timezone.utc),
        })
    except Exception as e:
        # Keep the app running even if MongoDB service is temporarily offline
        print("MongoDB chat log skipped:", e)


def save_contact_message(name, email, subject, message):
    """Save a contact form submission into the 'contact_messages' collection."""
    try:
        db = get_mongo_db()
        db["contact_messages"].insert_one({
            "name": name,
            "email": email,
            "subject": subject,
            "message": message,
            "created_at": datetime.now(timezone.utc),
        })
    except Exception as e:
        print("MongoDB contact log skipped:", e)
