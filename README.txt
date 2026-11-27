LIBRARY MANAGEMENT SYSTEM

Run:
1. Open this folder in VS Code.
2. Open Terminal.
3. Run: python -m pip install -r requirements.txt
4. Run: python app.py
5. Open: http://127.0.0.1:5000

Demo accounts (created when the database has no users):
User       -> user / user123
Librarian  -> librarian / lib123
Admin      -> admin / admin123

The login page authenticates these roles and sends each to its role-specific
dashboard. Admins can create additional user, librarian, and admin accounts
from Manage Users. Passwords are stored as hashes.

32 sample books are added automatically. Startup also fills in any missing
sample books in an existing database without deleting or changing existing
records.

Librarian:
- Add, view, search, edit and delete books
- View loan records
- Mark books as returned

User:
- View books
- Borrow available books
- Return borrowed books
- View borrowing history

Admin:
- Manage accounts
- View reports

For deployment, set the LIBRARY_SECRET_KEY environment variable to a long,
random secret and set SESSION_COOKIE_SECURE=1 when serving over HTTPS. The demo
accounts are for local testing; change or remove them before deployment.
