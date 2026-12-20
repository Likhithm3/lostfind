import os
import sqlite3
import secrets
from datetime import datetime
from pathlib import Path
from flask import Flask, render_template, request, redirect, url_for, flash, abort, session
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
INSTANCE_DIR.mkdir(exist_ok=True)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-campusfind-demo-secret")
app.config["DATABASE"] = str(INSTANCE_DIR / "campusfind.db")
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 MB
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
CATEGORIES = ["Electronics", "ID Cards", "Books & Notes", "Bags", "Keys", "Clothing", "Accessories", "Other"]
LOCATIONS = ["Library", "Main Block", "Cafeteria", "Auditorium", "Sports Ground", "Parking Area", "Hostel", "Other"]

def get_db():
    conn = sqlite3.connect(app.config["DATABASE"])
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                category TEXT NOT NULL,
                item_type TEXT NOT NULL CHECK(item_type IN ('Lost', 'Found')),
                location TEXT NOT NULL,
                event_date TEXT NOT NULL,
                contact_name TEXT NOT NULL,
                contact_email TEXT NOT NULL,
                contact_phone TEXT,
                image_filename TEXT,
                status TEXT NOT NULL DEFAULT 'Open' CHECK(status IN ('Open', 'Resolved')),
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_items_type_status ON items(item_type, status)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_items_created ON items(created_at)")
        conn.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT, full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE, password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('student', 'admin')), created_at TEXT NOT NULL
        )""")
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(items)").fetchall()}
        if "user_id" not in columns:
            conn.execute("ALTER TABLE items ADD COLUMN user_id INTEGER REFERENCES users(id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_items_user ON items(user_id)")

def current_user():
    user_id = session.get("user_id")
    if not user_id: return None
    with get_db() as conn:
        return conn.execute("SELECT id, full_name, email, role FROM users WHERE id = ?", (user_id,)).fetchone()

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user():
            flash("Please log in to continue.", "error")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped

def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = current_user()
        if not user:
            flash("Please log in as an administrator.", "error")
            return redirect(url_for("login", next=request.path))
        if user["role"] != "admin": abort(403)
        return view(*args, **kwargs)
    return wrapped

@app.context_processor
def inject_user(): return {"current_user": current_user()}

def csrf_token():
    if "_csrf_token" not in session:
        session["_csrf_token"] = secrets.token_hex(32)
    return session["_csrf_token"]

app.jinja_env.globals["csrf_token"] = csrf_token
app.jinja_env.globals["categories"] = CATEGORIES
app.jinja_env.globals["locations"] = LOCATIONS

@app.before_request
def protect_post_requests():
    if request.method == "POST":
        submitted = request.form.get("_csrf_token", "")
        expected = session.get("_csrf_token", "")
        if not expected or not secrets.compare_digest(submitted, expected):
            abort(400, description="Your form session expired. Please go back, refresh the page, and try again.")

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def save_upload(file):
    if not file or not file.filename:
        return None
    if not allowed_file(file.filename):
        raise ValueError("Please upload a JPG, JPEG, PNG or WEBP image.")
    safe_name = secure_filename(file.filename)
    suffix = Path(safe_name).suffix.lower()
    filename = f"{secrets.token_hex(12)}{suffix}"
    file.save(UPLOAD_DIR / filename)
    return filename

@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user(): return redirect(url_for("index"))
    if request.method == "POST":
        name=request.form.get("full_name", "").strip(); email=request.form.get("email", "").strip().lower()
        password=request.form.get("password", ""); confirm=request.form.get("confirm_password", "")
        if not name or "@" not in email or not password: flash("Enter your name, a valid email and password.", "error")
        elif len(password)<8: flash("Password must contain at least 8 characters.", "error")
        elif password != confirm: flash("Passwords do not match.", "error")
        else:
            try:
                with get_db() as conn:
                    conn.execute("INSERT INTO users (full_name,email,password_hash,role,created_at) VALUES (?,?,?,'student',?)", (name,email,generate_password_hash(password),datetime.now().isoformat(timespec="seconds")))
                flash("Student account created. Please log in.", "success"); return redirect(url_for("login"))
            except sqlite3.IntegrityError: flash("An account with that email already exists.", "error")
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user(): return redirect(url_for("admin_dashboard") if current_user()["role"]=="admin" else url_for("index"))
    if request.method == "POST":
        email=request.form.get("email", "").strip().lower(); password=request.form.get("password", "")
        with get_db() as conn: user=conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear(); session["user_id"]=user["id"]; flash(f"Welcome, {user['full_name']}!", "success")
            if user["role"]=="admin": return redirect(url_for("admin_dashboard"))
            dest=request.args.get("next", "")
            return redirect(dest if dest.startswith("/") and not dest.startswith("//") else url_for("index"))
        flash("Incorrect email or password.", "error")
    return render_template("auth.html", mode="login")

@app.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear(); flash("You have been logged out.", "success"); return redirect(url_for("index"))

@app.route("/admin")
@admin_required
def admin_dashboard():
    with get_db() as conn:
        users=conn.execute("SELECT id,full_name,email,role,created_at FROM users ORDER BY created_at DESC").fetchall()
        items=conn.execute("SELECT * FROM items ORDER BY created_at DESC").fetchall()
    return render_template("admin.html", users=users, items=items)

@app.cli.command("create-admin")
def create_admin():
    """Create an administrator account securely from the terminal."""
    import getpass
    init_db(); name=input("Administrator name: ").strip(); email=input("Administrator email: ").strip().lower()
    password=getpass.getpass("Administrator password (min 8 characters): ")
    if not name or "@" not in email or len(password)<8:
        print("Invalid details. Name, valid email and an 8+ character password are required."); return
    try:
        with get_db() as conn:
            conn.execute("INSERT INTO users (full_name,email,password_hash,role,created_at) VALUES (?,?,?,'admin',?)", (name,email,generate_password_hash(password),datetime.now().isoformat(timespec="seconds")))
        print("Administrator account created successfully.")
    except sqlite3.IntegrityError: print("That email already has an account.")

@app.route("/")
def index():
    keyword = request.args.get("q", "").strip()
    item_type = request.args.get("type", "").strip()
    category = request.args.get("category", "").strip()
    status = request.args.get("status", "Open").strip()
    query = "SELECT * FROM items WHERE 1=1"
    params = []
    if keyword:
        query += " AND (title LIKE ? OR description LIKE ? OR location LIKE ? OR category LIKE ?)"
        term = f"%{keyword}%"
        params.extend([term, term, term, term])
    if item_type in ("Lost", "Found"):
        query += " AND item_type = ?"
        params.append(item_type)
    if category in CATEGORIES:
        query += " AND category = ?"
        params.append(category)
    if status in ("Open", "Resolved", "All"):
        if status != "All":
            query += " AND status = ?"
            params.append(status)
    else:
        status = "Open"
        query += " AND status = 'Open'"
    query += " ORDER BY created_at DESC, id DESC"
    with get_db() as conn:
        items = conn.execute(query, params).fetchall()
        stats = {
            "total": conn.execute("SELECT COUNT(*) FROM items").fetchone()[0],
            "lost": conn.execute("SELECT COUNT(*) FROM items WHERE item_type='Lost' AND status='Open'").fetchone()[0],
            "found": conn.execute("SELECT COUNT(*) FROM items WHERE item_type='Found' AND status='Open'").fetchone()[0],
            "resolved": conn.execute("SELECT COUNT(*) FROM items WHERE status='Resolved'").fetchone()[0],
        }
    return render_template("index.html", items=items, stats=stats, q=keyword,
                           selected_type=item_type, selected_category=category, selected_status=status)

@app.route("/report", methods=["GET", "POST"])
@login_required
def report():
    if request.method == "POST":
        fields = {key: request.form.get(key, "").strip() for key in
                  ["title", "description", "category", "item_type", "location", "event_date",
                   "contact_name", "contact_email", "contact_phone"]}
        required = ["title", "description", "category", "item_type", "location", "event_date",
                    "contact_name", "contact_email"]
        if any(not fields[key] for key in required):
            flash("Please complete all required fields.", "error")
            return render_template("report.html", form=fields, today=datetime.now().date().isoformat())
        if fields["category"] not in CATEGORIES or fields["location"] not in LOCATIONS or fields["item_type"] not in ("Lost", "Found"):
            flash("Please choose valid options from the lists.", "error")
            return render_template("report.html", form=fields, today=datetime.now().date().isoformat())
        if "@" not in fields["contact_email"] or "." not in fields["contact_email"].split("@")[-1]:
            flash("Please enter a valid email address.", "error")
            return render_template("report.html", form=fields, today=datetime.now().date().isoformat())
        try:
            image_filename = save_upload(request.files.get("image"))
        except ValueError as exc:
            flash(str(exc), "error")
            return render_template("report.html", form=fields, today=datetime.now().date().isoformat())
        with get_db() as conn:
            conn.execute("""
                INSERT INTO items (title, description, category, item_type, location, event_date,
                    contact_name, contact_email, contact_phone, image_filename, created_at, user_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (fields["title"], fields["description"], fields["category"], fields["item_type"],
                  fields["location"], fields["event_date"], fields["contact_name"], fields["contact_email"],
                  fields["contact_phone"], image_filename, datetime.now().isoformat(timespec="seconds"), current_user()["id"]))
        flash("Your report has been published to the campus community.", "success")
        return redirect(url_for("index"))
    return render_template("report.html", form={}, today=datetime.now().date().isoformat())

@app.route("/item/<int:item_id>")
def item_detail(item_id):
    with get_db() as conn:
        item = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if item is None:
        abort(404)
    return render_template("detail.html", item=item)

@app.route("/item/<int:item_id>/resolve", methods=["POST"])
@login_required
def resolve_item(item_id):
    with get_db() as conn:
        item = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        if item is None: abort(404)
        user=current_user()
        if user["role"] != "admin" and item["user_id"] != user["id"]: abort(403)
        conn.execute("UPDATE items SET status = 'Resolved' WHERE id = ?", (item_id,))
    flash("This report has been marked as resolved. Thank you for helping your campus!", "success")
    return redirect(url_for("item_detail", item_id=item_id))

@app.errorhandler(400)
def bad_request(error):
    return render_template("error.html", code=400, message=getattr(error, "description", "Bad request")), 400

@app.errorhandler(403)
def forbidden(error):
    return render_template("error.html", code=403, message="You do not have permission to access this page or perform this action."), 403

@app.errorhandler(404)
def not_found(error):
    return render_template("error.html", code=404, message="The page or item you requested could not be found."), 404

@app.errorhandler(413)
def file_too_large(error):
    return render_template("error.html", code=413, message="The image is larger than 5 MB. Please choose a smaller image."), 413

# Initialize database when Render starts Gunicorn
with app.app_context():
    init_db()


if __name__ == "__main__":
    print("\nCampusFind is ready. Open http://127.0.0.1:5000 in your browser.\n")
    app.run(debug=True)
