import sys
import os
import pytest
from fastapi.testclient import TestClient

# Add parent directory to path so we can import app
sys.path.append(os.path.join(os.path.dirname(__file__), "../backend"))

from app import app, SESSIONS, init_db, DB_PATH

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

def test_interrupt_flow():
    user_id = "interrupt_user"
    
    # 1. Start Booking
    client.post("/message", json={"message": "I want to book", "user_id": user_id})
    assert user_id in SESSIONS
    # The bot immediately asks for details, so step might be START or NAME depending on logic
    # In app.py: SESSIONS[...] = "START" -> handle_booking_flow -> "START" -> Name check -> return "booking_start"
    # Actually, handle_booking_flow: if step=="START" -> SESSIONS[...] = "NAME" -> return response
    assert SESSIONS[user_id]["step"] == "NAME"
    
    # 2. Provide Name -> Moves to BRANCH
    client.post("/message", json={"message": "John Doe", "user_id": user_id})
    assert SESSIONS[user_id]["step"] == "BRANCH"
    
    # 3. Interrupt with "What are the fees?"
    res = client.post("/message", json={"message": "What are the fees?", "user_id": user_id})
    data = res.json()
    
    # CURRENT BEHAVIOR (Expected Fail until fix): 
    # It should say "Please select Downtown/Uptown"
    # DESIRED BEHAVIOR: It should show fees and clear session
    
    if "Please select" in data["reply"]:
        print("Confirmed: Bot is stuck in validation loop.")
    else:
        print("Bot successfully interrupted.")
        
    assert "Membership: $100" in data["reply"]
    assert user_id not in SESSIONS
