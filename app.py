from flask import Flask, render_template, request, redirect, url_for, session, flash
import os
import sqlite3
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("LIBRARY_SECRET_KEY") or os.urandom(32),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE") == "1",
)
DATABASE = "library.db"


def get_db():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    return db


def init_db():
    db = get_db()

    db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('user', 'librarian', 'admin'))
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            isbn TEXT UNIQUE NOT NULL,
            status TEXT NOT NULL DEFAULT 'available'
                CHECK(status IN ('available', 'borrowed'))
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS loans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            borrowed_at TEXT NOT NULL,
            returned_at TEXT,
            status TEXT NOT NULL DEFAULT 'borrowed'
                CHECK(status IN ('borrowed', 'returned')),
            FOREIGN KEY(book_id) REFERENCES books(id),
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    count = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if count == 0:
        db.executemany(
            "INSERT INTO users(username, password, role) VALUES (?, ?, ?)",
            [
                ("user", generate_password_hash("user123"), "user"),
                ("librarian", generate_password_hash("lib123"), "librarian"),
                ("admin", generate_password_hash("admin123"), "admin"),
            ],
        )

    sample_books = [
        ("Python Programming", "Mark Lutz", "9781449355739"),
        ("Artificial Intelligence", "Stuart Russell", "9780134610993"),
        ("Data Science Handbook", "Field Cady", "9781119092919"),
        ("Clean Code", "Robert C. Martin", "9780132350884"),
        ("Computer Networks", "Andrew S. Tanenbaum", "9780132126953"),
        ("Machine Learning", "Tom M. Mitchell", "9780070428072"),
        ("Database System Concepts", "Abraham Silberschatz", "9780073523323"),
        ("Operating System Concepts", "Abraham Silberschatz", "9781118063330"),
        ("The Pragmatic Programmer", "David Thomas and Andrew Hunt", "9780135957059"),
        ("The C Programming Language", "Brian W. Kernighan and Dennis M. Ritchie", "9780131103627"),
        ("Design Patterns", "Erich Gamma, Richard Helm, Ralph Johnson, and John Vlissides", "9780201633610"),
        ("Effective Java", "Joshua Bloch", "9780134685991"),
        ("Head First Design Patterns", "Eric Freeman and Elisabeth Robson", "9780596007126"),
        ("Python Crash Course", "Eric Matthes", "9781593279288"),
        ("Fluent Python", "Luciano Ramalho", "9781491946008"),
        ("Automate the Boring Stuff with Python", "Al Sweigart", "9781593279929"),
        ("The Linux Programming Interface", "Michael Kerrisk", "9781593272203"),
        ("Computer Organization and Design", "David A. Patterson and John L. Hennessy", "9780124077263"),
        ("Introduction to Algorithms", "Thomas H. Cormen, Charles E. Leiserson, Ronald L. Rivest, and Clifford Stein", "9780262046305"),
        ("The Elements of Statistical Learning", "Trevor Hastie, Robert Tibshirani, and Jerome Friedman", "9780387848570"),
        ("Deep Learning", "Ian Goodfellow, Yoshua Bengio, and Aaron Courville", "9780262035613"),
        ("Hands-On Machine Learning", "Aurelien Geron", "9781098125974"),
        ("The Design of Everyday Things", "Don Norman", "9780465050659"),
        ("Thinking, Fast and Slow", "Daniel Kahneman", "9780374533557"),
        ("1984", "George Orwell", "9780451524935"),
        ("To Kill a Mockingbird", "Harper Lee", "9780061120084"),
        ("Pride and Prejudice", "Jane Austen", "9780141439518"),
        ("The Great Gatsby", "F. Scott Fitzgerald", "9780743273565"),
        ("The Hobbit", "J. R. R. Tolkien", "9780547928227"),
        ("A Brief History of Time", "Stephen Hawking", "9780553380163"),
        ("The Selfish Gene", "Richard Dawkins", "9780198788607"),
        ("Sapiens", "Yuval Noah Harari", "9780062316097"),
    ]
    db.executemany(
        "INSERT OR IGNORE INTO books(title, author, isbn, status) VALUES (?, ?, ?, 'available')",
        sample_books,
    )

    db.commit()
    db.close()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login first.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login"))
            if session.get("role") not in roles:
                flash("You do not have permission to access that page.", "danger")
                return redirect(url_for("dashboard"))
            return view(*args, **kwargs)
        return wrapped
    return decorator


@app.context_processor
def inject_now():
    return {"current_year": datetime.now().year}


@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        db.close()

        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            flash("Login successful.", "success")
            return redirect(url_for("dashboard"))

        flash("Invalid username or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    role = session["role"]
    if role == "user":
        return redirect(url_for("user_dashboard"))
    if role == "librarian":
        return redirect(url_for("librarian_dashboard"))
    return redirect(url_for("admin_dashboard"))


@app.route("/user")
@role_required("user")
def user_dashboard():
    db = get_db()
    books = db.execute(
        "SELECT * FROM books ORDER BY id DESC"
    ).fetchall()
    loans = db.execute("""
        SELECT loans.*, books.title, books.author, books.isbn
        FROM loans
        JOIN books ON books.id = loans.book_id
        WHERE loans.user_id = ?
        ORDER BY loans.id DESC
    """, (session["user_id"],)).fetchall()
    db.close()
    return render_template("user_dashboard.html", books=books, loans=loans)


@app.post("/user/borrow/<int:book_id>")
@role_required("user")
def borrow_book(book_id):
    db = get_db()
    book = db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()

    if not book:
        flash("Book not found.", "danger")
    elif book["status"] != "available":
        flash("This book is already borrowed.", "warning")
    else:
        db.execute(
            "UPDATE books SET status = 'borrowed' WHERE id = ?", (book_id,)
        )
        db.execute("""
            INSERT INTO loans(book_id, user_id, borrowed_at, status)
            VALUES (?, ?, ?, 'borrowed')
        """, (book_id, session["user_id"], datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        db.commit()
        flash("Book borrowed successfully.", "success")

    db.close()
    return redirect(url_for("user_dashboard"))


@app.post("/user/return/<int:loan_id>")
@role_required("user")
def return_book(loan_id):
    db = get_db()
    loan = db.execute("""
        SELECT * FROM loans
        WHERE id = ? AND user_id = ? AND status = 'borrowed'
    """, (loan_id, session["user_id"])).fetchone()

    if not loan:
        flash("Active loan not found.", "danger")
    else:
        db.execute(
            "UPDATE loans SET status='returned', returned_at=? WHERE id=?",
            (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), loan_id),
        )
        db.execute(
            "UPDATE books SET status='available' WHERE id=?",
            (loan["book_id"],),
        )
        db.commit()
        flash("Book returned successfully.", "success")

    db.close()
    return redirect(url_for("user_dashboard"))


@app.route("/librarian")
@role_required("librarian")
def librarian_dashboard():
    db = get_db()
    total = db.execute("SELECT COUNT(*) FROM books").fetchone()[0]
    available = db.execute(
        "SELECT COUNT(*) FROM books WHERE status='available'"
    ).fetchone()[0]
    borrowed = db.execute(
        "SELECT COUNT(*) FROM books WHERE status='borrowed'"
    ).fetchone()[0]
    recent_loans = db.execute("""
        SELECT loans.*, books.title, users.username
        FROM loans
        JOIN books ON books.id = loans.book_id
        JOIN users ON users.id = loans.user_id
        ORDER BY loans.id DESC
        LIMIT 10
    """).fetchall()
    db.close()
    return render_template(
        "librarian_dashboard.html",
        total=total, available=available, borrowed=borrowed,
        recent_loans=recent_loans
    )


@app.route("/librarian/books")
@role_required("librarian")
def manage_books():
    q = request.args.get("q", "").strip()
    db = get_db()
    if q:
        books = db.execute("""
            SELECT * FROM books
            WHERE title LIKE ? OR author LIKE ? OR isbn LIKE ?
            ORDER BY id DESC
        """, (f"%{q}%", f"%{q}%", f"%{q}%")).fetchall()
    else:
        books = db.execute("SELECT * FROM books ORDER BY id DESC").fetchall()
    db.close()
    return render_template("books.html", books=books, q=q)


@app.route("/librarian/books/add", methods=["GET", "POST"])
@role_required("librarian")
def add_book():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        isbn = request.form.get("isbn", "").strip()

        if not title or not author or not isbn:
            flash("All book fields are required.", "warning")
            return render_template("book_form.html", book=None)

        db = get_db()
        try:
            db.execute(
                "INSERT INTO books(title, author, isbn, status) VALUES (?, ?, ?, 'available')",
                (title, author, isbn),
            )
            db.commit()
            flash("Book added successfully.", "success")
            return redirect(url_for("manage_books"))
        except sqlite3.IntegrityError:
            flash("ISBN already exists.", "danger")
        finally:
            db.close()

    return render_template("book_form.html", book=None)


@app.route("/librarian/books/edit/<int:book_id>", methods=["GET", "POST"])
@role_required("librarian")
def edit_book(book_id):
    db = get_db()
    book = db.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()

    if not book:
        db.close()
        flash("Book not found.", "danger")
        return redirect(url_for("manage_books"))

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        isbn = request.form.get("isbn", "").strip()

        if not title or not author or not isbn:
            flash("All book fields are required.", "warning")
            db.close()
            return render_template("book_form.html", book=book)

        try:
            db.execute(
                "UPDATE books SET title=?, author=?, isbn=? WHERE id=?",
                (title, author, isbn, book_id),
            )
            db.commit()
            flash("Book updated successfully.", "success")
            db.close()
            return redirect(url_for("manage_books"))
        except sqlite3.IntegrityError:
            flash("ISBN already belongs to another book.", "danger")

    db.close()
    return render_template("book_form.html", book=book)


@app.post("/librarian/books/delete/<int:book_id>")
@role_required("librarian")
def delete_book(book_id):
    db = get_db()
    active = db.execute(
        "SELECT COUNT(*) FROM loans WHERE book_id=? AND status='borrowed'",
        (book_id,)
    ).fetchone()[0]

    if active:
        flash("A borrowed book cannot be deleted.", "warning")
    else:
        db.execute("DELETE FROM loans WHERE book_id=?", (book_id,))
        db.execute("DELETE FROM books WHERE id=?", (book_id,))
        db.commit()
        flash("Book deleted successfully.", "success")

    db.close()
    return redirect(url_for("manage_books"))


@app.route("/librarian/loans")
@role_required("librarian")
def manage_loans():
    db = get_db()
    loans = db.execute("""
        SELECT loans.*, books.title, users.username
        FROM loans
        JOIN books ON books.id = loans.book_id
        JOIN users ON users.id = loans.user_id
        ORDER BY loans.id DESC
    """).fetchall()
    db.close()
    return render_template("loans.html", loans=loans)


@app.post("/librarian/loans/return/<int:loan_id>")
@role_required("librarian")
def librarian_return(loan_id):
    db = get_db()
    loan = db.execute(
        "SELECT * FROM loans WHERE id=? AND status='borrowed'", (loan_id,)
    ).fetchone()

    if loan:
        db.execute(
            "UPDATE loans SET status='returned', returned_at=? WHERE id=?",
            (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), loan_id),
        )
        db.execute(
            "UPDATE books SET status='available' WHERE id=?",
            (loan["book_id"],),
        )
        db.commit()
        flash("Book marked as returned.", "success")
    else:
        flash("Active loan not found.", "danger")

    db.close()
    return redirect(url_for("manage_loans"))


@app.route("/admin")
@role_required("admin")
def admin_dashboard():
    db = get_db()
    user_count = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    book_count = db.execute("SELECT COUNT(*) FROM books").fetchone()[0]
    borrowed_count = db.execute(
        "SELECT COUNT(*) FROM books WHERE status='borrowed'"
    ).fetchone()[0]
    loan_count = db.execute("SELECT COUNT(*) FROM loans").fetchone()[0]
    db.close()
    return render_template(
        "admin_dashboard.html",
        user_count=user_count,
        book_count=book_count,
        borrowed_count=borrowed_count,
        loan_count=loan_count,
    )


@app.route("/admin/users")
@role_required("admin")
def manage_users():
    db = get_db()
    users = db.execute(
        "SELECT id, username, role FROM users ORDER BY id DESC"
    ).fetchall()
    db.close()
    return render_template("users.html", users=users)


@app.post("/admin/users/add")
@role_required("admin")
def add_user():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    role = request.form.get("role", "")

    if not username or not password or role not in ("user", "librarian", "admin"):
        flash("Enter valid username, password and role.", "warning")
        return redirect(url_for("manage_users"))

    db = get_db()
    try:
        db.execute(
            "INSERT INTO users(username, password, role) VALUES (?, ?, ?)",
            (username, generate_password_hash(password), role),
        )
        db.commit()
        flash("User created successfully.", "success")
    except sqlite3.IntegrityError:
        flash("Username already exists.", "danger")
    finally:
        db.close()

    return redirect(url_for("manage_users"))


@app.post("/admin/users/delete/<int:user_id>")
@role_required("admin")
def delete_user(user_id):
    if user_id == session["user_id"]:
        flash("You cannot delete your own admin account.", "warning")
        return redirect(url_for("manage_users"))

    db = get_db()
    active_loans = db.execute(
        "SELECT COUNT(*) FROM loans WHERE user_id=? AND status='borrowed'",
        (user_id,)
    ).fetchone()[0]

    if active_loans:
        flash("User has active borrowed books and cannot be deleted.", "warning")
    else:
        db.execute("DELETE FROM users WHERE id=?", (user_id,))
        db.commit()
        flash("User deleted successfully.", "success")

    db.close()
    return redirect(url_for("manage_users"))


@app.route("/admin/reports")
@role_required("admin")
def reports():
    db = get_db()
    stats = {
        "users": db.execute("SELECT COUNT(*) FROM users").fetchone()[0],
        "books": db.execute("SELECT COUNT(*) FROM books").fetchone()[0],
        "available": db.execute(
            "SELECT COUNT(*) FROM books WHERE status='available'"
        ).fetchone()[0],
        "borrowed": db.execute(
            "SELECT COUNT(*) FROM books WHERE status='borrowed'"
        ).fetchone()[0],
        "loans": db.execute("SELECT COUNT(*) FROM loans").fetchone()[0],
        "returned": db.execute(
            "SELECT COUNT(*) FROM loans WHERE status='returned'"
        ).fetchone()[0],
    }
    db.close()
    return render_template("reports.html", stats=stats)


if __name__ == "__main__":
    init_db()
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
