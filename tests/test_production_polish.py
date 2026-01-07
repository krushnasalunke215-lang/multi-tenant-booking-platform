import sys
import os
import pytest
from datetime import datetime, timedelta
from fastapi.testclient import TestClient

# Add parent directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), "../backend"))

from app import app, init_db, DB_PATH, SESSIONS, match_intent

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_db():
    if os.path.exists(DB_PATH):
        try:
            os.remove(DB_PATH)
        except PermissionError:
            pass
    init_db()
    SESSIONS.clear()
    yield

def test_match_help_direct():
    intent = match_intent("Can you help me?")
    assert intent == "help"

def test_help_intent():
    response = client.post("/message", json={"message": "Can you help me?"})
    assert response.status_code == 200
    data = response.json()
    assert data["intent"] == "help"
    assert "Here is what I can do" in data["reply"]

def test_duplicate_prevention():
    # 1. Create a booking
    client.post("/book", json={"user_name": "Test User", "class_time": "Friday 5pm"})
    
    # 2. Try to book via conversation flow
    # Start
    client.post("/message", json={"message": "book class", "user_id": "user1"})
    # Name
    client.post("/message", json={"message": "Test User", "user_id": "user1"})
    # Branch
    client.post("/message", json={"message": "Downtown Gym", "user_id": "user1"})
    # Trainer
    client.post("/message", json={"message": "No Preference", "user_id": "user1"})
    # Time (Same as existing)
    res = client.post("/message", json={"message": "Friday 5pm", "user_id": "user1"})
    
    assert "already have a booking" in res.json()["reply"]

def test_session_timeout():
    user_id = "user_timeout"
    # Start session
    client.post("/message", json={"message": "book class", "user_id": user_id})
    assert user_id in SESSIONS
    
    # Manually age the session
    SESSIONS[user_id]["last_active"] = datetime.now() - timedelta(minutes=11)
    
    # Next message should trigger timeout
    res = client.post("/message", json={"message": "Test Name", "user_id": user_id})
    assert res.json()["intent"] == "timeout"
    assert "timed out" in res.json()["reply"]
    assert user_id not in SESSIONS

def test_admin_summary():
    # create some data
    client.post("/book", json={"user_name": "User 1", "class_time": "9am"})
    client.post("/book", json={"user_name": "User 2", "class_time": "9am"})
    client.post("/book", json={"user_name": "User 3", "class_time": "5pm"})
    
    # cancel one
    res = client.post("/book", json={"user_name": "User 4", "class_time": "7pm"})
    bid = res.json()["booking_id"]
    client.post(f"/cancel/{bid}")
    
    # Get summary
    res = client.get("/admin/bookings/summary")
    assert res.status_code == 200
    data = res.json()
    assert data["total_bookings"] == 3 # 3 active
    assert data["cancellations"] == 1
    assert data["popular_time"] == "9am"
