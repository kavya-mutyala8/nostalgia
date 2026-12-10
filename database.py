import sqlite3
import json
import os

DB_FILE = "nostalgia.db"


def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db_connection()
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

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cart_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            UNIQUE(user_id, product_id),
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            total_amount REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'placed',
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            price_at_purchase REAL NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    """)

    conn.commit()
    conn.close()


def get_user_order_by_id(order_id, user_id):
    """N6: Fetch a single order and its items only if it belongs to user_id."""
    conn = get_db_connection()
    order = conn.execute(
        "SELECT id, user_id, total_amount, status, created_at FROM orders WHERE id = ? AND user_id = ?",
        (order_id, user_id),
    ).fetchone()

    if not order:
        conn.close()
        return None

    items = conn.execute("""
        SELECT oi.product_id, p.name, oi.quantity, oi.price_at_purchase
        FROM order_items oi
        JOIN products p ON oi.product_id = p.id
        WHERE oi.order_id = ?
    """, (order_id,)).fetchall()
    conn.close()

    order_dict = dict(order)
    order_dict["items"] = [dict(i) for i in items]
    return order_dict


def seed_database():
    init_db()
    json_path = "products.json"
    if not os.path.exists(json_path):
        print(f"Error: {json_path} not found!")
        return

    with open(json_path, "r", encoding="utf-8") as f:
        products = json.load(f)

    conn = get_db_connection()
    cursor = conn.cursor()

    for p in products:
        tags_val = p.get("tags", [])
        tags_str = json.dumps(tags_val) if isinstance(tags_val, list) else str(tags_val)

        cursor.execute("""
            INSERT OR REPLACE INTO products (id, name, brand, price, era, taste, tags, story)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            str(p["id"]),
            str(p["name"]),
            str(p["brand"]),
            float(p["price"]),
            str(p["era"]),
            str(p["taste"]),
            tags_str,
            str(p["story"]),
        ))

    conn.commit()
    conn.close()
    print("Database 'nostalgia.db' seeded successfully with products.json data!")


if __name__ == "__main__":
    seed_database()