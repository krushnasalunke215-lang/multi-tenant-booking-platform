import sqlite3
import re

DB_PATH = "backend/gymbot.db"

def slugify(text):
    text = text.lower()
    return re.sub(r'[^a-z0-9]+', '-', text).strip('-')

def migrate():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 1. Add Column
    try:
        cursor.execute("ALTER TABLE tenants ADD COLUMN slug TEXT")
        print("Added 'slug' column.")
    except sqlite3.OperationalError as e:
        print(f"Column might already exist: {e}")

    # 2. Backfill
    cursor.execute("SELECT id, name FROM tenants")
    tenants = cursor.fetchall()
    
    for t_id, name in tenants:
        slug = slugify(name)
        print(f"Migrating Tenant {t_id}: {name} -> {slug}")
        cursor.execute("UPDATE tenants SET slug = ? WHERE id = ?", (slug, t_id))
    
    # 3. Add Unique Index (Optional but good practice, though SQLite alter table generic constraint limited)
    try:
        cursor.execute("CREATE UNIQUE INDEX idx_tenants_slug ON tenants(slug)")
        print("Created unique index on slug.")
    except sqlite3.OperationalError:
        print("Index might already exist.")

    conn.commit()
    conn.close()
    print("Migration Complete.")

if __name__ == "__main__":
    migrate()
