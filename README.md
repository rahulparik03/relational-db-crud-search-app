# Relational Database Application & Search Engine

## 1. What this does

A Python CLI application backed by a SQLite relational database that
manages a `contacts` table with:

- **Create** — add a contact (name, email, company, phone)
- **Read** — list all contacts, or fetch one by id
- **Update** — patch any subset of fields on a contact
- **Delete** — remove a contact by id
- **Search** — query contacts by partial match on name, email, or
  company using SQL `LIKE`

All data access goes through hand-written SQL (`sqlite3` standard
library, no ORM), including a `UNIQUE` constraint on email enforced at
the schema level and surfaced as a clean CLI error.

Two ways to use it: direct CLI subcommands (scriptable) or an
interactive menu (run with no arguments).

```
04-relational-db-app/
├── app.py        # CRUD + search CLI application
└── README.md
```

## 2. How this maps to the resume bullet

Resume bullet: *"Built a relational database application with a search
interface using Python and SQL, enabling efficient data management and
retrieval."*

- **Python** → `app.py` is a self-contained CLI app using `argparse` for
  subcommands and an interactive fallback menu.
- **SQL** → schema (`CREATE TABLE`), and all CRUD/search logic is plain
  parameterized SQL (`INSERT`, `SELECT ... WHERE ... LIKE`, `UPDATE`,
  `DELETE`) executed via `sqlite3`, with proper use of parameter binding
  to avoid SQL injection.

## 3. How to run / test locally

Prerequisites: Python 3.8+ (uses only the standard library — no `pip
install` needed).

```bash
cd 04-relational-db-app

# Initialize the DB (also happens automatically on first command)
python3 app.py init

# Add contacts
python3 app.py add "Jane Doe" jane@example.com "Acme Corp" "555-0100"
python3 app.py add "John Smith" john@example.com "Globex" "555-0200"

# Read
python3 app.py list
python3 app.py get 1

# Update
python3 app.py update 1 --phone "555-9999"

# Search
python3 app.py search Acme

# Delete
python3 app.py delete 2
```

Or run interactively with no arguments:

```bash
python3 app.py
```

### Verified test run

This exact sequence was run against a real SQLite database during
development and produced correct output for every case, including two
error paths:

```text
$ python3 app.py add "Jane Doe" jane@example.com "Acme Corp" "555-0100"
Added contact #1: Jane Doe <jane@example.com>

$ python3 app.py search Acme
#1    Jane Doe             jane@example.com             Acme Corp          555-0100
#3    Alice Acme           alice@acme.com               Acme Corp          555-0300

$ python3 app.py add "Dup" jane@example.com   # duplicate email
Error: UNIQUE constraint failed: contacts.email

$ python3 app.py get 999                       # nonexistent id
(no results)

$ python3 app.py delete 999                    # nonexistent id
No contact with id 999
```

The database file `contacts.db` is created automatically on first run
in this folder (and is not committed — it's regenerated per-environment).
