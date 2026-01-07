import httpx
import time


BASE_URL = "http://localhost:8000"
USER_ID = f"test_user_{int(time.time())}"

def send_message(text):
    print(f"\nUser: {text}")
    try:
        response = httpx.post(f"{BASE_URL}/message", json={"message": text, "user_id": USER_ID}, timeout=10.0)
        if response.status_code == 200:
            data = response.json()
            print(f"Bot: {data.get('reply')}")
            return data.get('reply')
        else:
            print(f"Error: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"Exception: {e}")

def verify_flow():
    print("--- Starting Booking Flow Verification ---")
    
    # 1. Init Booking
    send_message("book class")
    
    # 2. Name
    send_message("John Doe")
    
    # 3. Branch
    send_message("Downtown Gym")
    
    # 4. Trainer
    send_message("No Preference")
    
    # 5. Time
    send_message("Friday 9am")
    
    # 6. Confirm
    send_message("Yes")

if __name__ == "__main__":
    verify_flow()
