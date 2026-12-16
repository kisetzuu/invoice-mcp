"""Create invoices.db with sample accounts, invoices, and an empty tasks table.

Run once: python seed_db.py
"""

import sqlite3
from datetime import date, timedelta
from pathlib import Path

DB_PATH = Path(__file__).parent / "invoices.db"

ACCOUNTS = [
    (1, "Lakeside HOA", "Cebu", "maria@lakeside.example"),
    (2, "Pine Ridge Community", "Manila", "jon@pineridge.example"),
    (3, "Harbor View Condos", "Davao", "ana@harborview.example"),
    (4, "Sunset Villas", "Cebu", "leo@sunset.example"),
]

# (account_id, amount, days_ago_due, paid)
INVOICES = [
    (1, 12500.00, 75, 0),
    (1, 8200.00, 20, 0),
    (1, 5400.00, 95, 1),
    (2, 30000.00, 120, 0),
    (2, 4500.00, 10, 1),
    (3, 9800.00, 65, 0),
    (3, 7100.00, 35, 0),
    (4, 15000.00, -5, 0),  # not due yet
    (4, 2200.00, 40, 1),
]


def main() -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.executescript(
        """
        CREATE TABLE accounts (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            region TEXT NOT NULL,
            contact_email TEXT NOT NULL
        );
        CREATE TABLE invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            account_id INTEGER NOT NULL REFERENCES accounts(id),
            amount REAL NOT NULL,
            due_date TEXT NOT NULL,
            paid INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            account_id INTEGER NOT NULL REFERENCES accounts(id),
            note TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )
    cur.executemany("INSERT INTO accounts VALUES (?, ?, ?, ?)", ACCOUNTS)
    today = date.today()
    cur.executemany(
        "INSERT INTO invoices (account_id, amount, due_date, paid) VALUES (?, ?, ?, ?)",
        [(a, amt, (today - timedelta(days=d)).isoformat(), p) for a, amt, d, p in INVOICES],
    )
    con.commit()
    con.close()
    print(f"Created {DB_PATH} with {len(ACCOUNTS)} accounts and {len(INVOICES)} invoices.")


if __name__ == "__main__":
    main()
