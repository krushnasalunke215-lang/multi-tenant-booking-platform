import sqlite3
import os

DB_PATH = "backend/gymbot.db"

def check_db():
    if not os.path.exists(DB_PATH):
        print(f"ERROR: DB not found at {DB_PATH}")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Check Tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [row[0] for row in cursor.fetchall()]
    print("Tables found:", tables)
    
    required = ["bookings", "tenants", "tenant_config"]
    missing = [t for t in required if t not in tables]
    
    if missing:
        print(f"FAIL: Missing tables: {missing}")
    else:
        print("SUCCESS: All tables present.")
        
    # Check Columns in bookings
    cursor.execute("PRAGMA table_info(bookings)")
    columns = [row[1] for row in cursor.fetchall()]
    print("Bookings Columns:", columns)
    if "tenant_id" in columns:
        print("SUCCESS: tenant_id column exists in bookings.")
    else:
        print("FAIL: tenant_id column MISSING in bookings.")

    # Check Seed Data
    if "tenants" in tables:
        cursor.execute("SELECT * FROM tenants")
        rows = cursor.fetchall()
        print(f"Tenants Count: {len(rows)}")
        for row in rows:
            print("Tenant:", row)
            
    if "tenant_config" in tables:
        cursor.execute("SELECT * FROM tenant_config")
        rows = cursor.fetchall()
        print(f"Config Count: {len(rows)}")

    conn.close()

if __name__ == "__main__":
    check_db()
