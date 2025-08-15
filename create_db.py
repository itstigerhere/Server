import sqlite3, csv, os
from pathlib import Path

ROOT = Path(os.path.dirname(os.path.abspath(__file__)))
CSV_SRC = ROOT / "bank_branches.csv"
DB_PATH = ROOT / "banks.db"

def build_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.executescript("""
    DROP TABLE IF EXISTS branches;
    CREATE TABLE branches (
        ifsc TEXT PRIMARY KEY,
        bank_id INTEGER,
        branch TEXT,
        address TEXT,
        city TEXT,
        district TEXT,
        state TEXT,
        bank_name TEXT
    );
    """)
    with open(CSV_SRC, "r", encoding="utf-8", newline="") as f:
        sample = f.read(4096); f.seek(0)
        try:
            import csv
            dialect = csv.Sniffer().sniff(sample, delimiters=[',',';','\t','|'])
        except Exception:
            class _D: delimiter=','
            dialect = _D()
        reader = csv.DictReader(f, dialect=dialect)
        reader.fieldnames = [(h or '').strip().lower().replace('\ufeff','') for h in reader.fieldnames]
        batch = []
        for row in reader:
            row = { (k.strip().lower() if isinstance(k,str) else k): (v or '').strip() for k,v in row.items() if k is not None }
            rec = (
                row.get("ifsc",""),
                int(row.get("bank_id") or 0) if (row.get("bank_id") or "").isdigit() else None,
                row.get("branch",""),
                row.get("address",""),
                row.get("city",""),
                row.get("district",""),
                row.get("state",""),
                row.get("bank_name",""),
            )
            if not rec[0]: continue
            batch.append(rec)
            if len(batch) >= 5000:
                cur.executemany("INSERT OR REPLACE INTO branches VALUES (?,?,?,?,?,?,?,?)", batch); batch.clear()
        if batch:
            cur.executemany("INSERT OR REPLACE INTO branches VALUES (?,?,?,?,?,?,?,?)", batch)
    cur.executescript("""
    CREATE INDEX IF NOT EXISTS idx_branches_bank_name ON branches(bank_name);
    CREATE INDEX IF NOT EXISTS idx_branches_city ON branches(city);
    CREATE UNIQUE INDEX IF NOT EXISTS idx_branches_ifsc ON branches(ifsc);
    """)
    conn.commit(); conn.close()
    print("Built banks.db")

if __name__ == "__main__":
    build_db()
