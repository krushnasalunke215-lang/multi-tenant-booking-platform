import sys
import os
from fastapi.testclient import TestClient

# Add parent directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), "../backend"))

from app import app

client = TestClient(app)

def test_telegram_webhook_fees():
    # Simulate a Telegram Update object
    payload = {
        "update_id": 123456,
        "message": {
            "chat": {
                "id": 999999
            },
            "text": "What are the fees?"
        }
    }
    
    response = client.post("/telegram/webhook", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["chat_id"] == 999999
    # The reply text should match the 'show_fees' intent reply
    assert "Drop-in: $20" in data["text"]

def test_telegram_webhook_unknown():
    payload = {
        "update_id": 123457,
        "message": {
            "chat": {
                "id": 888888
            },
            "text": "Supercalifragilisticexpialidocious"
        }
    }
    
    response = client.post("/telegram/webhook", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["chat_id"] == 888888
    # Should get the fallback reply
    assert "not understand that request" in data["text"]

def test_telegram_webhook_no_text():
    # Example: A sticker or photo update without text
    payload = {
        "update_id": 123458,
        "message": {
            "chat": {
                "id": 777777
            }
            # Missing text
        }
    }
    
    response = client.post("/telegram/webhook", json=payload)
    assert response.status_code == 200
    assert response.json() == {"status": "ignored"}
