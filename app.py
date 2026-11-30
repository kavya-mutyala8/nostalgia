from flask import Flask, jsonify, request, render_template, abort
import sqlite3
import json
import os

app = Flask(__name__)
DB_FILE = "nostalgia.db"

def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/nostalgia")
def nostalgia():
    return render_template("nostalgia.html")

@app.route("/api/products", methods=["GET"])
def get_products():
    search = request.args.get("search", "").strip()
    era = request.args.get("era", "").strip()
    taste = request.args.get("taste", "").strip()
    tag = request.args.get("tag", "").strip()

    conn = get_db_connection()
    query = "SELECT * FROM products WHERE 1=1"
    params = []

    if search:
        query += " AND (name LIKE ? OR tags LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])
    if era:
        query += " AND era = ?"
        params.append(era)
    if taste:
        query += " AND taste = ?"
        params.append(taste)
    if tag:
        query += " AND tags LIKE ?"
        params.append(f"%{tag}%")

    cursor = conn.cursor()
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()

    products = []
    for row in rows:
        p = dict(row)
        try:
            p["tags"] = json.loads(p["tags"])
        except Exception:
            p["tags"] = []
        products.append(p)

    return jsonify(products)

@app.route("/api/products/<product_id>", methods=["GET"])
def get_product(product_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    row = cursor.fetchone()
    conn.close()

    if not row:
        return jsonify({"error": "Product not found"}), 404

    p = dict(row)
    try:
        p["tags"] = json.loads(p["tags"])
    except Exception:
        p["tags"] = []
    return jsonify(p)

if __name__ == "__main__":
    app.run(debug=True)