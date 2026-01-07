import sys
import os
import pytest
from fastapi.testclient import TestClient

# Add parent directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), "../backend"))

from app import app, init_db, DB_PATH

client = TestClient(app)

# Fixture to reset DB before tests
@pytest.fixture(autouse=True)
def setup_db():
    # Remove existing test DB if any
    if os.path.exists(DB_PATH):
        try:
            os.remove(DB_PATH)
        except PermissionError:
            pass # Use existing if locked (shouldn't happen in tests ideally)
    init_db()
    yield
    # Cleanup (optional)

def test_create_booking():
    response = client.post("/book", json={"user_name": "Test User", "class_time": "2024-01-01 10:00"})
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "booked"
    assert "booking_id" in data

def test_list_bookings():
    # Create a booking first
    client.post("/book", json={"user_name": "User 1", "class_time": "2024-01-01 10:00"})
    
    response = client.get("/bookings")
    assert response.status_code == 200
    bookings = response.json()
    assert len(bookings) == 1
    assert bookings[0]["user_name"] == "User 1"

def test_cancel_booking():
    # Create booking
    res = client.post("/book", json={"user_name": "User 2", "class_time": "2024-01-01 12:00"})
    booking_id = res.json()["booking_id"]
    
    # Cancel it
    res_cancel = client.post(f"/cancel/{booking_id}")
    assert res_cancel.status_code == 200
    assert res_cancel.json()["status"] == "cancelled"
    
    # Verify it doesn't show up in list
    res_list = client.get("/bookings")
    bookings = res_list.json()
    # Should be empty or at least not have this booking
    assert not any(b["id"] == booking_id for b in bookings)

def test_cancel_non_existent():
    res = client.post("/cancel/99999")
    assert res.status_code == 404
