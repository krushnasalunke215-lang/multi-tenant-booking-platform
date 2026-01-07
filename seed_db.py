
import sqlite3
import os
import json
import yaml
from dotenv import load_dotenv

load_dotenv("backend/.env")

DB_PATH = "backend/gymbot.db"
INTENTS_FILE = "backend/intents.yml"
RESPONSES_FILE = "backend/responses.yml"

def seed():
    if not os.path.exists(DB_PATH):
        print(f"Error: DB not found at {DB_PATH}")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Check if tenants exist
    cursor.execute("SELECT COUNT(*) FROM tenants")
    count = cursor.fetchone()[0]
    
    if count == 0:
        print("Seeding Default Tenant...")
        
        # Load Defaults
        with open(INTENTS_FILE, "r", encoding="utf-8") as f:
            intents = yaml.safe_load(f).get("intents", [])
        with open(RESPONSES_FILE, "r", encoding="utf-8") as f:
            responses = yaml.safe_load(f)
            
        tg_token = os.getenv("TELEGRAM_BOT_TOKEN")
        
        # Insert Tenant
        cursor.execute("""
            INSERT INTO tenants (name, slug, telegram_bot_token, owner_email)
            VALUES (?, ?, ?, ?)
        """, ("Gym A (Default)", "gym-a-default", tg_token, "admin@gyma.com"))
        
        tenant_id = cursor.lastrowid
        print(f"Created Tenant ID: {tenant_id}")
        
        # Insert Config
        config_data = {"intents": intents, "responses": responses}
        cursor.execute("INSERT INTO tenant_config (tenant_id, config_json) VALUES (?, ?)", 
                       (tenant_id, json.dumps(config_data)))
        
        conn.commit()
        print("Seeding Complete.")
    else:
        print("Tenants already exist. Skipping seed.")
        
    conn.close()

if __name__ == "__main__":
    seed()
