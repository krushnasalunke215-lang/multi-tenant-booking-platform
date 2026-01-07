import sys
import os

# Ensure we can import app
sys.path.append(os.getcwd())

from app import init_db

if __name__ == "__main__":
    print("Running manual migration...")
    init_db()
    print("Migration complete.")
