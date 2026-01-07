
import os
import requests
import time
from dotenv import load_dotenv

load_dotenv("backend/.env")
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
API_URL = f"http://localhost:8000/telegram/webhook/{TOKEN}"
CHAT_ID = 123456789

def send(text):
    print(f"User: {text}")
    resp = requests.post(API_URL, json={
        "update_id": int(time.time()),
        "message": {
            "chat": {"id": CHAT_ID},
            "text": text
        }
    })
    return resp

print("--- Starting Booking Flow ---")
send("cancel") # Reset
time.sleep(0.5)
send("book class")
time.sleep(0.5)
send("John Doe")
time.sleep(0.5)
send("downtown")
time.sleep(0.5)
send("male")
time.sleep(0.5)
send("6pm")
time.sleep(0.5)
print("Sending CONFIRMATION ('yes')... Watch server logs for LEAD MAGNET ALERT.")
send("yes")
print("--- Done ---")
