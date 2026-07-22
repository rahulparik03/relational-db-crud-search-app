#!/usr/bin/env python3
"""
A small relational-database-backed CLI application for managing a
"contacts" table: full CRUD (create, read, update, delete) plus a
basic search/query interface, all backed by SQLite via plain SQL.

Usage:
    python3 app.py init
    python3 app.py add "Jane Doe" jane@example.com "Acme Corp" "555-0100"
    python3 app.py list
    python3 app.py get <id>
    python3 app.py update <id> --name "New Name" --email new@example.com
    python3 app.py delete <id>
    python3 app.py search <query>

Run without arguments to enter an interactive menu instead.
"""
import argparse
import sqlite3
import sys
from pathlib import Path

DB_PATH = Path(__file__).parent / "contacts.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS contacts (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT NOT NULL,
    email    TEXT NOT NULL UNIQUE,
    company  TEXT,
    phone    TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);
"""


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db():
    conn = get_conn()
    with conn:
        conn.executescript(SCHEMA)
    conn.close()
    print(f"Database initialized at {DB_PATH}")


# ---------------------------------------------------------------------------
# CRUD operations
# ---------------------------------------------------------------------------
def add_contact(name, email, company=None, phone=None):
    conn = get_conn()
    try:
        with conn:
            cur = conn.execute(
                "INSERT INTO contacts (name, email, company, phone) VALUES (?, ?, ?, ?)",
                (name, email, company, phone),
            )
        print(f"Added contact #{cur.lastrowid}: {name} <{email}>")
        return cur.lastrowid
    except sqlite3.IntegrityError as e:
        print(f"Error: {e}", file=sys.stderr)
        return None
    finally:
        conn.close()


def list_contacts():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM contacts ORDER BY id").fetchall()
    conn.close()
    return rows


def get_contact(contact_id):
    conn = get_conn()
    row = conn.execute("SELECT * FROM contacts WHERE id = ?", (contact_id,)).fetchone()
    conn.close()
    return row


def update_contact(contact_id, **fields):
    fields = {k: v for k, v in fields.items() if v is not None}
    if not fields:
        print("Nothing to update.", file=sys.stderr)
        return False

    set_clause = ", ".join(f"{col} = ?" for col in fields)
    values = list(fields.values()) + [contact_id]

    conn = get_conn()
    try:
        with conn:
            cur = conn.execute(f"UPDATE contacts SET {set_clause} WHERE id = ?", values)
        conn.close()
        if cur.rowcount == 0:
            print(f"No contact with id {contact_id}", file=sys.stderr)
            return False
        print(f"Updated contact #{contact_id}")
        return True
    except sqlite3.IntegrityError as e:
        conn.close()
        print(f"Error: {e}", file=sys.stderr)
        return False


def delete_contact(contact_id):
    conn = get_conn()
    with conn:
        cur = conn.execute("DELETE FROM contacts WHERE id = ?", (contact_id,))
    conn.close()
    if cur.rowcount == 0:
        print(f"No contact with id {contact_id}", file=sys.stderr)
        return False
    print(f"Deleted contact #{contact_id}")
    return True


def search_contacts(query):
    """Basic search across name, email, and company using SQL LIKE."""
    conn = get_conn()
    like = f"%{query}%"
    rows = conn.execute(
        """
        SELECT * FROM contacts
        WHERE name LIKE ? OR email LIKE ? OR company LIKE ?
        ORDER BY id
        """,
        (like, like, like),
    ).fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Display helpers
# ---------------------------------------------------------------------------
def print_rows(rows):
    if not rows:
        print("(no results)")
        return
    for r in rows:
        print(f"#{r['id']:<4} {r['name']:<20} {r['email']:<28} {r['company'] or '':<18} {r['phone'] or ''}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def build_parser():
    parser = argparse.ArgumentParser(description="Contacts CRUD + search CLI (SQLite-backed)")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("init", help="Create the database/table if not present")

    p_add = sub.add_parser("add", help="Add a contact")
    p_add.add_argument("name")
    p_add.add_argument("email")
    p_add.add_argument("company", nargs="?", default=None)
    p_add.add_argument("phone", nargs="?", default=None)

    sub.add_parser("list", help="List all contacts")

    p_get = sub.add_parser("get", help="Get one contact by id")
    p_get.add_argument("id", type=int)

    p_update = sub.add_parser("update", help="Update fields on a contact")
    p_update.add_argument("id", type=int)
    p_update.add_argument("--name")
    p_update.add_argument("--email")
    p_update.add_argument("--company")
    p_update.add_argument("--phone")

    p_delete = sub.add_parser("delete", help="Delete a contact by id")
    p_delete.add_argument("id", type=int)

    p_search = sub.add_parser("search", help="Search contacts by name/email/company")
    p_search.add_argument("query")

    return parser


def interactive_menu():
    actions = {
        "1": ("List all", lambda: print_rows(list_contacts())),
        "2": ("Add", lambda: add_contact(
            input("Name: "), input("Email: "),
            input("Company (optional): ") or None,
            input("Phone (optional): ") or None,
        )),
        "3": ("Get by id", lambda: print_rows([r] if (r := get_contact(int(input("ID: ")))) else [])),
        "4": ("Update", lambda: update_contact(
            int(input("ID: ")),
            name=input("New name (blank=skip): ") or None,
            email=input("New email (blank=skip): ") or None,
            company=input("New company (blank=skip): ") or None,
            phone=input("New phone (blank=skip): ") or None,
        )),
        "5": ("Delete", lambda: delete_contact(int(input("ID: ")))),
        "6": ("Search", lambda: print_rows(search_contacts(input("Query: ")))),
    }
    init_db()
    while True:
        print("\n--- Contacts CLI ---")
        for k, (label, _) in actions.items():
            print(f"{k}) {label}")
        print("q) Quit")
        choice = input("> ").strip()
        if choice == "q":
            break
        action = actions.get(choice)
        if action:
            action[1]()
        else:
            print("Unknown option.")


def main():
    parser = build_parser()
    args = parser.parse_args()

    if not args.command:
        interactive_menu()
        return

    init_db()  # idempotent; ensures the table exists before any command

    if args.command == "init":
        pass  # already handled above
    elif args.command == "add":
        add_contact(args.name, args.email, args.company, args.phone)
    elif args.command == "list":
        print_rows(list_contacts())
    elif args.command == "get":
        row = get_contact(args.id)
        print_rows([row] if row else [])
    elif args.command == "update":
        update_contact(args.id, name=args.name, email=args.email, company=args.company, phone=args.phone)
    elif args.command == "delete":
        delete_contact(args.id)
    elif args.command == "search":
        print_rows(search_contacts(args.query))


if __name__ == "__main__":
    main()
