import requests

BASE_URL = "http://127.0.0.1:8000"

def test_slug_routing():
    print("--- Verifying Slug Routing ---")

    # 1. Test Gym A (Slug: gym-a-default)
    slug_a = "gym-a-default"
    print(f"\n1. Testing Webhook for slug: {slug_a}")
    
    payload_a = {
        "update_id": 1001,
        "message": {
            "chat": {"id": 9991}, # Mock user
            "text": "Hi Gym A"
        }
    }
    
    try:
        url = f"{BASE_URL}/telegram/webhook/{slug_a}"
        resp = requests.post(url, json=payload_a)
        print(f"Status: {resp.status_code}")
        print(f"Response: {resp.json()}")
        if resp.status_code == 200:
            print("Gym A Routed Successfully")
        else:
            print(f"Gym A Failed: {resp.text}")
    except Exception as e:
         print(f"Connection Error: {e}")


    # 2. Test Gym B (Slug: gym-b)
    slug_b = "gym-b"
    print(f"\n2. Testing Webhook for slug: {slug_b}")
    
    payload_b = {
        "update_id": 1002,
        "message": {
            "chat": {"id": 9992}, 
            "text": "Hi Gym B"
        }
    }
    
    try:
        url = f"{BASE_URL}/telegram/webhook/{slug_b}"
        resp = requests.post(url, json=payload_b)
        print(f"Status: {resp.status_code}")
        if resp.status_code == 200:
            print("Gym B Routed Successfully")
        else:
            print(f"Gym B Failed (Status: {resp.status_code})")
            print(resp.text)
            
    except Exception as e:
         print(f"Connection Error: {e}")

    # 3. Test Invalid Slug
    slug_bad = "gym-does-not-exist"
    print(f"\n3. Testing Invalid Slug: {slug_bad}")
    try:
        url = f"{BASE_URL}/telegram/webhook/{slug_bad}"
        resp = requests.post(url, json=payload_a)
        print(f"Status: {resp.status_code}")
        if resp.status_code == 404:
            print("Invalid Slug Correctly Rejected (404)")
        else:
            print(f"Unexpected Status: {resp.status_code}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_slug_routing()
