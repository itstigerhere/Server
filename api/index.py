from flask import Flask, jsonify, request
from flask_cors import CORS
import sqlite3, os

app = Flask(__name__)
CORS(app)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.normpath(os.path.join(BASE_DIR, "..", "banks.db"))

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@app.get("/")
def root():
    return jsonify({"message":"Bank API OK","endpoints":["/banks","/branches/<ifsc>","/branches?bank_name=...&city=..."]})

@app.get("/banks")
def list_banks():
    page = int(request.args.get("page", 1))
    limit = int(request.args.get("limit", 10))
    if page < 1: page = 1
    if limit < 1 or limit > 200: limit = 10
    offset = (page - 1) * limit
    conn = get_db()
    cur = conn.cursor()
    total = cur.execute("SELECT COUNT(*) FROM (SELECT bank_id, bank_name FROM branches GROUP BY bank_id, bank_name)").fetchone()[0]
    rows = cur.execute(
        "SELECT bank_id, bank_name FROM branches GROUP BY bank_id, bank_name ORDER BY bank_name LIMIT ? OFFSET ?",
        (limit, offset),
    ).fetchall()
    conn.close()
    return jsonify({
        "page": page,
        "limit": limit,
        "total": total,
        "banks": [dict(r) for r in rows],
    })

@app.get("/branches/<ifsc>")
def get_branch(ifsc):
    conn = get_db()
    row = conn.execute("SELECT * FROM branches WHERE UPPER(ifsc)=UPPER(?)", (ifsc,)).fetchone()
    conn.close()
    if not row:
        return jsonify({"error":"Branch not found","ifsc":ifsc}), 404
    return jsonify(dict(row))

@app.get("/branches")
def search_branches():
    bank = request.args.get("bank_name")
    city = request.args.get("city")
    conditions = []
    params = []
    if bank:
        conditions.append("bank_name LIKE ?")
        params.append(f"%{bank}%")
    if city:
        conditions.append("city LIKE ?")
        params.append(f"%{city}%")
    where = "WHERE " + " AND ".join(conditions) if conditions else ""
    sql = f"SELECT * FROM branches {{where}} ORDER BY bank_name, city, branch LIMIT 500"
    sql = sql.replace("{where}", where)
    conn = get_db()
    conn.execute("PRAGMA case_sensitive_like=OFF")
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
