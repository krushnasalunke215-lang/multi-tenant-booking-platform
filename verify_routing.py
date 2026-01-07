
import os
import requests
from dotenv import load_dotenv

# Load env from backend/.env relative to current dir
load_dotenv("backend/.env")
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

if not TOKEN:
    print("FATAL: No TELEGRAM_BOT_TOKEN in backend/.env")
    exit(1)

url = f"http://localhost:8000/telegram/webhook/{TOKEN}"
print(f"Testing URL: {url}")

try:
    resp = requests.post(url, json={
        "update_id": 1001,
        "message": {
            "chat": {"id": 99999},
            "text": "hi"
        }
    })
    print(f"Status: {resp.status_code}")
    print(f"Response: {resp.text}")
except Exception as e:
    print(f"Request failed: {e}")
