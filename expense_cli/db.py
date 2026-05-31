import sqlite3
import os
from pathlib import Path
from datetime import datetime


DB_DIR = Path.home() / ".expense-cli"
DB_PATH = DB_DIR / "data.db"


def get_db():
    """Get database connection, creating tables if needed."""
    DB_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    _create_tables(conn)
    return conn


def _create_tables(conn):
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            description TEXT NOT NULL,
            amount REAL NOT NULL,
            category TEXT DEFAULT 'uncategorized',
            source_file TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS categories (
            name TEXT PRIMARY KEY,
            budget_monthly REAL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS rules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pattern TEXT NOT NULL UNIQUE,
            category TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS bank_configs (
            name TEXT PRIMARY KEY,
            date_col INTEGER NOT NULL,
            desc_col INTEGER NOT NULL,
            amount_col INTEGER NOT NULL,
            date_format TEXT DEFAULT '%Y-%m-%d',
            skip_rows INTEGER DEFAULT 1,
            amount_negate INTEGER DEFAULT 0
        );

        CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(date);
        CREATE INDEX IF NOT EXISTS idx_transactions_category ON transactions(category);
    """)
    conn.commit()


def add_transaction(conn, date, description, amount, category="uncategorized", source_file=None):
    conn.execute(
        "INSERT INTO transactions (date, description, amount, category, source_file) VALUES (?, ?, ?, ?, ?)",
        (date, description, amount, category, source_file)
    )
    conn.commit()


def get_transactions(conn, start_date=None, end_date=None, category=None, search=None):
    query = "SELECT * FROM transactions WHERE 1=1"
    params = []

    if start_date:
        query += " AND date >= ?"
        params.append(start_date)
    if end_date:
        query += " AND date <= ?"
        params.append(end_date)
    if category:
        query += " AND category = ?"
        params.append(category)
    if search:
        query += " AND description LIKE ?"
        params.append(f"%{search}%")

    query += " ORDER BY date DESC"
    return conn.execute(query, params).fetchall()


def get_category_totals(conn, start_date=None, end_date=None):
    query = "SELECT category, SUM(amount) as total, COUNT(*) as count FROM transactions WHERE 1=1"
    params = []

    if start_date:
        query += " AND date >= ?"
        params.append(start_date)
    if end_date:
        query += " AND date <= ?"
        params.append(end_date)

    query += " GROUP BY category ORDER BY total DESC"
    return conn.execute(query, params).fetchall()


def get_rules(conn):
    return conn.execute("SELECT * FROM rules ORDER BY pattern").fetchall()


def add_rule(conn, pattern, category):
    conn.execute(
        "INSERT OR REPLACE INTO rules (pattern, category) VALUES (?, ?)",
        (pattern.lower(), category.lower())
    )
    conn.commit()


def apply_rules(conn, description):
    """Match a description against rules and return category."""
    rules = get_rules(conn)
    desc_lower = description.lower()
    for rule in rules:
        if rule["pattern"] in desc_lower:
            return rule["category"]
    return None


def set_budget(conn, category, amount):
    conn.execute(
        "INSERT OR REPLACE INTO categories (name, budget_monthly) VALUES (?, ?)",
        (category.lower(), amount)
    )
    conn.commit()


def get_budgets(conn):
    return conn.execute("SELECT * FROM categories WHERE budget_monthly > 0").fetchall()
