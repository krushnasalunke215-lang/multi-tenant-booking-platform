import sqlite3

try:
    conn = sqlite3.connect('backend/gymbot.db')
    cursor = conn.cursor()
    cursor.execute('SELECT name, owner_email FROM tenants')
    rows = cursor.fetchall()
    print("--- Tenant Emails ---")
    for row in rows:
        print(f"Gym: {row[0]}, Email: {row[1]}")
    conn.close()
except Exception as e:
    print(e)
