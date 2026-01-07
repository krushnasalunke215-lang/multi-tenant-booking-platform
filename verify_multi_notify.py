
import requests
import time

BASE_URL = "http://localhost:8000"

def book_class(tenant_id, gym_name, user, branch, trainer, time_slot):
    print(f"\n--- Booking for {gym_name} (Tenant {tenant_id}) ---")
    session_user = f"test_user_{tenant_id}_{int(time.time())}"
    
    msgs = [
        "book session",
        user,
        branch,
        trainer,
        time_slot,
        "yes"
    ]
    
    for msg in msgs:
        resp = requests.post(f"{BASE_URL}/message", json={
            "message": msg,
            "tenant_id": tenant_id,
            "user_id": session_user
        })
        print(f"User: {msg} -> Bot: {resp.json().get('reply', '')[:50]}...")
        time.sleep(0.1)

if __name__ == "__main__":
    # Gym A
    book_class(1, "Gym A", "Alice", "Downtown", "Male", "1pm")
    # Gym B
    book_class(2, "Gym B", "Ben", "Uptown", "Female", "2pm")
