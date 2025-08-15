import sqlite3
from api.index import app, DB_PATH

def test_banks_endpoint():
    client = app.test_client()
    resp = client.get("/banks?limit=5")
    assert resp.status_code == 200
    data = resp.get_json()
    assert "banks" in data and isinstance(data["banks"], list)
    assert data["limit"] == 5

def test_ifsc_lookup():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    row = cur.execute("SELECT ifsc FROM branches LIMIT 1").fetchone()
    conn.close()
    assert row is not None
    ifsc = row[0]
    client = app.test_client()
    resp = client.get(f"/branches/{ifsc}")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["ifsc"].upper() == ifsc.upper()

def test_search_empty_returns_array():
    client = app.test_client()
    resp = client.get("/branches?bank_name=__no_such_bank__")
    assert resp.status_code == 200
    data = resp.get_json()
    assert isinstance(data, list)
