
import requests
import json

BASE_URL = "http://localhost:8000"

def test_isolation():
    # 1. Register Gym B
    print("Registering Gym B...")
    reg_resp = requests.post(f"{BASE_URL}/agency/register", json={
        "name": "Gym B",
        "telegram_bot_token": "TOKEN_B",
        "whatsapp_phone_id": "PHONE_B",
        "owner_email": "owner@gymb.com"
    })
    if reg_resp.status_code != 200:
        print(f"Registration Failed: {reg_resp.text}")
        return
    
    gym_b_id = reg_resp.json()["tenant_id"]
    print(f"Gym B Registered (ID: {gym_b_id})")

    # 2. Check Gym B Bookings (Should be 0)
    print("Checking Gym B Bookings...")
    resp_b = requests.get(f"{BASE_URL}/bookings?tenant_id={gym_b_id}")
    bookings_b = resp_b.json()
    print(f"Gym B Bookings: {len(bookings_b)} (Expected: 0)")
    
    # 3. Check Gym A Bookings (Should be > 0)
    print("Checking Gym A Bookings...")
    resp_a = requests.get(f"{BASE_URL}/bookings?tenant_id=1")
    bookings_a = resp_a.json()
    print(f"Gym A Bookings: {len(bookings_a)} (Expected: >0)")

    if len(bookings_b) == 0 and len(bookings_a) > 0:
        print("✅ SUCCESS: Data Isolation Verified.")
    else:
        print("❌ FAILURE: Isolation Broken.")

if __name__ == "__main__":
    test_isolation()
