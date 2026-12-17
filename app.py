import os
import re
import hmac
import time
import json
import sqlite3
import datetime
from functools import wraps
from dotenv import load_dotenv
from flask import Flask, jsonify, request, render_template, session
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("CRITICAL: SECRET_KEY is missing from environment variables or .env file!")

from database import (
    get_db_connection,
    init_db,
    get_user_order_by_id,
    get_availability_by_pincode,
    apply_order_status_transition,
    decorate_product,
)

app = Flask(__name__, template_folder=".", static_folder="static")
app.secret_key = SECRET_KEY.strip()
INTERNAL_API_SECRET = os.getenv("INTERNAL_API_SECRET", "").strip()
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)

init_db()

TRACKING_STEPS = ["placed", "packed", "out_for_delivery", "delivered"]
PINCODE_REGEX = re.compile(r"^[0-9]{6}$")

MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_SECONDS = 300
FAILED_LOGINS = {}


def is_login_locked(username: str) -> bool:
    record = FAILED_LOGINS.get(username.lower())
    if not record:
        return False
    if record["locked_until"] > time.time():
        return True
    if record["locked_until"] != 0:
        FAILED_LOGINS.pop(username.lower(), None)
    return False


def record_failed_login(username: str):
    key = username.lower()
    record = FAILED_LOGINS.get(key, {"count": 0, "locked_until": 0.0})
    record["count"] += 1
    if record["count"] >= MAX_LOGIN_ATTEMPTS:
        record["locked_until"] = time.time() + LOCKOUT_SECONDS
    FAILED_LOGINS[key] = record


def clear_failed_logins(username: str):
    FAILED_LOGINS.pop(username.lower(), None)


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"error": "Authentication required"}), 401
        return f(*args, **kwargs)
    return decorated


def row_to_product(row):
    item = dict(row)
    try:
        item["tags"] = json.loads(item["tags"])
    except (TypeError, ValueError):
        item["tags"] = []
    return decorate_product(item)


def is_valid_pincode(pincode) -> bool:
    """N8: Must be a string of exactly 6 ASCII digits, no spaces or letters."""
    return isinstance(pincode, str) and bool(PINCODE_REGEX.fullmatch(pincode))


@app.route("/")
@app.route("/index.html")
def home():
    return render_template("index.html")


@app.route("/nostalgia.html")
def nostalgia_page():
    return render_template("nostalgia.html")


@app.route("/api/products", methods=["GET"])
def get_products():
    query = request.args.get("q", "").strip()
    era = request.args.get("era", "").strip()
    taste = request.args.get("taste", "").strip()

    if len(query) > 100 or len(era) > 50 or len(taste) > 50:
        return jsonify({"error": "Filter input exceeds maximum length"}), 400

    sql = "SELECT * FROM products WHERE 1=1"
    params = []

    if query:
        like_term = f"%{query}%"
        sql += " AND (name LIKE ? OR brand LIKE ? OR story LIKE ? OR tags LIKE ?)"
        params.extend([like_term, like_term, like_term, like_term])

    if era:
        sql += " AND era = ?"
        params.append(era)

    if taste:
        sql += " AND taste = ?"
        params.append(taste)

    conn = get_db_connection()
    rows = conn.execute(sql, params).fetchall()
    conn.close()

    return jsonify([row_to_product(r) for r in rows]), 200


@app.route("/api/products/<product_id>", methods=["GET"])
def get_single_product(product_id):
    if len(product_id) > 64:
        return jsonify({"error": "Invalid product ID"}), 400

    conn = get_db_connection()
    row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    conn.close()

    if row is None:
        return jsonify({"error": "Product not found"}), 404

    return jsonify(row_to_product(row)), 200


@app.route("/api/availability", methods=["GET"])
@app.route("/api/availability/<path:pincode>", methods=["GET"])
def check_pincode_availability(pincode=None):
    if pincode is None:
        pincode = request.args.get("pincode", "")

    if not is_valid_pincode(pincode):
        return jsonify({"error": "Pincode must be exactly 6 digits (numbers only)"}), 400

    result = get_availability_by_pincode(pincode)
    if result is None:
        return jsonify({
            "pincode": pincode,
            "deliverable": False,
            "message": "We don't deliver here yet",
            "products": [],
        }), 404

    return jsonify({
        "pincode": result["pincode"],
        "deliverable": True,
        "store": result["store"],
        "products": result["products"],
    }), 200


@app.route("/api/register", methods=["POST"])
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON payload"}), 400

    username = data.get("username", "")
    password = data.get("password", "")

    if not isinstance(username, str) or not isinstance(password, str):
        return jsonify({"error": "Username and password must be strings"}), 400

    username = username.strip()
    if not username or not password:
        return jsonify({"error": "Username and password are required"}), 400
    if len(username) < 3 or len(username) > 50:
        return jsonify({"error": "Username must be between 3 and 50 characters"}), 400
    if len(password) < 6 or len(password) > 128:
        return jsonify({"error": "Password must be between 6 and 128 characters"}), 400

    pw_hash = generate_password_hash(password)
    created_at = datetime.datetime.now(datetime.timezone.utc).isoformat()

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
            (username, pw_hash, created_at),
        )
        conn.commit()
        user_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"error": "Username already exists"}), 409
    conn.close()

    session["user_id"] = user_id
    session["username"] = username
    return jsonify({"message": "Registered successfully", "username": username}), 201


@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON payload"}), 400

    username = data.get("username", "")
    password = data.get("password", "")

    if not isinstance(username, str) or not isinstance(password, str):
        return jsonify({"error": "Username and password must be strings"}), 400

    username = username.strip()
    if not username or not password:
        return jsonify({"error": "Username and password are required"}), 400
    if len(username) > 50 or len(password) > 128:
        return jsonify({"error": "Input length exceeds maximum allowed"}), 400

    if is_login_locked(username):
        return jsonify({"error": "Too many failed login attempts. Try again later."}), 429

    conn = get_db_connection()
    user = conn.execute(
        "SELECT id, username, password_hash FROM users WHERE username = ?",
        (username,),
    ).fetchone()
    conn.close()

    if not user or not check_password_hash(user["password_hash"], password):
        record_failed_login(username)
        if is_login_locked(username):
            return jsonify({"error": "Too many failed login attempts. Try again later."}), 429
        return jsonify({"error": "Invalid username or password"}), 401

    clear_failed_logins(username)
    session["user_id"] = user["id"]
    session["username"] = user["username"]
    return jsonify({"message": "Logged in successfully", "username": user["username"]}), 200


@app.route("/api/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"message": "Logged out"}), 200


@app.route("/api/me", methods=["GET"])
def current_user():
    if "user_id" not in session:
        return jsonify({"authenticated": False}), 200
    return jsonify({
        "authenticated": True,
        "user_id": session["user_id"],
        "username": session["username"],
    }), 200


@app.route("/api/cart", methods=["GET"])
@login_required
def get_cart():
    user_id = session["user_id"]
    conn = get_db_connection()
    rows = conn.execute("""
        SELECT c.product_id, c.quantity, p.name, p.brand, p.price, p.era
        FROM cart_items c
        JOIN products p ON c.product_id = p.id
        WHERE c.user_id = ?
    """, (user_id,)).fetchall()
    conn.close()

    items = []
    total = 0.0
    for r in rows:
        item = dict(r)
        item["subtotal"] = round(item["price"] * item["quantity"], 2)
        total += item["subtotal"]
        items.append(item)

    return jsonify({"items": items, "total": round(total, 2)}), 200


@app.route("/api/cart", methods=["POST"])
@login_required
def add_to_cart():
    user_id = session["user_id"]
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON payload"}), 400

    product_id = data.get("product_id", "")
    quantity = data.get("quantity", 1)

    if not isinstance(product_id, str) or not product_id.strip() or len(product_id) > 64:
        return jsonify({"error": "Invalid product_id"}), 400
    product_id = product_id.strip()

    if type(quantity) is not int or quantity < 1 or quantity > 99:
        return jsonify({"error": "quantity must be an integer between 1 and 99"}), 400

    conn = get_db_connection()
    product = conn.execute("SELECT id FROM products WHERE id = ?", (product_id,)).fetchone()
    if not product:
        conn.close()
        return jsonify({"error": "Product not found"}), 404

    conn.execute("""
        INSERT INTO cart_items (user_id, product_id, quantity)
        VALUES (?, ?, ?)
        ON CONFLICT(user_id, product_id) DO UPDATE SET
        quantity = cart_items.quantity + excluded.quantity
    """, (user_id, product_id, quantity))
    conn.commit()
    conn.close()

    return jsonify({"message": "Added to cart", "product_id": product_id}), 200


@app.route("/api/cart/<product_id>", methods=["DELETE"])
@login_required
def remove_from_cart(product_id):
    if len(product_id) > 64:
        return jsonify({"error": "Invalid product_id"}), 400

    user_id = session["user_id"]
    conn = get_db_connection()
    conn.execute(
        "DELETE FROM cart_items WHERE user_id = ? AND product_id = ?",
        (user_id, product_id),
    )
    conn.commit()
    conn.close()
    return jsonify({"message": "Item removed"}), 200


@app.route("/api/orders", methods=["POST"])
@login_required
def place_order():
    user_id = session["user_id"]
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cart_rows = cursor.execute("""
            SELECT c.product_id, c.quantity, p.price
            FROM cart_items c
            JOIN products p ON c.product_id = p.id
            WHERE c.user_id = ?
        """, (user_id,)).fetchall()

        if not cart_rows:
            conn.close()
            return jsonify({"error": "Cart is empty"}), 400

        total_amount = round(sum(r["price"] * r["quantity"] for r in cart_rows), 2)
        created_at = datetime.datetime.now(datetime.timezone.utc).isoformat()

        cursor.execute(
            "INSERT INTO orders (user_id, total_amount, status, created_at) VALUES (?, ?, 'placed', ?)",
            (user_id, total_amount, created_at),
        )
        order_id = cursor.lastrowid

        for r in cart_rows:
            cursor.execute("""
                INSERT INTO order_items (order_id, product_id, quantity, price_at_purchase)
                VALUES (?, ?, ?, ?)
            """, (order_id, r["product_id"], r["quantity"], r["price"]))

        cursor.execute("DELETE FROM cart_items WHERE user_id = ?", (user_id,))
        conn.commit()
    except sqlite3.Error:
        conn.rollback()
        conn.close()
        return jsonify({"error": "Failed to place order"}), 500

    conn.close()
    return jsonify({
        "message": "Order placed successfully",
        "order_id": order_id,
        "status": "placed",
        "total_amount": total_amount,
    }), 201


@app.route("/api/orders", methods=["GET"])
@login_required
def get_order_history():
    user_id = session["user_id"]
    conn = get_db_connection()

    orders_rows = conn.execute(
        "SELECT id, total_amount, status, created_at FROM orders WHERE user_id = ? ORDER BY id DESC",
        (user_id,),
    ).fetchall()

    orders = []
    for o in orders_rows:
        order_dict = dict(o)
        items_rows = conn.execute("""
            SELECT oi.product_id, p.name, oi.quantity, oi.price_at_purchase
            FROM order_items oi
            JOIN products p ON oi.product_id = p.id
            WHERE oi.order_id = ?
        """, (o["id"],)).fetchall()
        order_dict["items"] = [dict(i) for i in items_rows]
        orders.append(order_dict)

    conn.close()
    return jsonify({"orders": orders}), 200


@app.route("/orders/<int:order_id>/track", methods=["GET"])
@login_required
def track_order_page(order_id):
    order = get_user_order_by_id(order_id, session["user_id"])
    if not order:
        return render_template("track.html", error="Order not found", order=None), 404
    return render_template("track.html", order=order, error=None), 200


@app.route("/api/orders/<int:order_id>", methods=["GET"])
@login_required
def get_single_order_status(order_id):
    order = get_user_order_by_id(order_id, session["user_id"])
    if not order:
        return jsonify({"error": "Order not found"}), 404

    normalized_status = order["status"].lower().replace(" ", "_")
    if normalized_status == "paid":
        step_index = 0
    elif normalized_status in TRACKING_STEPS:
        step_index = TRACKING_STEPS.index(normalized_status)
    else:
        step_index = 0

    return jsonify({
        "order": order,
        "steps": TRACKING_STEPS,
        "current_step_index": step_index,
    }), 200


@app.route("/internal/order-status", methods=["POST"])
def internal_order_status():
    """I3/I4: Authenticated internal webhook receiver enforcing order state machine."""
    if not INTERNAL_API_SECRET:
        return jsonify({"error": "Internal API secret not configured"}), 500

    provided_secret = request.headers.get("X-Internal-Secret", "")
    if not provided_secret or not hmac.compare_digest(
        INTERNAL_API_SECRET.encode("utf-8"),
        provided_secret.encode("utf-8"),
    ):
        return jsonify({"error": "Unauthorized internal request"}), 401

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON body"}), 400

    raw_order_id = str(data.get("order_id", "")).strip()
    target_status = str(data.get("status", "")).strip()

    if not raw_order_id or not target_status:
        return jsonify({"error": "order_id and target status are required"}), 400

    numeric_id = None
    if raw_order_id.isdigit():
        numeric_id = int(raw_order_id)
    elif raw_order_id.lower().startswith("ord_") and raw_order_id[4:].isdigit():
        numeric_id = int(raw_order_id[4:])

    if numeric_id is not None:
        result, detail = apply_order_status_transition(numeric_id, target_status)
        if result == "not_found" and raw_order_id.isdigit():
            return jsonify({"error": detail}), 404
        if result == "invalid_transition":
            return jsonify({"error": detail}), 409
        if result != "not_found":
            return jsonify({"status": result, "detail": detail}), 200

    return jsonify({"status": "accepted", "order_id": raw_order_id, "target_status": target_status}), 200


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5001))
    debug_enabled = os.getenv("FLASK_DEBUG", "").strip().lower() in ("1", "true", "yes")
    app.run(host="127.0.0.1", port=port, debug=debug_enabled)