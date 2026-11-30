import sqlite3
import json
import os

DB_FILE = "nostalgia.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            brand TEXT NOT NULL,
            price REAL NOT NULL,
            era TEXT NOT NULL,
            taste TEXT NOT NULL,
            tags TEXT NOT NULL,
            story TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def seed_database():
    init_db()
    json_path = "products.json"
    if not os.path.exists(json_path):
        print(f"Error: {json_path} not found!")
        return

    with open(json_path, "r", encoding="utf-8") as f:
        products = json.load(f)

    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    for p in products:
        tags_str = json.dumps(p.get("tags", []))
        cursor.execute("""
            INSERT OR REPLACE INTO products (id, name, brand, price, era, taste, tags, story)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            p["id"], p["name"], p["brand"], p["price"],
            p["era"], p["taste"], tags_str, p["story"]
        ))
    
    conn.commit()
    conn.close()
    print("Database 'nostalgia.db' seeded successfully with products.json data!")

if __name__ == "__main__":
    seed_database()