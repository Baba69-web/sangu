import base64
import hashlib
import re
import tkinter as tk
from tkinter import messagebox, simpledialog
import mysql.connector as myl
import random as r
DB_HOST = "localhost"
DB_USER = "root"
DB_PASSWORD = "vasss"
DB_NAME = "vault_db"
BG_MAIN = "#0b0f16"
BG_SIDEBAR = "#111827"
BG_CARD = "#141a23"
BG_INPUT = "#1b2230"
BG_BORDER = "#243041"
ACCENT = "#7c5cff"
ACCENT_DARK = "#5b43d6"
TEXT_MAIN = "#f4f7fb"
TEXT_MUTED = "#9aa4b2"
TEXT_DIM = "#6b7280"
SUCCESS = "#22c55e"
DANGER = "#ef4444"
WARN = "#f59e0b"
ROW_ALT = "#101722"
SELECTION_BG = "#1e2433"
CATEGORY_CONFIG = {
    "logins": {
        "title": "Logins", "singular": "Login", "icon": "🔑", "table": "logins", "summary": ["name", "username", "uri"],
        "fields": [("name", "Name", "text", True, "name"), ("username", "Username", "text", True, "username"), ("password", "Password", "secret", True, ""), ("uri", "Website URL", "text", False, "url"), ("notes", "Notes", "multiline", False, "")],
        "sections": [("Login Details", ["name", "username", "password", "uri", "notes"])]
    },
    "cards": {
        "title": "Cards", "singular": "Card", "icon": "💳", "table": "cards", "summary": ["card_name", "holder", "number"],
        "fields": [("card_name", "Card Name", "text", True, ""), ("holder", "Cardholder Name", "text", True, "name"), ("number", "Card Number", "secret", True, "card"), ("expiry", "Expiry (MM/YY)", "text", True, "expiry"), ("cvv", "CVV", "secret", True, "cvv"), ("notes", "Notes", "multiline", False, "")],
        "sections": [("Card Details", ["card_name", "holder", "number", "expiry", "cvv", "notes"])]
    },
    "identities": {
        "title": "Identities", "singular": "Identity", "icon": "🎫", "table": "identities", "summary": ["name", "email", "mobile"],
        "fields": [("name", "Full Name", "text", True, "name"), ("email", "Email", "text", True, "email"), ("mobile", "Mobile Number", "text", True, "mobile"), ("passport_number", "Passport Number", "text", False, ""), ("voter_id", "Voter ID", "text", False, ""), ("driving_license", "Driving Licence", "text", False, ""), ("aadhar", "Aadhaar Number", "secret", False, "aadhaar"), ("pan", "PAN Number", "secret", False, "pan"), ("address", "Address", "multiline", False, ""), ("bank_name", "Bank Name", "text", False, ""), ("account_number", "Bank Account Number", "secret", False, "digits"), ("ifsc", "IFSC Code", "text", False, "ifsc"), ("account_type", "Account Type", "text", False, ""), ("net_banking_user_id", "Net Banking User ID", "text", False, ""), ("net_banking_password", "Net Banking Password", "secret", False, ""), ("linked_card", "Linked Card (Optional)", "text", False, ""), ("notes", "Notes", "multiline", False, "")],
        "sections": [("Personal Details", ["name", "email", "mobile"]), ("Documents", ["passport_number", "voter_id", "driving_license", "aadhar", "pan"]), ("Address", ["address"]), ("Bank Details", ["bank_name", "account_number", "ifsc", "account_type", "net_banking_user_id", "net_banking_password", "linked_card"]), ("Notes", ["notes"])]
    }
}
SECRET_KEYS = {k for c in CATEGORY_CONFIG.values() for k, _, t, _, _ in c["fields"] if t == "secret"}
root = None
current_user = None
current_history_id = None
current_category = "logins"
sidebar_buttons = {}
search_var = sort_var = None
content_frame = header_title = header_subtitle = add_button = action_toolbar = None
selected_record_id = None
card_widgets_map = {}
scroll_state = {}
def encode_text(value):
    return base64.b64encode(value.encode()).decode() if value else ""
def decode_text(value):
    try:
        return base64.b64decode(value.encode()).decode() if value else ""
    except Exception:
        return ""
def hash_password(value):
    return hashlib.sha256(value.encode()).hexdigest()
def db(database=True):
    args = {"host": DB_HOST, "user": DB_USER, "password": DB_PASSWORD, "use_pure": True}
    if database:
        args["database"] = DB_NAME
    return myl.connect(**args)
def query(sql, params=(), fetch=False, one=False, dicts=False, commit=False):
    con = cur = None
    try:
        con = db()
        cur = con.cursor(dictionary=dicts)
        cur.execute(sql, params)
        data = cur.fetchone() if one else cur.fetchall() if fetch else cur.lastrowid
        if commit:
            con.commit()
        return data
    except Exception:
        if con:
            con.rollback()
        raise
    finally:
        if cur:
            cur.close()
        if con:
            con.close()
def run_setup(cur):
    ddl = [
        "CREATE TABLE IF NOT EXISTS users (id INT AUTO_INCREMENT PRIMARY KEY, username VARCHAR(100) UNIQUE NOT NULL, password_hash CHAR(64) NOT NULL, recovery_username VARCHAR(100), recovery_password_hash CHAR(64), nominee_username VARCHAR(100), nominee_password_hash CHAR(64), created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
        "CREATE TABLE IF NOT EXISTS logins (id INT AUTO_INCREMENT PRIMARY KEY, user_id INT, name VARCHAR(120), username VARCHAR(120), password TEXT, uri VARCHAR(255), notes TEXT, transferred_from VARCHAR(100), source_record_id INT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
        "CREATE TABLE IF NOT EXISTS cards (id INT AUTO_INCREMENT PRIMARY KEY, user_id INT, card_name VARCHAR(120), holder VARCHAR(120), number TEXT, expiry VARCHAR(20), cvv TEXT, notes TEXT, transferred_from VARCHAR(100), source_record_id INT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
        "CREATE TABLE IF NOT EXISTS identities (id INT AUTO_INCREMENT PRIMARY KEY, user_id INT, name VARCHAR(120), email VARCHAR(120), mobile VARCHAR(30), passport_number VARCHAR(60), voter_id VARCHAR(60), driving_license VARCHAR(60), aadhar TEXT, pan TEXT, address TEXT, bank_name VARCHAR(120), account_number TEXT, ifsc VARCHAR(40), account_type VARCHAR(40), net_banking_user_id VARCHAR(120), net_banking_password TEXT, linked_card VARCHAR(120), notes TEXT, transferred_from VARCHAR(100), source_record_id INT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
        "CREATE TABLE IF NOT EXISTS login_history (history_id INT AUTO_INCREMENT PRIMARY KEY, user_id INT, username VARCHAR(100), full_name VARCHAR(120), login_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP, logout_time TIMESTAMP NULL, status VARCHAR(30) DEFAULT 'Active', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4",
        "CREATE TABLE IF NOT EXISTS transfer_tracking (transfer_id INT AUTO_INCREMENT PRIMARY KEY, owner_id INT, nominee_id INT, category VARCHAR(40), source_record_id INT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, UNIQUE KEY uq_transfer (owner_id, nominee_id, category, source_record_id)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4"
    ]
    for item in ddl:
        cur.execute(item)
def has_column(cur, table, column):
    cur.execute("SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s AND COLUMN_NAME=%s", (DB_NAME, table, column))
    row = cur.fetchone()
    return bool(row and row[0])
def add_column(cur, table, column, definition):
    if not has_column(cur, table, column):
        cur.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
def setup_database():
    con = db(False)
    cur = con.cursor()
    cur.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
    con.commit()
    cur.close()
    con.close()
    con = db()
    cur = con.cursor()
    try:
        run_setup(cur)
        user_cols = {"recovery_username": "VARCHAR(100)", "recovery_password_hash": "CHAR(64)", "nominee_username": "VARCHAR(100)", "nominee_password_hash": "CHAR(64)", "created_at": "TIMESTAMP DEFAULT CURRENT_TIMESTAMP", "updated_at": "TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"}
        table_cols = {"logins": ["name VARCHAR(120)", "username VARCHAR(120)", "password TEXT", "uri VARCHAR(255)", "notes TEXT"], "cards": ["card_name VARCHAR(120)", "holder VARCHAR(120)", "number TEXT", "expiry VARCHAR(20)", "cvv TEXT", "notes TEXT"], "identities": ["name VARCHAR(120)", "email VARCHAR(120)", "mobile VARCHAR(30)", "passport_number VARCHAR(60)", "voter_id VARCHAR(60)", "driving_license VARCHAR(60)", "aadhar TEXT", "pan TEXT", "address TEXT", "bank_name VARCHAR(120)", "account_number TEXT", "ifsc VARCHAR(40)", "account_type VARCHAR(40)", "net_banking_user_id VARCHAR(120)", "net_banking_password TEXT", "linked_card VARCHAR(120)", "notes TEXT"]}
        for col, definition in user_cols.items():
            add_column(cur, "users", col, definition)
        for table, cols in table_cols.items():
            add_column(cur, table, "user_id", "INT")
            add_column(cur, table, "transferred_from", "VARCHAR(100)")
            add_column(cur, table, "source_record_id", "INT")
            add_column(cur, table, "created_at", "TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
            add_column(cur, table, "updated_at", "TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP")
            for spec in cols:
                add_column(cur, table, spec.split()[0], " ".join(spec.split()[1:]))
        for col in ["user_id INT", "username VARCHAR(100)", "full_name VARCHAR(120)", "login_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP", "logout_time TIMESTAMP NULL", "status VARCHAR(30) DEFAULT 'Active'"]:
            add_column(cur, "login_history", col.split()[0], " ".join(col.split()[1:]))
        if has_column(cur, "identities", "phone"):
            cur.execute("UPDATE identities SET mobile=phone WHERE (mobile IS NULL OR mobile='') AND phone IS NOT NULL")
        con.commit()
    finally:
        cur.close()
        con.close()
def clear_window():
    for w in root.winfo_children():
        w.destroy()
def current_user_id():
    return current_user.get("vault_user_id") if current_user else None
def owner_password_ok():
    if not current_user or current_user.get("role") == "admin":
        return True
    pwd = simpledialog.askstring("Second Verification", "Enter your login password:", show="*", parent=root)
    if not pwd:
        return False
    ok = hash_password(pwd) == current_user.get("verify_hash", current_user.get("password_hash"))
    if not ok:
        messagebox.showerror("CredVault", "Second verification failed.")
    return ok
def verify_before_secret(action):
    return owner_password_ok() if action else True
def create_entry(parent, value="", show="", readonly=False, width=None):
    ent = tk.Entry(parent, bg=BG_INPUT, fg=TEXT_MAIN, insertbackground=TEXT_MAIN, relief="flat", font=("Segoe UI", 10), highlightthickness=2, highlightbackground=ACCENT, highlightcolor=ACCENT, disabledforeground=TEXT_MAIN, readonlybackground=BG_INPUT, show=show)
    if width:
        ent.configure(width=width)
    ent.insert(0, value or "")
    if readonly:
        ent.configure(state="readonly")
    return ent
def create_text(parent, value="", height=4):
    txt = tk.Text(parent, height=height, bg=BG_INPUT, fg=TEXT_MAIN, insertbackground=TEXT_MAIN, relief="flat", wrap="word", font=("Segoe UI", 10), highlightthickness=2, highlightbackground=ACCENT, highlightcolor=ACCENT)
    txt.insert("1.0", value or "")
    return txt
def pass_gen():
    chars = list("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!@#$%^&*()_+-=[]{}|:,.<>?/~`'\"")
    pas = ""
    while len(pas) != 8:
        pas += r.choice(chars)
    return pas
def strength_info(pwd):
    score = 0
    tips = []
    tests = [(len(pwd) >= 8, "use 8+ chars"), (re.search(r"[A-Z]", pwd), "add uppercase"), (re.search(r"[a-z]", pwd), "add lowercase"), (re.search(r"\d", pwd), "add numbers"), (re.search(r"[^A-Za-z0-9]", pwd), "add symbols")]
    for ok, tip in tests:
        score += 1 if ok else 0
        if not ok:
            tips.append(tip)
    labels = ["Very Weak", "Very Weak", "Weak", "Medium", "Strong", "Very Strong"]
    colors = [DANGER, DANGER, WARN, "#eab308", SUCCESS, ACCENT]
    return labels[score], colors[score], "Suggestion: " + ", ".join(tips[:2]) if tips else "Excellent password."
def attach_strength(entry, parent):
    label = tk.Label(parent, text="Very Weak - start typing", bg=BG_CARD, fg=DANGER, font=("Segoe UI", 8, "bold"))
    label.pack(anchor="w", pady=(4, 0))
    def update(_event=None):
        text, color, tip = strength_info(entry.get())
        label.configure(text=f"{text} - {tip}", fg=color)
    entry.bind("<KeyRelease>", update)
    update()
    return label
def field_map(config):
    return {f[0]: {"key": f[0], "label": f[1], "kind": f[2], "required": f[3], "validator": f[4]} for f in config["fields"]}
def is_secret(field):
    return field["kind"] == "secret"
def is_multiline(field):
    return field["kind"] == "multiline"
def validate_value(label, value, validator, required=False):
    if required and not value:
        return f"{label} is required."
    if not value:
        return None
    checks = {"name": (r"^[A-Za-z .']+$", f"{label} can contain only alphabets, spaces, dot, and apostrophe."), "username": (r"^\w+$", f"{label} can contain only letters, numbers, and underscore and no spaces."), "email": (r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$", "Enter a valid email address."), "mobile": (r"^\d{10}$", "Mobile number must be exactly 10 digits."), "aadhaar": (r"^\d{12}$", "Aadhaar number must be exactly 12 digits."), "pan": (r"^[A-Z]{5}\d{4}[A-Z]$", "PAN must use ABCDE1234F format."), "ifsc": (r"^[A-Z]{4}0[A-Z0-9]{6}$", "IFSC must be valid, e.g. ABCD0123456."), "card": (r"^\d{13,19}$", "Card number must contain 13 to 19 digits."), "cvv": (r"^\d{3,4}$", "CVV must be 3 or 4 digits."), "expiry": (r"^(0[1-9]|1[0-2])/\d{2}$", "Expiry must be MM/YY with a valid month."), "url": (r"^(https?://)?([A-Za-z0-9-]+\.)+[A-Za-z]{2,}(/.*)?$", "Enter a valid website URL."), "digits": (r"^\d+$", f"{label} must contain digits only.")}
    pattern, error = checks.get(validator, (None, None))
    return None if not pattern or re.match(pattern, value) else error
def validate_payload(config, values):
    for field in field_map(config).values():
        err = validate_value(field["label"], values.get(field["key"], ""), field["validator"], field["required"])
        if err:
            return err
    return None
def user_by_username(username):
    return query("SELECT * FROM users WHERE username=%s", (username,), fetch=True, one=True, dicts=True)
def validate_registration(username, password, name, email, mobile):
    for label, val, validator in [("Full Name", name, "name"), ("Username", username, "username"), ("Email", email, "email"), ("Mobile", mobile, "mobile")]:
        err = validate_value(label, val, validator, True)
        if err:
            return err
    if len(password) < 6:
        return "Account password must be at least 6 characters."
    if username.lower() == "admin":
        return "Username 'admin' is reserved."
    try:
        if user_by_username(username):
            return "Username already exists."
        row = query("SELECT email, mobile FROM identities WHERE email=%s OR mobile=%s LIMIT 1", (email, mobile), fetch=True, one=True, dicts=True)
        if row:
            return "Email address already exists." if row.get("email") == email else "Mobile number already exists."
    except Exception as exc:
        return f"Database check failed. Details: {exc}"
    return None
def register_user(username, password, name, email, mobile):
    con = cur = None
    try:
        con = db()
        cur = con.cursor()
        cur.execute("INSERT INTO users (username, password_hash) VALUES (%s,%s)", (username, hash_password(password)))
        uid = cur.lastrowid
        cur.execute("INSERT INTO identities (user_id, name, email, mobile) VALUES (%s,%s,%s,%s)", (uid, name, email, mobile))
        con.commit()
        return True
    except Exception as exc:
        if con:
            con.rollback()
        messagebox.showerror("Register", f"Could not create account: {exc}")
        return False
    finally:
        if cur:
            cur.close()
        if con:
            con.close()
def verify_login(username, password):
    try:
        user = user_by_username(username)
        if user and user["password_hash"] == hash_password(password):
            ident = query("SELECT name FROM identities WHERE user_id=%s ORDER BY id LIMIT 1", (user["id"],), fetch=True, one=True, dicts=True) or {}
            return {"id": user["id"], "vault_user_id": user["id"], "username": user["username"], "full_name": ident.get("name", ""), "password_hash": user["password_hash"], "verify_hash": user["password_hash"], "role": "user", "access": "owner"}
    except Exception as exc:
        messagebox.showerror("Database Error", f"Could not verify login: {exc}")
    return None
def start_history(user, status="Active"):
    global current_history_id
    if user.get("role") == "admin":
        current_history_id = None
        return
    current_history_id = query("INSERT INTO login_history (user_id, username, full_name, status) VALUES (%s,%s,%s,%s)", (user["vault_user_id"], user["username"], user.get("full_name", ""), status), commit=True)
def finish_history():
    global current_history_id
    if current_history_id:
        query("UPDATE login_history SET logout_time=CURRENT_TIMESTAMP, status='Logged Out' WHERE history_id=%s", (current_history_id,), commit=True)
        current_history_id = None
def logout():
    global current_user
    finish_history()
    current_user = None
    show_login_screen()
def frame_button(parent, text, command, bg=ACCENT, fg="white"):
    return tk.Button(parent, text=text, command=command, bg=bg, fg=fg, relief="flat", font=("Segoe UI", 11, "bold"), activebackground=ACCENT_DARK, activeforeground="white")
def popup_base(title):
    root.withdraw()
    pop = tk.Toplevel(root)
    pop.title(title)
    pop.attributes("-fullscreen", True)
    pop.configure(bg=BG_CARD)
    def close():
        pop.destroy()
        root.deiconify()
    pop.protocol("WM_DELETE_WINDOW", close)
    tk.Frame(pop, bg=BG_CARD, height=20).pack(fill="x")
    return pop, close
def auth_popup(title, labels, callback):
    pop = tk.Toplevel(root)
    pop.title(title)
    pop.configure(bg=BG_CARD)
    pop.geometry("460x360")
    pop.grab_set()
    tk.Label(pop, text=title, font=("Segoe UI", 18, "bold"), bg=BG_CARD, fg=TEXT_MAIN).pack(pady=(24, 14))
    entries = {}
    for key, label, secret in labels:
        box = tk.Frame(pop, bg=BG_CARD)
        box.pack(fill="x", padx=32, pady=6)
        tk.Label(box, text=label, bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 9, "bold")).pack(anchor="w")
        entries[key] = create_entry(box, show="*" if secret else "")
        entries[key].pack(fill="x", ipady=7)
        if secret:
            attach_strength(entries[key], box)
    def submit():
        callback({k: e.get().strip() for k, e in entries.items()}, pop)
    frame_button(pop, "Continue", submit).pack(fill="x", padx=32, pady=18, ipady=7)
    tk.Button(pop, text="Cancel", command=pop.destroy, bg=BG_INPUT, fg=TEXT_MAIN, relief="flat", font=("Segoe UI", 10, "bold")).pack(fill="x", padx=32, ipady=7)
    pop.bind("<Return>", lambda _e: submit())
def show_register_screen():
    clear_window()
    root.configure(bg="#0f1220")
    outer = tk.Frame(root, bg="#0f1220")
    outer.pack(fill="both", expand=True)
    card = tk.Frame(outer, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1)
    card.place(relx=0.5, rely=0.5, anchor="center", width=450, height=720)
    tk.Label(card, text="📝", font=("Segoe UI Emoji", 34), bg=BG_CARD, fg=ACCENT).pack(pady=(20, 10))
    tk.Label(card, text="Create Account", font=("Segoe UI", 22, "bold"), bg=BG_CARD, fg=TEXT_MAIN).pack(pady=(0, 10))
    tk.Label(card, text="Fill out your primary identity details below.", font=("Segoe UI", 9), bg=BG_CARD, fg=TEXT_MUTED).pack(pady=(0, 20))
    entries = {}
    for key, label, show in [("name", "Full Name:", ""), ("email", "Email Address:", ""), ("mobile", "Mobile Number:", ""), ("username", "Username:", ""), ("password", "Password:", "*")]:
        row = tk.Frame(card, bg=BG_CARD)
        row.pack(fill="x", padx=32, pady=(0, 8))
        tk.Label(row, text=label, font=("Segoe UI", 10, "bold"), bg=BG_CARD, fg=TEXT_MAIN).pack(anchor="w", pady=(0, 2))
        entries[key] = create_entry(row, show=show, width=28)
        entries[key].pack(fill="x", ipady=7)
        if key == "password":
            attach_strength(entries[key], row)
    def register():
        data = {k: v.get().strip() for k, v in entries.items()}
        err = validate_registration(data["username"], data["password"], data["name"], data["email"], data["mobile"])
        if err:
            messagebox.showerror("Register", err)
            return
        if register_user(data["username"], data["password"], data["name"], data["email"], data["mobile"]):
            messagebox.showinfo("Success", "Account created successfully!")
            show_login_screen()
    root.bind("<Return>", lambda _e: register())
    frame_button(card, "Register", register).pack(fill="x", padx=32, pady=(5, 10), ipady=8)
    frame_button(card, "Back to Login", show_login_screen, BG_INPUT, TEXT_MAIN).pack(fill="x", padx=32, ipady=8)
    frame_button(root, "Quit", root.destroy, DANGER).place(relx=1.0, rely=0.0, anchor="ne", x=-10, y=10)
def open_sos():
    def submit(data, pop):
        owner = user_by_username(data["username"])
        if not owner or owner.get("recovery_username") != current_recovery_name or owner.get("recovery_password_hash") != hash_password(data["password"]):
            messagebox.showerror("SOS Access", "Invalid recovery username or password.")
            return
        if owner["username"] == data["username"]:
            messagebox.showerror("SOS Access", "Self recovery is not allowed.")
            return
        global current_user
        current_user = {"id": owner["id"], "vault_user_id": owner["id"], "username": owner["username"], "full_name": "Recovery Access", "password_hash": owner["password_hash"], "verify_hash": owner["recovery_password_hash"], "role": "user", "access": "recovery"}
        pop.destroy()
        start_history(current_user, "Active")
        show_dashboard()
    current_recovery_name = simpledialog.askstring("SOS Access", "Recovery Username:", parent=root)
    if current_recovery_name:
        auth_popup("SOS Access", [("username", "Owner Username", False), ("password", "Recovery Password", True)], submit)
def copy_records(owner, nominee):
    copied = 0
    for cat, cfg in CATEGORY_CONFIG.items():
        fields = [f[0] for f in cfg["fields"]]
        rows = query(f"SELECT * FROM {cfg['table']} WHERE user_id=%s", (owner["id"],), fetch=True, dicts=True)
        for row in rows:
            done = query("SELECT transfer_id FROM transfer_tracking WHERE owner_id=%s AND nominee_id=%s AND category=%s AND source_record_id=%s", (owner["id"], nominee["id"], cat, row["id"]), fetch=True, one=True)
            if done:
                continue
            cols = ["user_id"] + fields + ["transferred_from", "source_record_id"]
            vals = [nominee["id"]] + [row.get(x, "") for x in fields] + [owner["username"], row["id"]]
            query(f"INSERT INTO {cfg['table']} ({','.join(cols)}) VALUES ({','.join(['%s'] * len(cols))})", vals, commit=True)
            query("INSERT INTO transfer_tracking (owner_id, nominee_id, category, source_record_id) VALUES (%s,%s,%s,%s)", (owner["id"], nominee["id"], cat, row["id"]), commit=True)
            copied += 1
    return copied
def open_nominee():
    def submit(data, pop):
        owner = user_by_username(data["owner"])
        nominee = user_by_username(data["nominee"])
        if not owner or not nominee:
            messagebox.showerror("Nominee", "Owner or nominee username not found.")
            return
        if owner["id"] == nominee["id"]:
            messagebox.showerror("Nominee", "Self nomination is not allowed.")
            return
        if owner.get("nominee_username") != data["nominee"] or owner.get("nominee_password_hash") != hash_password(data["password"]):
            messagebox.showerror("Nominee", "Nominee credentials are invalid.")
            return
        copied = copy_records(owner, nominee)
        messagebox.showinfo("Nominee", f"Transferred {copied} new records.")
        pop.destroy()
    auth_popup("Nominee", [("owner", "Owner Username", False), ("nominee", "Nominee Username", False), ("password", "Nominee Password", True)], submit)
def show_login_screen():
    global current_user
    finish_history()
    current_user = None
    clear_window()
    root.configure(bg="#0f1220")
    outer = tk.Frame(root, bg="#0f1220")
    outer.pack(fill="both", expand=True)
    card = tk.Frame(outer, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1)
    card.place(relx=0.5, rely=0.5, anchor="center", width=450, height=540)
    tk.Label(card, text="🔐", font=("Segoe UI Emoji", 34), bg=BG_CARD, fg=ACCENT).pack(pady=(20, 10))
    tk.Label(card, text="CredVault Login", font=("Segoe UI", 22, "bold"), bg=BG_CARD, fg=TEXT_MAIN).pack()
    tk.Label(card, text="Login to continue", bg=BG_CARD, fg=TEXT_MUTED).pack(pady=(0, 20))
    rows = []
    for label in ["Username:", "Password:"]:
        row = tk.Frame(card, bg=BG_CARD)
        row.pack(fill="x", padx=32, pady=(0, 10))
        tk.Label(row, text=label, font=("Segoe UI", 10, "bold"), bg=BG_CARD, fg=TEXT_MAIN).pack(anchor="w", pady=(0, 2))
        rows.append(row)
    username_entry = create_entry(rows[0], width=28)
    password_entry = create_entry(rows[1], show="*", width=28)
    username_entry.pack(fill="x", ipady=9)
    password_entry.pack(fill="x", ipady=9)
    def login():
        global current_user
        uname = username_entry.get().strip()
        pwd = password_entry.get().strip()
        if uname == "admin" and pwd == "root":
            current_user = {"id": 0, "vault_user_id": 0, "username": "admin", "full_name": "Administrator", "role": "admin", "access": "admin"}
            show_admin_dashboard()
            return
        user = verify_login(uname, pwd)
        if user:
            current_user = user
            start_history(user)
            show_dashboard()
        else:
            messagebox.showerror("Login Failed", "Invalid username or password.")
    root.bind("<Return>", lambda _e: login())
    row = tk.Frame(card, bg=BG_CARD)
    row.pack(fill="x", padx=32, pady=8)
    frame_button(row, "Sign In", login).pack(side="left", fill="x", expand=True, ipady=8, padx=(0, 4))
    frame_button(row, "SOS Access", open_sos, "#7f1d1d").pack(side="left", fill="x", expand=True, ipady=8, padx=4)
    frame_button(row, "Nominee", open_nominee, SUCCESS).pack(side="left", fill="x", expand=True, ipady=8, padx=(4, 0))
    frame_button(card, "Create Account", show_register_screen, BG_INPUT, TEXT_MAIN).pack(fill="x", padx=32, pady=5, ipady=8)
    frame_button(root, "Quit", root.destroy, DANGER).place(relx=1.0, rely=0.0, anchor="ne", x=-10, y=10)
def make_scroll_area(parent, bg):
    holder = tk.Frame(parent, bg=bg)
    holder.pack(fill="both", expand=True, padx=24, pady=(0, 20))
    frame = tk.Frame(holder, bg=bg)
    frame.pack(fill="both", expand=True)
    scroll_state[frame] = {"offset": 0, "items": [], "renderer": None, "page": 12}
    frame.bind("<MouseWheel>", lambda e, f=frame: scroll_area(f, -1 if e.delta > 0 else 1))
    frame.bind("<Button-4>", lambda e, f=frame: scroll_area(f, -1))
    frame.bind("<Button-5>", lambda e, f=frame: scroll_area(f, 1))
    return frame
def scroll_area(frame, direction):
    state = scroll_state.get(frame)
    if not state:
        return
    state["offset"] = max(0, min(max(0, len(state["items"]) - state["page"]), state["offset"] + direction))
    if state.get("renderer"):
        state["renderer"]()
def fetch_admin_data():
    return query("SELECT u.id,u.username,COALESCE(MIN(i.name),'N/A') name,COALESCE(MIN(i.email),'N/A') email,COALESCE(MIN(i.mobile),'N/A') mobile,COALESCE(MAX(lh.login_time),'') last_login,COALESCE(MAX(lh.logout_time),'') last_logout,CASE WHEN SUM(lh.status='Active') > 0 THEN 'Active' ELSE 'Logged Out' END status,u.created_at FROM users u LEFT JOIN identities i ON u.id=i.user_id LEFT JOIN login_history lh ON lh.user_id=u.id WHERE u.username <> 'admin' GROUP BY u.id,u.username,u.created_at ORDER BY u.id", fetch=True, dicts=True)
def render_table(parent, headers, rows, keys, widths):
    for w in parent.winfo_children():
        w.destroy()
    head = tk.Frame(parent, bg=BG_BORDER, highlightbackground=ACCENT, highlightthickness=1)
    head.pack(fill="x")
    for col, text in enumerate(headers):
        tk.Label(head, text=text, width=widths[col], bg=BG_BORDER, fg=TEXT_MAIN, font=("Segoe UI", 9, "bold"), padx=6, pady=10, anchor="w").grid(row=0, column=col, sticky="ew")
    for i, row in enumerate(rows):
        bg = BG_CARD if i % 2 == 0 else ROW_ALT
        line = tk.Frame(parent, bg=bg, highlightbackground=BG_BORDER, highlightthickness=1)
        line.pack(fill="x", pady=(4, 0))
        for col, key in enumerate(keys):
            tk.Label(line, text=str(row.get(key) or "N/A"), width=widths[col], bg=bg, fg=TEXT_MAIN, font=("Segoe UI", 9), padx=6, pady=9, anchor="w").grid(row=0, column=col, sticky="ew")
def show_admin_dashboard():
    clear_window()
    root.configure(bg=BG_MAIN)
    header = tk.Frame(root, bg=BG_SIDEBAR, height=90)
    header.pack(fill="x")
    header.pack_propagate(False)
    tk.Label(header, text="🛡 Admin Dashboard - User Identities", font=("Segoe UI", 22, "bold"), bg=BG_SIDEBAR, fg=TEXT_MAIN).pack(side="left", padx=24, pady=20)
    frame_button(header, "Secure Logout", logout, DANGER).pack(side="right", padx=24, pady=24, ipadx=10, ipady=5)
    area = tk.Frame(root, bg=BG_MAIN, padx=24, pady=24)
    area.pack(fill="both", expand=True)
    tk.Label(area, text="Registered Users Platform Overview", font=("Segoe UI", 14, "bold"), bg=BG_MAIN, fg=TEXT_MUTED).pack(anchor="w", pady=(0, 15))
    table = make_scroll_area(area, BG_MAIN)
    headers = ["User ID", "Username", "Full Name", "Email", "Mobile", "Last Login", "Last Logout", "Current Status", "Registered Date"]
    keys = ["id", "username", "name", "email", "mobile", "last_login", "last_logout", "status", "created_at"]
    render_table(table, headers, fetch_admin_data(), keys, [8, 16, 20, 28, 14, 20, 20, 14, 20])
def show_dashboard():
    global search_var, sort_var, sidebar_buttons
    clear_window()
    root.configure(bg=BG_MAIN)
    sidebar = tk.Frame(root, bg=BG_SIDEBAR, width=260)
    sidebar.pack(side="left", fill="y")
    sidebar.pack_propagate(False)
    main = tk.Frame(root, bg=BG_MAIN)
    main.pack(side="right", fill="both", expand=True)
    sidebar_buttons = {}
    search_var = tk.StringVar()
    sort_var = tk.StringVar(value="Name (A-Z)")
    build_sidebar(sidebar)
    build_main_area(main)
    root.bind("<Control-s>", lambda e: open_form_popup("Edit", selected_record_id) if selected_record_id and owner_password_ok() else open_form_popup("Add"))
    root.bind("<Delete>", lambda e: confirm_delete(selected_record_id) if selected_record_id else None)
    load_category(current_category)
def build_sidebar(sidebar):
    header = tk.Frame(sidebar, bg=ACCENT, height=130)
    header.pack(fill="x")
    header.pack_propagate(False)
    tk.Label(header, text="👤", font=("Segoe UI Emoji", 24), bg=ACCENT, fg="white").pack(pady=(16, 2))
    tk.Label(header, text="CredVault", font=("Segoe UI", 15, "bold"), bg=ACCENT, fg="white").pack()
    tk.Label(header, text="Password Manager", font=("Segoe UI", 9), bg=ACCENT, fg="#e9e5ff").pack()
    wrap = tk.Frame(sidebar, bg=BG_SIDEBAR)
    wrap.pack(fill="x", padx=16, pady=(18, 10))
    tk.Label(wrap, text="Search Vault", font=("Segoe UI", 8, "bold"), bg=BG_SIDEBAR, fg=TEXT_DIM).pack(anchor="w", pady=(0, 6))
    ent = create_entry(wrap, width=28)
    ent.configure(textvariable=search_var)
    ent.pack(fill="x", ipady=8)
    ent.bind("<KeyRelease>", lambda e: render_records())
    tk.Label(sidebar, text="CATEGORIES", font=("Segoe UI", 8, "bold"), bg=BG_SIDEBAR, fg=TEXT_DIM).pack(anchor="w", padx=18, pady=(12, 6))
    for cat, cfg in CATEGORY_CONFIG.items():
        btn = tk.Button(sidebar, text=f"  {cfg['icon']}  {cfg['title']}", font=("Segoe UI", 11, "bold"), bg=BG_SIDEBAR, fg=TEXT_MUTED, relief="flat", anchor="w", activebackground=BG_MAIN, activeforeground=TEXT_MAIN, command=lambda c=cat: load_category(c))
        btn.pack(fill="x", padx=12, pady=5, ipady=8)
        sidebar_buttons[cat] = btn
    footer = tk.Frame(sidebar, bg=BG_SIDEBAR)
    footer.pack(side="bottom", fill="x", padx=14, pady=16)
    frame_button(footer, "⚙ Settings", open_settings, BG_INPUT, TEXT_MAIN).pack(fill="x", pady=(0, 8), ipady=5)
    frame_button(footer, "🔒", logout, DANGER).pack(anchor="w", pady=(0, 10))
    tk.Label(footer, text="Simple, secure, organized.", bg=BG_SIDEBAR, fg=TEXT_DIM, font=("Segoe UI", 9)).pack(anchor="w")
def build_main_area(main):
    global header_title, header_subtitle, add_button, content_frame, action_toolbar
    top = tk.Frame(main, bg=BG_MAIN, padx=28, pady=22)
    top.pack(fill="x")
    left = tk.Frame(top, bg=BG_MAIN)
    left.pack(side="left", fill="y")
    header_title = tk.Label(left, text="", font=("Segoe UI", 24, "bold"), bg=BG_MAIN, fg=TEXT_MAIN)
    header_title.pack(anchor="w")
    header_subtitle = tk.Label(left, text="", font=("Segoe UI", 10), bg=BG_MAIN, fg=TEXT_MUTED)
    header_subtitle.pack(anchor="w", pady=(2, 0))
    add_button = frame_button(top, "＋ Add Item", lambda: open_form_popup("Add"))
    add_button.pack(side="right", padx=2, pady=4, ipady=8, ipadx=10)
    bar = tk.Frame(main, bg=BG_INPUT, padx=20, height=48, highlightthickness=1, highlightbackground=BG_BORDER)
    bar.pack(fill="x", padx=24, pady=(0, 10))
    bar.pack_propagate(False)
    tk.Label(bar, text="📁 File Manager — Sort by:", font=("Segoe UI", 9, "bold"), bg=BG_INPUT, fg=TEXT_MUTED).pack(side="left", padx=(0, 8))
    tk.OptionMenu(bar, sort_var, "Name (A-Z)", "Name (Z-A)", "Newest First", "Oldest First", "ID Number", command=lambda v: render_records()).pack(side="left")
    action_toolbar = tk.Frame(bar, bg=BG_INPUT)
    action_toolbar.pack(side="right", fill="y")
    content_frame = make_scroll_area(main, BG_MAIN)
    update_toolbar()
def update_toolbar():
    for w in action_toolbar.winfo_children():
        w.destroy()
    active = selected_record_id is not None
    state = "normal" if active else "disabled"
    tk.Label(action_toolbar, text="Selected Actions: ", font=("Segoe UI", 9), bg=BG_INPUT, fg=TEXT_MUTED).pack(side="left", padx=(0, 6))
    tk.Button(action_toolbar, text="👁 View", command=lambda: open_detail_popup(selected_record_id) if active and owner_password_ok() else None, bg=ACCENT, fg="white", relief="flat", font=("Segoe UI", 9, "bold"), state=state).pack(side="left", padx=4, ipadx=8, ipady=3)
    tk.Button(action_toolbar, text="✏ Edit", command=lambda: open_form_popup("Edit", selected_record_id) if active and owner_password_ok() else None, bg=BG_CARD, fg=TEXT_MAIN, relief="flat", font=("Segoe UI", 9, "bold"), state=state).pack(side="left", padx=4, ipadx=8, ipady=3)
    tk.Button(action_toolbar, text="🗑 Delete", command=lambda: confirm_delete(selected_record_id) if active else None, bg=DANGER, fg="white", relief="flat", font=("Segoe UI", 9, "bold"), state=state).pack(side="left", padx=4, ipadx=8, ipady=3)
    tk.Button(action_toolbar, text="❌ Deselect", command=clear_selection, bg=BG_INPUT, fg=TEXT_MUTED, relief="flat", font=("Segoe UI", 9), state=state).pack(side="left", padx=(8, 0), ipadx=6, ipady=3)
def load_category(cat):
    global current_category, selected_record_id
    current_category = cat
    selected_record_id = None
    header_title.configure(text=CATEGORY_CONFIG[cat]["title"])
    header_subtitle.configure(text=f"{category_count(cat)} saved items")
    for key, btn in sidebar_buttons.items():
        btn.configure(bg=BG_INPUT if key == cat else BG_SIDEBAR, fg=TEXT_MAIN if key == cat else TEXT_MUTED)
    update_toolbar()
    render_records()
def category_count(cat):
    row = query(f"SELECT COUNT(*) FROM {CATEGORY_CONFIG[cat]['table']} WHERE user_id=%s", (current_user_id(),), fetch=True, one=True)
    return int(row[0] if row else 0)
def normalize(cat, row):
    data = dict(row or {})
    for key, label, kind, req, val in CATEGORY_CONFIG[cat]["fields"]:
        data[key] = decode_text(data.get(key)) if kind == "secret" else data.get(key) or ""
    return data
def records(cat):
    rows = query(f"SELECT * FROM {CATEGORY_CONFIG[cat]['table']} WHERE user_id=%s", (current_user_id(),), fetch=True, dicts=True)
    out = [normalize(cat, row) for row in rows]
    q = search_var.get().strip().lower() if search_var else ""
    if q:
        keys = [f[0] for f in CATEGORY_CONFIG[cat]["fields"] if f[2] != "secret"]
        out = [x for x in out if q in " ".join(str(x.get(k, "")) for k in keys).lower()]
    title = CATEGORY_CONFIG[cat]["summary"][0]
    choice = sort_var.get() if sort_var else "Name (A-Z)"
    reverse = choice in ("Name (Z-A)", "Newest First")
    sort_key = (lambda x: int(x.get("id", 0))) if choice in ("Newest First", "Oldest First", "ID Number") else (lambda x: str(x.get(title, "")).lower())
    out.sort(key=sort_key, reverse=reverse)
    return out
def mask(value):
    return "•" * len(value.strip()) if value else "-"
def preview(cat, row):
    if cat == "cards" and row.get("number"):
        return mask(row.get("number"))
    vals = [row.get(k) for k in CATEGORY_CONFIG[cat]["summary"] if row.get(k)]
    return vals[0] if len(vals) == 1 else vals[1] if vals else "No details yet"
def render_records():
    global card_widgets_map
    card_widgets_map = {}
    data = records(current_category)
    state = scroll_state[content_frame]
    state.update({"items": data, "renderer": render_records, "page": 12})
    state["offset"] = min(state["offset"], max(0, len(data) - state["page"]))
    for w in content_frame.winfo_children():
        w.destroy()
    if not data:
        empty = tk.Frame(content_frame, bg=BG_CARD, highlightthickness=1, highlightbackground=BG_BORDER)
        empty.pack(fill="both", expand=True, padx=12, pady=12)
        tk.Label(empty, text="No items found", font=("Segoe UI", 16, "bold"), bg=BG_CARD, fg=TEXT_MAIN).pack(pady=(42, 6))
        tk.Label(empty, text="Add a record or try a different search term.", font=("Segoe UI", 10), bg=BG_CARD, fg=TEXT_MUTED).pack(pady=(0, 42))
        return
    content_frame.grid_columnconfigure(0, weight=1)
    content_frame.grid_columnconfigure(1, weight=1)
    for index, row in enumerate(data[state["offset"]:state["offset"] + state["page"]]):
        render_card(row, index // 2, index % 2)
def render_card(row, rnum, col):
    cfg = CATEGORY_CONFIG[current_category]
    rid = row["id"]
    card = tk.Frame(content_frame, bg=BG_CARD, highlightthickness=1, highlightbackground=BG_BORDER, cursor="hand2")
    card.grid(row=rnum, column=col, sticky="nsew", padx=12, pady=12)
    accent = tk.Frame(card, bg=BG_BORDER, width=5)
    accent.pack(side="left", fill="y")
    body = tk.Frame(card, bg=BG_CARD, padx=18, pady=16)
    body.pack(side="left", fill="both", expand=True)
    icon = tk.Frame(body, bg="#262247", width=46, height=46)
    icon.grid(row=0, column=0, rowspan=3, sticky="w")
    icon.pack_propagate(False)
    tk.Label(icon, text=cfg["icon"], font=("Segoe UI Emoji", 18), bg="#262247", fg="#c7baff").pack(expand=True)
    text = tk.Frame(body, bg=BG_CARD)
    text.grid(row=0, column=1, sticky="ew", padx=(14, 0))
    tk.Label(text, text=row.get(cfg["summary"][0]) or "Untitled", font=("Segoe UI", 13, "bold"), bg=BG_CARD, fg=TEXT_MAIN).pack(anchor="w")
    tk.Label(text, text=preview(current_category, row), font=("Segoe UI", 10), bg=BG_CARD, fg=TEXT_MUTED).pack(anchor="w", pady=(2, 0))
    if row.get("transferred_from"):
        tk.Label(text, text=f"FROM {row['transferred_from']}", font=("Segoe UI", 8, "bold"), bg=BG_CARD, fg=SUCCESS).pack(anchor="w", pady=(3, 0))
    tk.Label(body, text=f"ID {rid} • Click to select", bg=BG_CARD, fg=TEXT_DIM, font=("Segoe UI", 8, "bold")).grid(row=2, column=1, sticky="w", padx=(14, 0), pady=(14, 0))
    card_widgets_map[rid] = {"frame": card, "accent": accent}
    for item in [card, body, icon, text]:
        item.bind("<Button-1>", lambda e, x=rid: select_card(x))
        item.bind("<Enter>", lambda e, c=card: c.configure(bg=SELECTION_BG))
        item.bind("<Leave>", lambda e, c=card: c.configure(bg=BG_CARD))
    highlight_selected()
def select_card(rid):
    global selected_record_id
    selected_record_id = rid
    update_toolbar()
    highlight_selected()
def clear_selection():
    global selected_record_id
    selected_record_id = None
    update_toolbar()
    highlight_selected()
def highlight_selected():
    for rid, info in card_widgets_map.items():
        chosen = rid == selected_record_id
        info["frame"].configure(highlightbackground=ACCENT if chosen else BG_BORDER, highlightthickness=2 if chosen else 1)
        info["accent"].configure(bg=ACCENT if chosen else BG_BORDER)
def get_record(cat, rid):
    row = query(f"SELECT * FROM {CATEGORY_CONFIG[cat]['table']} WHERE id=%s AND user_id=%s", (rid, current_user_id()), fetch=True, one=True, dicts=True)
    return normalize(cat, row) if row else None
def readonly_row(parent, field, value):
    row = tk.Frame(parent, bg=BG_CARD)
    row.pack(fill="x", pady=(0, 10))
    tk.Label(row, text=field["label"].upper(), font=("Segoe UI", 8, "bold"), bg=BG_CARD, fg=TEXT_MUTED).pack(anchor="w", pady=(0, 4))
    if is_multiline(field):
        box = create_text(row, value or "-", 4)
        box.configure(state="disabled")
        box.pack(fill="x")
        return
    vr = tk.Frame(row, bg=BG_CARD)
    vr.pack(fill="x")
    vr.grid_columnconfigure(1, weight=1)
    ent = create_entry(vr, mask(value) if is_secret(field) else value or "-", readonly=True)
    ent.grid(row=0, column=1, sticky="ew", ipady=7)
    if is_secret(field):
        state = {"shown": False}
        def toggle():
            if not verify_before_secret(True):
                return
            state["shown"] = not state["shown"]
            ent.configure(state="normal")
            ent.delete(0, "end")
            ent.insert(0, value if state["shown"] else mask(value))
            ent.configure(state="readonly")
            btn.configure(text="👁 Hide" if state["shown"] else "👁 View")
        btn = tk.Button(vr, text="👁 View", command=toggle, bg=BG_INPUT, fg=TEXT_MAIN, relief="flat", font=("Segoe UI", 9, "bold"))
        btn.grid(row=0, column=0, padx=(0, 8), ipadx=8, ipady=4)
        tk.Button(vr, text="Copy", command=lambda v=value: copy_clip(v) if verify_before_secret(True) else None, bg=BG_CARD, fg=TEXT_MAIN, relief="flat", font=("Segoe UI", 9, "bold")).grid(row=0, column=2, padx=(8, 0), ipadx=8, ipady=4)
def copy_clip(value):
    root.clipboard_clear()
    root.clipboard_append(value)
    root.update()
    messagebox.showinfo("CredVault", "Copied to clipboard.")
def open_detail_popup(rid):
    rec = get_record(current_category, rid)
    if not rec:
        messagebox.showerror("CredVault", "Record not found.")
        return
    cfg = CATEGORY_CONFIG[current_category]
    pop, close = popup_base(cfg["title"])
    head = tk.Frame(pop, bg=BG_CARD, padx=26, pady=24)
    head.pack(fill="x")
    tk.Label(head, text=rec.get(cfg["summary"][0]) or cfg["title"], font=("Segoe UI", 20, "bold"), bg=BG_CARD, fg=TEXT_MAIN).pack(anchor="w")
    tk.Label(head, text=f"Record ID {rec['id']}", font=("Segoe UI", 10), bg=BG_CARD, fg=TEXT_MUTED).pack(anchor="w", pady=(3, 0))
    tk.Frame(pop, bg=BG_BORDER, height=1).pack(fill="x")
    area = tk.Frame(pop, bg=BG_CARD, padx=26, pady=14)
    area.pack(fill="both", expand=True)
    fmap = field_map(cfg)
    for title, keys in cfg["sections"]:
        tk.Label(area, text=title.upper(), font=("Segoe UI", 8, "bold"), bg=BG_CARD, fg=TEXT_DIM).pack(anchor="w", pady=(0, 10))
        for key in keys:
            readonly_row(area, fmap[key], rec.get(key, ""))
    bottom = tk.Frame(pop, bg=BG_CARD, padx=24, pady=18)
    bottom.pack(fill="x", side="bottom")
    frame_button(bottom, "Close", close, BG_INPUT, TEXT_MAIN).pack(side="left", ipadx=12, ipady=6, padx=(0, 8))
    frame_button(bottom, "Edit", lambda: (pop.destroy(), open_form_popup("Edit", rid)) if owner_password_ok() else None).pack(side="left", ipadx=12, ipady=6)
    frame_button(bottom, "Delete", lambda: confirm_delete(rid, pop), DANGER).pack(side="right", ipadx=12, ipady=6)
def field_widget(parent, field, value=""):
    tk.Label(parent, text=field["label"].upper(), font=("Segoe UI", 8, "bold"), bg=BG_CARD, fg=TEXT_MUTED).pack(anchor="w", pady=(12, 4))
    if is_multiline(field):
        txt = create_text(parent, value)
        txt.pack(fill="x", ipady=6)
        return txt
    row = tk.Frame(parent, bg=BG_CARD)
    row.pack(fill="x")
    row.grid_columnconfigure(1, weight=1)
    ent = create_entry(row, value, "*" if is_secret(field) else "", width=1)
    ent.grid(row=0, column=1, sticky="ew", ipady=8)
    if is_secret(field):
        shown = {"value": False}
        def toggle():
            if not verify_before_secret(True):
                return
            shown["value"] = not shown["value"]
            ent.configure(show="" if shown["value"] else "*")
            btn.configure(text="👁 Hide" if shown["value"] else "👁 View")
        btn = tk.Button(row, text="👁 View", command=toggle, bg=BG_INPUT, fg=TEXT_MAIN, relief="flat", font=("Segoe UI", 9, "bold"))
        btn.grid(row=0, column=0, padx=(0, 8), ipadx=8, ipady=4)
        if field["key"] in ("password", "net_banking_password"):
            tk.Button(row, text="🔑", command=lambda: (ent.delete(0, tk.END), ent.insert(0, pass_gen())), bg=BG_INPUT, fg=TEXT_MAIN, relief="flat", font=("Segoe UI", 9, "bold")).grid(row=0, column=2, padx=(8, 0), ipadx=8, ipady=4)
            attach_strength(ent, parent)
    return ent
def open_form_popup(mode, rid=None):
    if mode == "Edit" and not owner_password_ok():
        return
    cfg = CATEGORY_CONFIG[current_category]
    rec = get_record(current_category, rid) if rid else {}
    pop, close = popup_base(f"{mode} {cfg['singular']}")
    head = tk.Frame(pop, bg=BG_CARD, padx=26, pady=22)
    head.pack(fill="x")
    tk.Label(head, text=f"{mode} {cfg['title']}", font=("Segoe UI", 20, "bold"), bg=BG_CARD, fg=TEXT_MAIN).pack(anchor="w")
    tk.Label(head, text="Use the form below to store secure information.", font=("Segoe UI", 10), bg=BG_CARD, fg=TEXT_MUTED).pack(anchor="w", pady=(4, 0))
    tk.Frame(pop, bg=BG_BORDER, height=1).pack(fill="x")
    area = tk.Frame(pop, bg=BG_CARD, padx=26, pady=20)
    area.pack(fill="both", expand=True)
    widgets = {}
    fmap = field_map(cfg)
    for title, keys in cfg["sections"]:
        section = tk.Frame(area, bg=BG_CARD)
        section.pack(fill="x", pady=(0, 12))
        tk.Label(section, text=title.upper(), font=("Segoe UI", 8, "bold"), bg=BG_CARD, fg=TEXT_DIM).pack(anchor="w", pady=(0, 8))
        for key in keys:
            widgets[key] = field_widget(section, fmap[key], rec.get(key, "") if rec else "")
    def save():
        vals = {}
        for key, field in fmap.items():
            widget = widgets[key]
            vals[key] = widget.get("1.0", "end").strip() if is_multiline(field) else widget.get().strip()
        err = validate_payload(cfg, vals)
        if err:
            messagebox.showerror("CredVault", err)
            return
        payload = [encode_text(vals[k]) if fmap[k]["kind"] == "secret" else vals[k] for k in fmap]
        try:
            table = cfg["table"]
            if mode == "Add":
                cols = ["user_id"] + list(fmap)
                query(f"INSERT INTO {table} ({','.join(cols)}) VALUES ({','.join(['%s'] * len(cols))})", [current_user_id()] + payload, commit=True)
            else:
                assigns = ",".join(f"{k}=%s" for k in fmap)
                query(f"UPDATE {table} SET {assigns} WHERE id=%s AND user_id=%s", payload + [rid, current_user_id()], commit=True)
            pop.destroy()
            root.deiconify()
            render_records()
            header_subtitle.configure(text=f"{category_count(current_category)} saved items")
        except Exception as exc:
            messagebox.showerror("CredVault", f"Could not save record: {exc}")
    pop.bind("<Return>", lambda e: save())
    pop.bind("<Control-s>", lambda e: save())
    bottom = tk.Frame(pop, bg=BG_CARD, padx=24, pady=18)
    bottom.pack(fill="x", side="bottom")
    frame_button(bottom, "Cancel", close, BG_INPUT, TEXT_MAIN).pack(side="left", ipadx=12, ipady=6)
    right = tk.Frame(bottom, bg=BG_CARD)
    right.pack(side="right")
    frame_button(right, "Save Item", save).pack(side="right", ipadx=12, ipady=6)
    if mode == "Edit":
        frame_button(right, "Delete", lambda: confirm_delete(rid, pop), DANGER).pack(side="right", ipadx=12, ipady=6, padx=(0, 12))
def confirm_delete(rid, pop=None):
    if rid and messagebox.askyesno("CredVault", "Delete this item?"):
        query(f"DELETE FROM {CATEGORY_CONFIG[current_category]['table']} WHERE id=%s AND user_id=%s", (rid, current_user_id()), commit=True)
        if pop:
            pop.destroy()
            root.deiconify()
        load_category(current_category)
def open_settings():
    if not owner_password_ok():
        return
    pop, close = popup_base("Account Settings")
    box = tk.Frame(pop, bg=BG_CARD, padx=32, pady=24)
    box.pack(fill="both", expand=True)
    tk.Label(box, text="Account Settings", font=("Segoe UI", 22, "bold"), bg=BG_CARD, fg=TEXT_MAIN).pack(anchor="w", pady=(0, 12))
    labels = [("recovery_username", "Recovery Username", False), ("recovery_password", "Recovery Password", True), ("nominee_username", "Nominee Username", False), ("nominee_password", "Nominee Password", True)]
    entries = {}
    for key, label, secret in labels:
        tk.Label(box, text=label.upper(), bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(10, 4))
        entries[key] = create_entry(box, show="*" if secret else "")
        entries[key].pack(fill="x", ipady=8)
        if secret:
            attach_strength(entries[key], box)
    def save():
        data = {k: e.get().strip() for k, e in entries.items()}
        for role in ["recovery", "nominee"]:
            uname = data[f"{role}_username"]
            pwd = data[f"{role}_password"]
            if not uname or not pwd:
                messagebox.showerror("Settings", "All settings fields are required.")
                return
            if uname == current_user["username"]:
                messagebox.showerror("Settings", "Self recovery or self nomination is not allowed.")
                return
            if not user_by_username(uname):
                messagebox.showerror("Settings", f"{role.title()} username must already exist.")
                return
        query("UPDATE users SET recovery_username=%s,recovery_password_hash=%s,nominee_username=%s,nominee_password_hash=%s WHERE id=%s", (data["recovery_username"], hash_password(data["recovery_password"]), data["nominee_username"], hash_password(data["nominee_password"]), current_user["id"]), commit=True)
        messagebox.showinfo("Settings", "Recovery and nominee settings saved.")
        close()
    frame_button(box, "Save Settings", save, SUCCESS).pack(fill="x", pady=18, ipady=8)
    frame_button(box, "Cancel", close, BG_INPUT, TEXT_MAIN).pack(fill="x", ipady=8)
if __name__ == "__main__":
    try:
        setup_database()
    except Exception as exc:
        temp = tk.Tk()
        temp.withdraw()
        messagebox.showerror("Database Setup Error", f"CredVault could not prepare the database: {exc}")
        temp.destroy()
        raise
    root = tk.Tk()
    root.title("CredVault")
    root.attributes("-fullscreen", True)
    root.minsize(1100, 700)
    root.configure(bg=BG_MAIN)
    root.protocol("WM_DELETE_WINDOW", lambda: (finish_history(), root.destroy()))
    show_login_screen()
    root.mainloop()
