# Bank REST API (Flask, SQLite) — Vercel Ready

Offline, ready-to-deploy API serving Indian bank and branch data.

## Features
- **Offline**: Preloaded `banks.db` (full dataset)
- **Fast**: SQLite indexes on `ifsc`, `bank_name`, `city`
- **Endpoints**:
  - `GET /banks?page=1&limit=10` — paginated bank list
  - `GET /branches/<ifsc>` — branch details by IFSC (404 if not found)
  - `GET /branches?bank_name=XYZ&city=ABC` — case-insensitive search, returns [] if no results
- **CORS enabled**
- **Vercel-compatible** (`vercel.json`)

## Run locally
```bash
pip install -r requirements.txt
python api/index.py
# -> http://localhost:5000
```

## Deploy to Vercel
1. Push this folder to a GitHub repo.
2. In Vercel, click **New Project** → Import your repo.
3. Deploy (Vercel detects **@vercel/python** via `vercel.json`).

Your endpoints will be available at:
```
https://<your-app>.vercel.app/banks
https://<your-app>.vercel.app/branches/<ifsc>
https://<your-app>.vercel.app/branches?bank_name=HDFC&city=MUMBAI
```

## Rebuilding `banks.db` (optional)
If you ever want to recreate the DB from `bank_branches.csv`:
```bash
python create_db.py
```

## Tests
```bash
pytest -q
```

## Notes
- DB path is hardcoded and works both locally and on Vercel.
- Searches are case-insensitive; empty results return `[]`.
1) Data ingestion

Source provided: bank_branches.csv (contains rows for branches and includes bank_name).

Loader: create_db.py streams the CSV and builds banks.db (SQLite) offline, with no network calls.

Schema (denormalized for speed on Vercel):

CREATE TABLE branches (
  ifsc      TEXT PRIMARY KEY,
  bank_id   INTEGER,
  branch    TEXT,
  address   TEXT,
  city      TEXT,
  district  TEXT,
  state     TEXT,
  bank_name TEXT
);


Reason: serverless functions benefit from single-table reads; embedding bank_name avoids runtime JOINs.

Indexes created for fast lookup:

CREATE UNIQUE INDEX idx_branches_ifsc      ON branches(ifsc);
CREATE INDEX        idx_branches_bank_name ON branches(bank_name);
CREATE INDEX        idx_branches_city      ON branches(city);


CSV handling details:

Header normalization (trim, lowercase, BOM removal)

Delimiter detection (,, ;, \t, |)

Batched inserts (5k rows) to keep memory low

Skips empty IFSC rows safely

2) API design (Flask)

Entrypoint: api/index.py (works locally and on Vercel via @vercel/python).

CORS: Enabled with flask-cors for frontend use.

Endpoints:

GET /banks?page=1&limit=10
Returns distinct (bank_id, bank_name) with pagination using LIMIT/OFFSET.
total is computed from the grouped set.

GET /branches/<ifsc>
Exact IFSC lookup (UPPER(ifsc)=UPPER(?)), returns 404 if not found.

GET /branches?bank_name=XYZ&city=ABC
Case-insensitive search using LIKE with PRAGMA case_sensitive_like=OFF.
Returns [] (not 404) when there are no matches.
Capped to 500 rows per request.

3) Why this approach

SQLite + denormalized table → fast single-table reads, ideal for serverless cold starts.

Indexes → instant IFSC lookups and fast filters on bank/city.

Pagination on /banks avoids loading the entire list at once.

No env vars → fully offline, plug-and-play for reviewers.

4) Tests (pytest)

tests/test_api.py checks:

/banks returns JSON with banks and respects limit.

/branches/<ifsc> returns the same IFSC present in DB.

/branches?bank_name=... always returns an array (possibly empty).

5) Deployment

Vercel config: vercel.json routes all paths to api/index.py.

SQLite file: committed with the repo for instant API use (no build step).

Optional rebuild: run create_db.py to regenerate banks.db from CSV.

Time Taken 30 hours
