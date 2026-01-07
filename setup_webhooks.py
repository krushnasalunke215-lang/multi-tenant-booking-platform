import sqlite3
import requests

DB_PATH = "backend/gymbot.db"
NGROK_URL = "https://camille-interested-will.ngrok-free.dev"

def setup_webhooks():
    # 1. Fetch Tenants
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT name, slug, telegram_bot_token FROM tenants")
    tenants = cursor.fetchall()
    conn.close()

    print(f"Found {len(tenants)} tenants. Configuring webhooks...\n")

    for tenant in tenants:
        name = tenant["name"]
        slug = tenant["slug"]
        token = tenant["telegram_bot_token"]
        
        # Clean URL (handling potential trailing slashes)
        base_url = NGROK_URL.rstrip("/")
        webhook_url = f"{base_url}/telegram/webhook/{slug}"
        
        
        # 2. Call Telegram API
        api_url = f"https://api.telegram.org/bot{token}/setWebhook?url={webhook_url}"
        
        print(f"Configuring '{name}' ({slug})...")
        try:
            resp = requests.get(api_url, timeout=10)
            data = resp.json()
            
            if data.get("ok"):
                print(f"   SUCCESS! Webhook set to: {webhook_url}")
            else:
                print(f"   FAILED: {data.get('description')}")
                
        except Exception as e:
            print(f"   ERROR: Connection failed - {e}")

if __name__ == "__main__":
    setup_webhooks()
