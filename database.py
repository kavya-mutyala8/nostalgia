import sqlite3
import json
import os

DB_FILE = "nostalgia.db"

ALLOWED_TRANSITIONS = {
    "placed": {"paid", "cancelled"},
    "paid": {"packed", "cancelled"},
    "packed": {"out_for_delivery", "cancelled"},
    "out_for_delivery": {"delivered", "cancelled"},
    "delivered": set(),
    "cancelled": set(),
}


def parse_era(raw):
    """Parse list, JSON list, Python-list string, or comma-separated string into a clean list."""
    if isinstance(raw, list):
        return [str(x).strip() for x in raw if str(x).strip()]
    if not isinstance(raw, str):
        return []
    text = raw.strip()
    if not text:
        return []
    if text.startswith("["):
        try:
            parsed = json.loads(text.replace("'", '"'))
            if isinstance(parsed, list):
                return [str(x).strip() for x in parsed if str(x).strip()]
        except (ValueError, TypeError):
            pass
        text = text.strip("[]").replace("'", "").replace('"', "")
    return [p.strip() for p in text.split(",") if p.strip()]


def era_label(eras):
    if not eras:
        return ""
    if len(eras) == 1:
        return eras[0]
    return f"{eras[0]} \u2013 {eras[-1]}"


def decorate_product(item):
    eras = parse_era(item.get("era"))
    item["eras"] = eras
    item["era_label"] = era_label(eras)
    return item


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

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS store_pincodes (
            pincode TEXT PRIMARY KEY,
            store_id INTEGER NOT NULL,
            FOREIGN KEY (store_id) REFERENCES stores(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS inventory (
            store_id INTEGER NOT NULL,
            product_id TEXT NOT NULL,
            in_stock INTEGER NOT NULL DEFAULT 1,
            PRIMARY KEY (store_id, product_id),
            FOREIGN KEY (store_id) REFERENCES stores(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    """)

    conn.commit()
    conn.close()


def get_user_order_by_id(order_id, user_id):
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


def apply_order_status_transition(order_id, target_status):
    """I4: Enforce valid order status transitions."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        row = cursor.execute("SELECT status FROM orders WHERE id = ?", (order_id,)).fetchone()
        if not row:
            return "not_found", f"Order {order_id} not found"

        current_status = row["status"]
        if current_status == target_status:
            return "noop", f"Order {order_id} is already '{current_status}'"

        if target_status not in ALLOWED_TRANSITIONS.get(current_status, set()):
            return (
                "invalid_transition",
                f"Cannot move order {order_id} from '{current_status}' to '{target_status}'",
            )

        cursor.execute(
            "UPDATE orders SET status = ? WHERE id = ?",
            (target_status, order_id),
        )
        conn.commit()
        return "updated", f"Order {order_id} moved from '{current_status}' to '{target_status}'"
    finally:
        conn.close()


def get_availability_by_pincode(pincode):
    conn = get_db_connection()
    store_row = conn.execute("""
        SELECT s.id, s.name
        FROM store_pincodes sp
        JOIN stores s ON sp.store_id = s.id
        WHERE sp.pincode = ?
    """, (pincode,)).fetchone()

    if not store_row:
        conn.close()
        return None

    product_rows = conn.execute("""
        SELECT p.id, p.name, p.brand, p.price, p.era, p.taste, p.tags, p.story, i.in_stock
        FROM inventory i
        JOIN products p ON i.product_id = p.id
        WHERE i.store_id = ? AND i.in_stock = 1
    """, (store_row["id"],)).fetchall()
    conn.close()

    products = []
    for r in product_rows:
        item = dict(r)
        try:
            item["tags"] = json.loads(item["tags"])
        except (TypeError, ValueError):
            item["tags"] = []
        products.append(decorate_product(item))

    return {
        "pincode": pincode,
        "store": {"id": store_row["id"], "name": store_row["name"]},
        "products": products,
    }


def seed_dark_stores(conn, product_ids):
    """N8: Seed simulated dark stores for Mumbai, Delhi, and Vijayawada."""
    cursor = conn.cursor()
    include_test_fixtures = os.getenv("SEED_TEST_FIXTURES", "").strip().lower() in (
        "1",
        "true",
        "yes",
    )

    stores_config = [
        ("Mumbai Dark Store - Bandra", ["400001", "400050"]),
        ("Delhi Dark Store - Connaught Place", ["110001", "110016"]),
        ("Vijayawada Dark Store - Benz Circle", ["520001", "520010"]),
    ]
    if include_test_fixtures:
        stores_config.append(("Empty Test Dark Store", ["999999"]))

    store_ids = {}
    for store_name, pincodes in stores_config:
        cursor.execute("INSERT OR IGNORE INTO stores (name) VALUES (?)", (store_name,))
        row = cursor.execute("SELECT id FROM stores WHERE name = ?", (store_name,)).fetchone()
        sid = row["id"]
        store_ids[store_name] = sid

        for pc in pincodes:
            cursor.execute(
                "INSERT OR REPLACE INTO store_pincodes (pincode, store_id) VALUES (?, ?)",
                (pc, sid),
            )

    for idx, pid in enumerate(product_ids):
        cursor.execute(
            "INSERT OR REPLACE INTO inventory (store_id, product_id, in_stock) VALUES (?, ?, ?)",
            (store_ids["Mumbai Dark Store - Bandra"], pid, 1),
        )
        delhi_stock = 0 if idx % 5 == 4 else 1
        cursor.execute(
            "INSERT OR REPLACE INTO inventory (store_id, product_id, in_stock) VALUES (?, ?, ?)",
            (store_ids["Delhi Dark Store - Connaught Place"], pid, delhi_stock),
        )
        vja_stock = 1 if idx % 2 == 0 else 0
        cursor.execute(
            "INSERT OR REPLACE INTO inventory (store_id, product_id, in_stock) VALUES (?, ?, ?)",
            (store_ids["Vijayawada Dark Store - Benz Circle"], pid, vja_stock),
        )
        if include_test_fixtures and "Empty Test Dark Store" in store_ids:
            cursor.execute(
                "INSERT OR REPLACE INTO inventory (store_id, product_id, in_stock) VALUES (?, ?, ?)",
                (store_ids["Empty Test Dark Store"], pid, 0),
            )


def seed_database():
    init_db()
    json_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "products.json")
    if not os.path.exists(json_path):
        print(f"Error: {json_path} not found!")
        return

    with open(json_path, "r", encoding="utf-8") as f:
        products = json.load(f)

    conn = get_db_connection()
    cursor = conn.cursor()

    product_ids = []
    for p in products:
        pid = str(p["id"])
        product_ids.append(pid)
        tags_val = p.get("tags", [])
        tags_str = json.dumps(tags_val) if isinstance(tags_val, list) else str(tags_val)

        cursor.execute("""
            INSERT OR REPLACE INTO products (id, name, brand, price, era, taste, tags, story)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            pid,
            str(p["name"]),
            str(p["brand"]),
            float(p["price"]),
            str(p["era"]),
            str(p["taste"]),
            tags_str,
            str(p["story"]),
        ))

    seed_dark_stores(conn, product_ids)
    conn.commit()
    conn.close()
    print("Database 'nostalgia.db' seeded successfully with products and simulated dark stores!")


if __name__ == "__main__":
    seed_database()