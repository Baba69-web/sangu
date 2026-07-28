import base64
import hashlib
import re
import tkinter as tk
from tkinter import messagebox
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
SELECTION_BG = "#1e2433"
ROW_ALT = "#101722"

CATEGORY_CONFIG = {
    "logins": {
        "title": "Logins",
        "singular": "Login",
        "icon": "🔑",
        "table": "logins",
        "summary": ["name", "username", "uri"],
        "fields": [
            {
                "key": "name",
                "label": "Name",
                "kind": "text",
                "required": True,
                "validator": "name",
            },
            {
                "key": "username",
                "label": "Username",
                "kind": "text",
                "required": True,
                "validator": "username",
            },
            {
                "key": "password",
                "label": "Password",
                "kind": "secret",
                "store": "encoded",
                "required": True,
            },
            {"key": "uri", "label": "Website URL", "kind": "text", "validator": "url"},
            {"key": "notes", "label": "Notes", "kind": "multiline"},
        ],
        "sections": [
            ("Login Details", ["name", "username", "password", "uri", "notes"])
        ],
    },
    "cards": {
        "title": "Cards",
        "singular": "Card",
        "icon": "💳",
        "table": "cards",
        "summary": ["card_name", "holder", "number"],
        "fields": [
            {
                "key": "card_name",
                "label": "Card Name",
                "kind": "text",
                "required": True,
            },
            {
                "key": "holder",
                "label": "Cardholder Name",
                "kind": "text",
                "required": True,
                "validator": "name",
            },
            {
                "key": "number",
                "label": "Card Number",
                "kind": "secret",
                "store": "encoded",
                "required": True,
                "validator": "card",
            },
            {
                "key": "expiry",
                "label": "Expiry (MM/YY)",
                "kind": "text",
                "required": True,
                "validator": "expiry",
            },
            {
                "key": "cvv",
                "label": "CVV",
                "kind": "secret",
                "store": "encoded",
                "required": True,
                "validator": "cvv",
            },
            {"key": "notes", "label": "Notes", "kind": "multiline"},
        ],
        "sections": [
            (
                "Card Details",
                ["card_name", "holder", "number", "expiry", "cvv", "notes"],
            )
        ],
    },
    "identities": {
        "title": "Identities",
        "singular": "Identity",
        "icon": "🎫",
        "table": "identities",
        "summary": ["name", "email", "mobile"],
        "fields": [
            {
                "key": "name",
                "label": "Full Name",
                "kind": "text",
                "required": True,
                "validator": "name",
            },
            {
                "key": "email",
                "label": "Email",
                "kind": "text",
                "required": True,
                "validator": "email",
            },
            {
                "key": "mobile",
                "label": "Mobile Number",
                "kind": "text",
                "required": True,
                "validator": "mobile",
            },
            {"key": "passport_number", "label": "Passport Number", "kind": "text"},
            {"key": "voter_id", "label": "Voter ID", "kind": "text"},
            {"key": "driving_license", "label": "Driving Licence", "kind": "text"},
            {
                "key": "aadhar",
                "label": "Aadhaar Number",
                "kind": "secret",
                "store": "encoded",
                "validator": "aadhaar",
            },
            {
                "key": "pan",
                "label": "PAN Number",
                "kind": "secret",
                "store": "encoded",
                "validator": "pan",
            },
            {"key": "address", "label": "Address", "kind": "multiline"},
            {"key": "bank_name", "label": "Bank Name", "kind": "text"},
            {
                "key": "account_number",
                "label": "Bank Account Number",
                "kind": "secret",
                "store": "encoded",
                "validator": "digits",
            },
            {"key": "ifsc", "label": "IFSC Code", "kind": "text", "validator": "ifsc"},
            {"key": "account_type", "label": "Account Type", "kind": "text"},
            {
                "key": "net_banking_user_id",
                "label": "Net Banking User ID",
                "kind": "text",
            },
            {
                "key": "net_banking_password",
                "label": "Net Banking Password",
                "kind": "secret",
                "store": "encoded",
            },
            {"key": "linked_card", "label": "Linked Card (Optional)", "kind": "text"},
            {"key": "notes", "label": "Notes", "kind": "multiline"},
        ],
        "sections": [
            ("Personal Details", ["name", "email", "mobile"]),
            (
                "Documents",
                ["passport_number", "voter_id", "driving_license", "aadhar", "pan"],
            ),
            ("Address", ["address"]),
            (
                "Bank Details",
                [
                    "bank_name",
                    "account_number",
                    "ifsc",
                    "account_type",
                    "net_banking_user_id",
                    "net_banking_password",
                    "linked_card",
                ],
            ),
            ("Notes", ["notes"]),
        ],
    },
}

root = None
current_category = "logins"
current_user = None
current_history_id = None
sidebar_buttons = {}
search_var = sort_var = None
content_frame = header_title = header_subtitle = add_button = search_entry = (
    action_toolbar
) = None
selected_record_id = None
card_widgets_map = {}
scroll_state = {}


def encode_text(value):
    return base64.b64encode(value.encode("utf-8")).decode("utf-8") if value else ""


def decode_text(value):
    try:
        return base64.b64decode(value.encode("utf-8")).decode("utf-8") if value else ""
    except Exception:
        return ""


def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def get_db_connection(database=True):
    kwargs = {
        "host": DB_HOST,
        "user": DB_USER,
        "password": DB_PASSWORD,
        "use_pure": True,
    }
    if database:
        kwargs["database"] = DB_NAME
    return myl.connect(**kwargs)


def execute_db(
    query, params=(), fetch=False, one=False, dictionary=False, commit=False
):
    connection = cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=dictionary)
        cursor.execute(query, params)
        result = (
            cursor.fetchone()
            if one
            else cursor.fetchall() if fetch else cursor.lastrowid
        )
        if commit:
            connection.commit()
        return result
    except Exception as exc:
        if connection:
            connection.rollback()
        raise exc
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


def setup_database():
    connection = cursor = None
    try:
        connection = get_db_connection(False)
        cursor = connection.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
        connection.commit()
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()
    with open("schema.sql", "r", encoding="utf-8") as sql_file:
        script = sql_file.read()
    connection = cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        for statement in [
            part.strip()
            for part in script.split(chr(59))
            if part.strip()
            and not part.strip().upper().startswith("CREATE DATABASE")
            and not part.strip().upper().startswith("USE")
        ]:
            cursor.execute(statement)
        ensure_legacy_schema(connection)
        connection.commit()
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


def column_exists(cursor, table, column):
    cursor.execute(
        """SELECT COUNT(*)
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s AND COLUMN_NAME=%s""",
        (DB_NAME, table, column),
    )
    row = cursor.fetchone()
    return bool(row and row[0])


def ensure_column(cursor, table, column, definition):
    if not column_exists(cursor, table, column):
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def ensure_legacy_schema(connection):
    cursor = connection.cursor()
    try:
        legacy_columns = {
            "users": {
                "created_at": "TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP",
                "updated_at": "TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP",
            },
            "logins": {
                "user_id": "INT NULL",
                "name": "VARCHAR(120) NULL",
                "username": "VARCHAR(120) NULL",
                "password": "TEXT NULL",
                "uri": "VARCHAR(255) NULL",
                "notes": "TEXT NULL",
                "created_at": "TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP",
                "updated_at": "TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP",
            },
            "cards": {
                "user_id": "INT NULL",
                "card_name": "VARCHAR(120) NULL",
                "holder": "VARCHAR(120) NULL",
                "number": "TEXT NULL",
                "expiry": "VARCHAR(20) NULL",
                "cvv": "TEXT NULL",
                "notes": "TEXT NULL",
                "created_at": "TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP",
                "updated_at": "TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP",
            },
            "identities": {
                "user_id": "INT NULL",
                "name": "VARCHAR(120) NULL",
                "email": "VARCHAR(120) NULL",
                "mobile": "VARCHAR(30) NULL",
                "passport_number": "VARCHAR(60) NULL",
                "voter_id": "VARCHAR(60) NULL",
                "driving_license": "VARCHAR(60) NULL",
                "aadhar": "TEXT NULL",
                "pan": "TEXT NULL",
                "address": "TEXT NULL",
                "bank_name": "VARCHAR(120) NULL",
                "account_number": "TEXT NULL",
                "ifsc": "VARCHAR(40) NULL",
                "account_type": "VARCHAR(40) NULL",
                "net_banking_user_id": "VARCHAR(120) NULL",
                "net_banking_password": "TEXT NULL",
                "linked_card": "VARCHAR(120) NULL",
                "notes": "TEXT NULL",
                "created_at": "TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP",
                "updated_at": "TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP",
            },
            "login_history": {
                "user_id": "INT NULL",
                "username": "VARCHAR(100) NULL",
                "full_name": "VARCHAR(120) NULL",
                "login_time": "TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP",
                "logout_time": "TIMESTAMP NULL",
                "status": "VARCHAR(30) NOT NULL DEFAULT 'Active'",
                "created_at": "TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP",
                "updated_at": "TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP",
            },
        }
        for table, columns in legacy_columns.items():
            for column, definition in columns.items():
                ensure_column(cursor, table, column, definition)
        if column_exists(cursor, "identities", "phone"):
            cursor.execute(
                "UPDATE identities SET mobile=phone WHERE (mobile IS NULL OR mobile='') AND phone IS NOT NULL"
            )
    finally:
        cursor.close()


def pass_gen():
    l = [
        "a",
        "b",
        "c",
        "d",
        "e",
        "f",
        "g",
        "h",
        "i",
        "j",
        "k",
        "l",
        "m",
        "n",
        "o",
        "p",
        "q",
        "r",
        "s",
        "t",
        "u",
        "v",
        "w",
        "x",
        "y",
        "z",
        "A",
        "B",
        "C",
        "D",
        "E",
        "F",
        "G",
        "H",
        "I",
        "J",
        "K",
        "L",
        "M",
        "N",
        "O",
        "P",
        "Q",
        "R",
        "S",
        "T",
        "U",
        "V",
        "W",
        "X",
        "Y",
        "Z",
        "0",
        "1",
        "2",
        "3",
        "4",
        "5",
        "6",
        "7",
        "8",
        "9",
        "!",
        '"',
        "#",
        "$",
        "%",
        "&",
        "'",
        "(",
        ")",
        "*",
        "+",
        ",",
        "-",
        ".",
        "/",
        ":",
        chr(59),
        "<",
        "=",
        ">",
        "?",
        "@",
        "[",
        "\\",
        "]",
        "^",
        "_",
        "`",
        "{",
        "|",
        "}",
        "~",
    ]
    pas = ""
    while len(pas) != 8:
        pas = pas + r.choice(l)
    return pas


def clear_window():
    for widget in root.winfo_children():
        widget.destroy()


def is_secret(field):
    return field.get("kind") == "secret"


def is_multiline(field):
    return field.get("kind") == "multiline"


def current_user_id():
    return current_user.get("id") if isinstance(current_user, dict) else None


def create_entry(parent, *, value="", show="", readonly=False, width=None):
    entry = tk.Entry(
        parent,
        bg=BG_INPUT,
        fg=TEXT_MAIN,
        insertbackground=TEXT_MAIN,
        relief="flat",
        font=("Segoe UI", 10),
        highlightthickness=2,
        highlightbackground=ACCENT,
        highlightcolor=ACCENT,
        disabledforeground=TEXT_MAIN,
        readonlybackground=BG_INPUT,
        show=show,
    )
    if width is not None:
        entry.configure(width=width)
    if value is not None:
        entry.insert(0, value)
    if readonly:
        entry.configure(state="readonly")
    return entry


def create_text(parent, *, value="", height=4):
    text = tk.Text(
        parent,
        height=height,
        bg=BG_INPUT,
        fg=TEXT_MAIN,
        insertbackground=TEXT_MAIN,
        relief="flat",
        wrap="word",
        font=("Segoe UI", 10),
        highlightthickness=2,
        highlightbackground=ACCENT,
        highlightcolor=ACCENT,
    )
    if value:
        text.insert("1.0", value)
    return text


def validate_value(label, value, validator, required=False):
    if required and not value:
        return f"{label} is required."
    if not value:
        return None
    checks = {
        "name": (
            r"^[A-Za-z .']+$",
            f"{label} can contain only alphabets, spaces, dot, and apostrophe.",
        ),
        "username": (
            r"^\w+$",
            f"{label} can contain only letters, numbers, and underscore and no spaces.",
        ),
        "email": (
            r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$",
            "Enter a valid email address.",
        ),
        "mobile": (r"^\d{10}$", "Mobile number must be exactly 10 digits."),
        "aadhaar": (r"^\d{12}$", "Aadhaar number must be exactly 12 digits."),
        "pan": (r"^[A-Z]{5}\d{4}[A-Z]$", "PAN must use ABCDE1234F format."),
        "ifsc": (
            r"^[A-Z]{4}0[A-Z0-9]{6}$",
            "IFSC must be in a valid format, e.g. ABCD0123456.",
        ),
        "card": (
            r"^\d{13,19}$",
            "Card number must contain only digits and be 13 to 19 digits long.",
        ),
        "cvv": (r"^\d{3,4}$", "CVV must be 3 or 4 digits."),
        "expiry": (
            r"^(0[1-9]|1[0-2])/\d{2}$",
            "Expiry must be MM/YY with a valid month.",
        ),
        "url": (
            r"^(https?://)?([A-Za-z0-9-]+\.)+[A-Za-z]{2,}(/.*)?$",
            "Enter a valid website URL.",
        ),
        "digits": (r"^\d+$", f"{label} must contain digits only."),
    }
    pattern, error = checks.get(validator, (None, None))
    return None if not pattern or re.match(pattern, value) else error


def validate_payload(config, values):
    for field in config["fields"]:
        error = validate_value(
            field["label"],
            values.get(field["key"], ""),
            field.get("validator"),
            field.get("required", False),
        )
        if error:
            return error
    return None


def validate_registration(username, password, name, email, mobile):
    for label, value, validator, required in [
        ("Full Name", name, "name", True),
        ("Username", username, "username", True),
        ("Email", email, "email", True),
        ("Mobile", mobile, "mobile", True),
    ]:
        error = validate_value(label, value, validator, required)
        if error:
            return error
    if len(password) < 6:
        return "Account password must be at least 6 characters."
    if username.lower() == "admin":
        return "Username 'admin' is reserved."
    try:
        duplicate_user = execute_db(
            "SELECT id FROM users WHERE username=%s LIMIT 1",
            (username,),
            fetch=True,
            one=True,
            dictionary=True,
        )
        if duplicate_user:
            return "Username already exists."
        duplicate_identity = execute_db(
            "SELECT email, mobile FROM identities WHERE email=%s OR mobile=%s LIMIT 1",
            (email, mobile),
            fetch=True,
            one=True,
            dictionary=True,
        )
        if duplicate_identity:
            if duplicate_identity.get("email") == email:
                return "Email address already exists."
            return "Mobile number already exists."
    except Exception as exc:
        return f"Database check failed. Please restart the app once and try again. Details: {exc}"
    return None


def register_user(username, password, name, email, mobile):
    connection = cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            "INSERT INTO users (username, password_hash) VALUES (%s, %s)",
            (username, hash_password(password)),
        )
        user_id = cursor.lastrowid
        cursor.execute(
            "INSERT INTO identities (user_id, name, email, mobile) VALUES (%s, %s, %s, %s)",
            (user_id, name, email, mobile),
        )
        connection.commit()
        return True
    except Exception as exc:
        if connection:
            connection.rollback()
        messagebox.showerror("Register", f"Could not create account: {exc}")
        return False
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


def start_login_history(user, status):
    global current_history_id
    if user.get("role") == "admin":
        current_history_id = None
        return
    current_history_id = execute_db(
        "INSERT INTO login_history (user_id, username, full_name, status) VALUES (%s,%s,%s,%s)",
        (user["id"], user["username"], user.get("full_name", ""), status),
        commit=True,
    )


def finish_login_history():
    global current_history_id
    if current_history_id:
        execute_db(
            "UPDATE login_history SET logout_time=CURRENT_TIMESTAMP, status='Logged Out' WHERE history_id=%s",
            (current_history_id,),
            commit=True,
        )
        current_history_id = None


def verify_login(username, password):
    try:
        user = execute_db(
            "SELECT u.id, u.username, u.password_hash, COALESCE(MIN(i.name),'') full_name FROM users u LEFT JOIN identities i ON i.user_id=u.id WHERE u.username=%s GROUP BY u.id,u.username,u.password_hash",
            (username,),
            fetch=True,
            one=True,
            dictionary=True,
        )
    except Exception as exc:
        messagebox.showerror(
            "Database Error",
            f"Could not verify login. Please restart the app once and try again. Details: {exc}",
        )
        return None
    if user and user["password_hash"] == hash_password(password):
        return {
            "id": user["id"],
            "username": user["username"],
            "full_name": user["full_name"],
            "role": "user",
        }
    return None


def show_register_screen():
    clear_window()
    root.configure(bg="#0f1220")
    outer = tk.Frame(root, bg="#0f1220")
    outer.pack(fill="both", expand=True)
    card = tk.Frame(
        outer, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1
    )
    card.place(relx=0.5, rely=0.5, anchor="center", width=450, height=720)
    tk.Label(card, text="📝", font=("Segoe UI Emoji", 34), bg=BG_CARD, fg=ACCENT).pack(
        pady=(20, 10)
    )
    tk.Label(
        card,
        text="Create Account",
        font=("Segoe UI", 22, "bold"),
        bg=BG_CARD,
        fg=TEXT_MAIN,
    ).pack(pady=(0, 10))
    tk.Label(
        card,
        text="Fill out your primary identity details below.",
        font=("Segoe UI", 9),
        bg=BG_CARD,
        fg=TEXT_MUTED,
    ).pack(pady=(0, 20))
    entries = {}
    for key, label, show in [
        ("name", "Full Name:", ""),
        ("email", "Email Address:", ""),
        ("mobile", "Mobile Number:", ""),
        ("username", "Username:", ""),
        ("password", "Password:", "*"),
    ]:
        frame = tk.Frame(card, bg=BG_CARD)
        frame.pack(fill="x", padx=32, pady=(0, 8 if key != "password" else 15))
        tk.Label(
            frame, text=label, font=("Segoe UI", 10, "bold"), bg=BG_CARD, fg=TEXT_MAIN
        ).pack(anchor="w", pady=(0, 2))
        entries[key] = create_entry(frame, show=show, width=28)
        entries[key].pack(fill="x", ipady=7)

    def register():
        data = {k: v.get().strip() for k, v in entries.items()}
        error = validate_registration(
            data["username"],
            data["password"],
            data["name"],
            data["email"],
            data["mobile"],
        )
        if error:
            messagebox.showerror("Register", error)
            return
        if register_user(
            data["username"],
            data["password"],
            data["name"],
            data["email"],
            data["mobile"],
        ):
            messagebox.showinfo("Success", "Account created successfully!")
            show_login_screen()

    root.bind("<Return>", lambda _event: register())
    tk.Button(
        card,
        text="Register",
        command=register,
        bg=ACCENT,
        fg="white",
        relief="flat",
        font=("Segoe UI", 11, "bold"),
        activebackground=ACCENT_DARK,
        activeforeground="white",
    ).pack(fill="x", padx=32, pady=(5, 10), ipady=8)
    tk.Button(
        card,
        text="Back to Login",
        command=show_login_screen,
        bg=BG_INPUT,
        fg=TEXT_MAIN,
        relief="flat",
        font=("Segoe UI", 11, "bold"),
        activebackground=BG_BORDER,
        activeforeground=TEXT_MAIN,
    ).pack(fill="x", padx=32, ipady=8)
    tk.Button(
        root,
        text="Quit",
        command=root.destroy,
        bg="red",
        fg="white",
        relief="flat",
        font=("Segoe UI", 11, "bold"),
        activebackground=ACCENT_DARK,
        activeforeground="white",
    ).place(relx=1.0, rely=0.0, anchor="ne", x=-10, y=10)


def show_login_screen():
    global current_user
    finish_login_history()
    current_user = None
    clear_window()
    root.configure(bg="#0f1220")
    outer = tk.Frame(root, bg="#0f1220")
    outer.pack(fill="both", expand=True)
    card = tk.Frame(
        outer, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1
    )
    card.place(relx=0.5, rely=0.5, anchor="center", width=450, height=500)
    tk.Label(card, text="🔐", font=("Segoe UI Emoji", 34), bg=BG_CARD, fg=ACCENT).pack(
        pady=(20, 10)
    )
    tk.Label(
        card,
        text="CredVault Login",
        font=("Segoe UI", 22, "bold"),
        bg=BG_CARD,
        fg=TEXT_MAIN,
    ).pack()
    tk.Label(card, text="Login to continue", bg=BG_CARD, fg=TEXT_MUTED).pack(
        pady=(0, 20)
    )
    username_entry = password_entry = None
    frames = []
    for label in ["Username:", "Password:"]:
        frame = tk.Frame(card, bg=BG_CARD)
        frame.pack(
            fill="x", padx=32, pady=(0, 10 if label.startswith("Username") else 15)
        )
        frames.append(frame)
        tk.Label(
            frame, text=label, font=("Segoe UI", 10, "bold"), bg=BG_CARD, fg=TEXT_MAIN
        ).pack(anchor="w", pady=(0, 2))
    username_entry = create_entry(frames[0], width=28)
    username_entry.pack(fill="x", ipady=9)
    password_entry = create_entry(frames[1], show="*", width=28)
    password_entry.pack(fill="x", ipady=9)

    def login():
        global current_user
        uname = username_entry.get().strip()
        pwd = password_entry.get().strip()
        if uname == "admin" and pwd == "root":
            current_user = {
                "id": 0,
                "username": "admin",
                "full_name": "Administrator",
                "role": "admin",
            }
            show_admin_dashboard()
            return
        user = verify_login(uname, pwd)
        if user:
            current_user = user
            start_login_history(user, "Active")
            show_dashboard()
        else:
            messagebox.showerror("Login Failed", "Invalid username or password.")

    root.bind("<Return>", lambda _event: login())
    tk.Button(
        card,
        text="Sign In",
        command=login,
        bg=ACCENT,
        fg="white",
        relief="flat",
        font=("Segoe UI", 11, "bold"),
        activebackground=ACCENT_DARK,
        activeforeground="white",
    ).pack(fill="x", padx=32, pady=10, ipady=8)
    tk.Button(
        card,
        text="Create Account",
        command=show_register_screen,
        bg=BG_INPUT,
        fg=TEXT_MAIN,
        relief="flat",
        font=("Segoe UI", 11, "bold"),
        activebackground=BG_BORDER,
        activeforeground=TEXT_MAIN,
    ).pack(fill="x", padx=32, pady=5, ipady=8)
    tk.Button(
        root,
        text="Quit",
        command=root.destroy,
        bg=DANGER,
        fg="white",
        relief="flat",
        font=("Segoe UI", 11, "bold"),
        activebackground=ACCENT_DARK,
        activeforeground="white",
    ).place(relx=1.0, rely=0.0, anchor="ne", x=-10, y=10)


def make_scroll_area(parent, bg):
    holder = tk.Frame(parent, bg=bg)
    holder.pack(fill="both", expand=True, padx=24, pady=(0, 20))
    frame = tk.Frame(holder, bg=bg)
    frame.pack(fill="both", expand=True)
    scroll_state[frame] = {"offset": 0, "items": [], "renderer": None, "page": 12}
    frame.bind(
        "<MouseWheel>",
        lambda event, f=frame: scroll_area(f, -1 if event.delta > 0 else 1),
    )
    frame.bind("<Button-4>", lambda _event, f=frame: scroll_area(f, -1))
    frame.bind("<Button-5>", lambda _event, f=frame: scroll_area(f, 1))
    return frame


def scroll_area(frame, direction):
    state = scroll_state.get(frame)
    if not state:
        return
    max_offset = max(0, len(state["items"]) - state["page"])
    state["offset"] = max(0, min(max_offset, state["offset"] + direction))
    if state.get("renderer"):
        state["renderer"]()


def fetch_admin_data():
    return execute_db(
        """SELECT u.id, u.username, COALESCE(MIN(i.name),'N/A') name, COALESCE(MIN(i.email),'N/A') email, COALESCE(MIN(i.mobile),'N/A') mobile,
        COALESCE(MAX(lh.login_time),'') last_login, COALESCE(MAX(lh.logout_time),'') last_logout,
        CASE WHEN SUM(lh.status='Active') > 0 THEN 'Active' ELSE 'Logged Out' END status, u.created_at
        FROM users u LEFT JOIN identities i ON u.id=i.user_id LEFT JOIN login_history lh ON lh.user_id=u.id
        WHERE u.username <> 'admin' GROUP BY u.id,u.username,u.created_at ORDER BY u.id""",
        fetch=True,
        dictionary=True,
    )


def show_admin_dashboard():
    clear_window()
    root.configure(bg=BG_MAIN)
    header = tk.Frame(root, bg=BG_SIDEBAR, height=90)
    header.pack(fill="x")
    header.pack_propagate(False)
    tk.Label(
        header,
        text="🛡 Admin Dashboard - User Identities",
        font=("Segoe UI", 22, "bold"),
        bg=BG_SIDEBAR,
        fg=TEXT_MAIN,
    ).pack(side="left", padx=24, pady=20)
    tk.Button(
        header,
        text="Secure Logout",
        command=show_login_screen,
        bg=DANGER,
        fg="white",
        font=("Segoe UI", 10, "bold"),
        relief="flat",
        activebackground=ACCENT_DARK,
        activeforeground="white",
    ).pack(side="right", padx=24, pady=24, ipadx=10, ipady=5)
    area = tk.Frame(root, bg=BG_MAIN, padx=24, pady=24)
    area.pack(fill="both", expand=True)
    tk.Label(
        area,
        text="Registered Users Platform Overview",
        font=("Segoe UI", 14, "bold"),
        bg=BG_MAIN,
        fg=TEXT_MUTED,
    ).pack(anchor="w", pady=(0, 15))
    table = make_scroll_area(area, BG_MAIN)
    headers = [
        "User ID",
        "Username",
        "Full Name",
        "Email",
        "Mobile",
        "Last Login",
        "Last Logout",
        "Current Status",
        "Registered Date",
    ]
    widths = [8, 16, 20, 28, 14, 20, 20, 14, 20]
    render_table(
        table,
        headers,
        fetch_admin_data(),
        [
            "id",
            "username",
            "name",
            "email",
            "mobile",
            "last_login",
            "last_logout",
            "status",
            "created_at",
        ],
        widths,
    )


def render_table(parent, headers, rows, keys, widths):
    for widget in parent.winfo_children():
        widget.destroy()
    header = tk.Frame(
        parent, bg=BG_BORDER, highlightbackground=ACCENT, highlightthickness=1
    )
    header.pack(fill="x")
    for col, text in enumerate(headers):
        tk.Label(
            header,
            text=text,
            width=widths[col],
            bg=BG_BORDER,
            fg=TEXT_MAIN,
            font=("Segoe UI", 9, "bold"),
            padx=6,
            pady=10,
            anchor="w",
        ).grid(row=0, column=col, sticky="ew")
    for idx, row in enumerate(rows):
        bg = BG_CARD if idx % 2 == 0 else ROW_ALT
        line = tk.Frame(
            parent, bg=bg, highlightbackground=BG_BORDER, highlightthickness=1
        )
        line.pack(fill="x", pady=(4, 0))
        for col, key in enumerate(keys):
            tk.Label(
                line,
                text=str(row.get(key) or "N/A"),
                width=widths[col],
                bg=bg,
                fg=TEXT_MAIN,
                font=("Segoe UI", 9),
                padx=6,
                pady=9,
                anchor="w",
            ).grid(row=0, column=col, sticky="ew")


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
    bind_dashboard_shortcuts()
    load_category(current_category)


def bind_dashboard_shortcuts():
    root.bind(
        "<Control-s>",
        lambda _event: (
            open_form_popup("Edit", selected_record_id)
            if selected_record_id
            else open_form_popup("Add")
        ),
    )
    root.bind(
        "<Delete>",
        lambda _event: (
            confirm_delete(selected_record_id) if selected_record_id else None
        ),
    )


def build_sidebar(sidebar):
    global search_entry
    header = tk.Frame(sidebar, bg=ACCENT, height=130)
    header.pack(fill="x")
    header.pack_propagate(False)
    tk.Label(
        header, text="👤", font=("Segoe UI Emoji", 24), bg=ACCENT, fg="white"
    ).pack(pady=(16, 2))
    tk.Label(
        header, text="CredVault", font=("Segoe UI", 15, "bold"), bg=ACCENT, fg="white"
    ).pack()
    tk.Label(
        header, text="Password Manager", font=("Segoe UI", 9), bg=ACCENT, fg="#e9e5ff"
    ).pack()
    search_wrap = tk.Frame(sidebar, bg=BG_SIDEBAR)
    search_wrap.pack(fill="x", padx=16, pady=(18, 10))
    tk.Label(
        search_wrap,
        text="Search Vault",
        font=("Segoe UI", 8, "bold"),
        bg=BG_SIDEBAR,
        fg=TEXT_DIM,
    ).pack(anchor="w", pady=(0, 6))
    search_entry = create_entry(search_wrap, width=28)
    search_entry.configure(textvariable=search_var, font=("Segoe UI", 10))
    search_entry.pack(fill="x", ipady=8)
    search_entry.bind("<KeyRelease>", lambda _event: render_records())
    tk.Label(
        sidebar,
        text="CATEGORIES",
        font=("Segoe UI", 8, "bold"),
        bg=BG_SIDEBAR,
        fg=TEXT_DIM,
    ).pack(anchor="w", padx=18, pady=(12, 6))
    for category, config in CATEGORY_CONFIG.items():
        button = tk.Button(
            sidebar,
            text=f"  {config['icon']}  {config['title']}",
            font=("Segoe UI", 11, "bold"),
            bg=BG_SIDEBAR,
            fg=TEXT_MUTED,
            relief="flat",
            anchor="w",
            activebackground=BG_MAIN,
            activeforeground=TEXT_MAIN,
            command=lambda value=category: load_category(value),
        )
        button.pack(fill="x", padx=12, pady=5, ipady=8)
        sidebar_buttons[category] = button
    footer = tk.Frame(sidebar, bg=BG_SIDEBAR)
    footer.pack(side="bottom", fill="x", padx=14, pady=16)
    tk.Button(
        footer,
        text="🔒",
        command=show_login_screen,
        bg=DANGER,
        fg="white",
        relief="flat",
        font=("Segoe UI", 10, "bold"),
        activebackground=ACCENT_DARK,
        activeforeground="white",
        width=3,
        height=1,
    ).pack(anchor="w", pady=(0, 10))
    tk.Label(
        footer,
        text="Simple, secure, organized.",
        bg=BG_SIDEBAR,
        fg=TEXT_DIM,
        font=("Segoe UI", 9),
    ).pack(anchor="w")


def build_main_area(main):
    global header_title, header_subtitle, add_button, content_frame, action_toolbar
    topbar = tk.Frame(main, bg=BG_MAIN, padx=28, pady=22)
    topbar.pack(fill="x")
    left = tk.Frame(topbar, bg=BG_MAIN)
    left.pack(side="left", fill="y")
    header_title = tk.Label(
        left, text="", font=("Segoe UI", 24, "bold"), bg=BG_MAIN, fg=TEXT_MAIN
    )
    header_title.pack(anchor="w")
    header_subtitle = tk.Label(
        left, text="", font=("Segoe UI", 10), bg=BG_MAIN, fg=TEXT_MUTED
    )
    header_subtitle.pack(anchor="w", pady=(2, 0))
    right = tk.Frame(topbar, bg=BG_MAIN)
    right.pack(side="right", fill="y")
    add_button = tk.Button(
        right,
        text="＋ Add Item",
        bg=ACCENT,
        fg="white",
        activebackground=ACCENT_DARK,
        activeforeground="white",
        relief="flat",
        font=("Segoe UI", 11, "bold"),
        command=lambda: open_form_popup("Add"),
    )
    add_button.pack(anchor="e", padx=2, pady=4, ipady=8, ipadx=10)
    toolbar_frame = tk.Frame(
        main,
        bg=BG_INPUT,
        padx=20,
        height=48,
        highlightthickness=1,
        highlightbackground=BG_BORDER,
    )
    toolbar_frame.pack(fill="x", padx=24, pady=(0, 10))
    toolbar_frame.pack_propagate(False)
    tk.Label(
        toolbar_frame,
        text="📁 File Manager — Sort by:",
        font=("Segoe UI", 9, "bold"),
        bg=BG_INPUT,
        fg=TEXT_MUTED,
    ).pack(side="left", padx=(0, 8))
    tk.OptionMenu(
        toolbar_frame,
        sort_var,
        "Name (A-Z)",
        "Name (Z-A)",
        "Newest First",
        "Oldest First",
        "ID Number",
        command=lambda _val: render_records(),
    ).pack(side="left")
    action_toolbar = tk.Frame(toolbar_frame, bg=BG_INPUT)
    action_toolbar.pack(side="right", fill="y")
    update_action_toolbar_state()
    content_frame = make_scroll_area(main, BG_MAIN)


def update_action_toolbar_state():
    for widget in action_toolbar.winfo_children():
        widget.destroy()
    tk.Label(
        action_toolbar,
        text="Selected Actions: ",
        font=("Segoe UI", 9),
        bg=BG_INPUT,
        fg=TEXT_MUTED,
    ).pack(side="left", padx=(0, 6))
    is_selected = selected_record_id is not None
    normal_state = "normal" if is_selected else "disabled"
    tk.Button(
        action_toolbar,
        text="👁 View",
        command=lambda: open_detail_popup(selected_record_id) if is_selected else None,
        bg=ACCENT,
        fg="white",
        relief="flat",
        font=("Segoe UI", 9, "bold"),
        activebackground=ACCENT_DARK,
        activeforeground="white",
        state=normal_state,
    ).pack(side="left", padx=4, ipadx=8, ipady=3)
    tk.Button(
        action_toolbar,
        text="✏ Edit",
        command=lambda: (
            open_form_popup("Edit", selected_record_id) if is_selected else None
        ),
        bg=BG_CARD,
        fg=TEXT_MAIN,
        relief="flat",
        font=("Segoe UI", 9, "bold"),
        activebackground=BG_BORDER,
        activeforeground=TEXT_MAIN,
        state=normal_state,
    ).pack(side="left", padx=4, ipadx=8, ipady=3)
    tk.Button(
        action_toolbar,
        text="🗑 Delete",
        command=lambda: confirm_delete(selected_record_id) if is_selected else None,
        bg=DANGER,
        fg="white",
        relief="flat",
        font=("Segoe UI", 9, "bold"),
        activebackground=ACCENT_DARK,
        activeforeground="white",
        state=normal_state,
    ).pack(side="left", padx=4, ipadx=8, ipady=3)
    tk.Button(
        action_toolbar,
        text="❌ Deselect",
        command=clear_selection,
        bg=BG_INPUT,
        fg=TEXT_MUTED,
        relief="flat",
        font=("Segoe UI", 9),
        activebackground=BG_BORDER,
        activeforeground=TEXT_MAIN,
        state=normal_state,
    ).pack(side="left", padx=(8, 0), ipadx=6, ipady=3)


def clear_selection():
    global selected_record_id
    selected_record_id = None
    update_action_toolbar_state()
    highlight_selected_card()


def highlight_selected_card():
    for rec_id, card_info in card_widgets_map.items():
        selected = rec_id == selected_record_id
        card_info["frame"].configure(
            highlightbackground=ACCENT if selected else BG_BORDER,
            highlightthickness=2 if selected else 1,
        )
        card_info["accent"].configure(bg=ACCENT if selected else BG_BORDER)


def select_card(record_id):
    global selected_record_id
    selected_record_id = record_id
    update_action_toolbar_state()
    highlight_selected_card()


def category_count(category):
    return int(
        (
            execute_db(
                f"SELECT COUNT(*) FROM {CATEGORY_CONFIG[category]['table']} WHERE user_id=%s",
                (current_user_id(),),
                fetch=True,
                one=True,
            )
            or [0]
        )[0]
    )


def update_sidebar_styles():
    for category, button in sidebar_buttons.items():
        button.configure(
            bg=BG_INPUT if category == current_category else BG_SIDEBAR,
            fg=TEXT_MAIN if category == current_category else TEXT_MUTED,
        )


def load_category(category):
    global current_category, selected_record_id
    current_category = category
    selected_record_id = None
    header_title.configure(text=CATEGORY_CONFIG[category]["title"])
    header_subtitle.configure(text=f"{category_count(category)} saved items")
    update_sidebar_styles()
    update_action_toolbar_state()
    render_records()


def normalize_record(category, row):
    record = dict(row or {})
    for field in CATEGORY_CONFIG[category]["fields"]:
        key = field["key"]
        value = record.get(key)
        record[key] = (
            decode_text(value)
            if value is not None and field.get("store") == "encoded"
            else (value or "")
        )
    return record


def get_records(category):
    rows = execute_db(
        f"SELECT * FROM {CATEGORY_CONFIG[category]['table']} WHERE user_id=%s",
        (current_user_id(),),
        fetch=True,
        dictionary=True,
    )
    records = [normalize_record(category, row) for row in rows]
    title_key = CATEGORY_CONFIG[category]["summary"][0]
    sort_choice = sort_var.get() if sort_var else "Name (A-Z)"
    reverse = sort_choice in ("Name (Z-A)", "Newest First")
    key_func = (
        (lambda x: int(x.get("id", 0)))
        if sort_choice in ("Newest First", "Oldest First", "ID Number")
        else (lambda x: str(x.get(title_key, "")).lower())
    )
    records.sort(key=key_func, reverse=reverse)
    return records


def filtered_records():
    query = search_var.get().strip().lower() if search_var else ""
    records = get_records(current_category)
    if not query:
        return records
    searchable_keys = [
        f["key"]
        for f in CATEGORY_CONFIG[current_category]["fields"]
        if not is_secret(f)
    ]
    return [
        record
        for record in records
        if query
        in " ".join(str(record.get(key, "")) for key in searchable_keys).lower()
    ]


def mask_value(value):
    return "•" * len((value or "").strip()) if value else "-"


def preview_text(category, record):
    if category == "cards" and record.get("number"):
        return mask_value(record.get("number"))
    values = [
        record.get(key)
        for key in CATEGORY_CONFIG[category]["summary"]
        if record.get(key)
    ]
    return (
        values[0]
        if len(values) == 1
        else values[1] if len(values) > 1 else "No details yet"
    )


def render_records():
    global card_widgets_map
    card_widgets_map = {}
    records = filtered_records()
    state = scroll_state.get(content_frame)
    state.update({"items": records, "renderer": render_records, "page": 12})
    max_offset = max(0, len(records) - state["page"])
    state["offset"] = min(state["offset"], max_offset)
    for widget in content_frame.winfo_children():
        widget.destroy()
    if not records:
        empty = tk.Frame(
            content_frame,
            bg=BG_CARD,
            highlightthickness=1,
            highlightbackground=BG_BORDER,
        )
        empty.pack(fill="both", expand=True, padx=12, pady=12)
        tk.Label(
            empty,
            text="No items found",
            font=("Segoe UI", 16, "bold"),
            bg=BG_CARD,
            fg=TEXT_MAIN,
        ).pack(pady=(42, 6))
        tk.Label(
            empty,
            text="Add a record or try a different search term.",
            font=("Segoe UI", 10),
            bg=BG_CARD,
            fg=TEXT_MUTED,
        ).pack(pady=(0, 42))
        return
    content_frame.grid_columnconfigure(0, weight=1)
    content_frame.grid_columnconfigure(1, weight=1)
    for index, record in enumerate(
        records[state["offset"] : state["offset"] + state["page"]]
    ):
        render_card(record, index // 2, index % 2)
    if len(records) > state["page"]:
        tk.Label(
            content_frame,
            text=f"Mouse wheel to scroll • Showing {state['offset'] + 1}-{min(len(records), state['offset'] + state['page'])} of {len(records)}",
            bg=BG_MAIN,
            fg=TEXT_DIM,
            font=("Segoe UI", 9),
        ).grid(row=99, column=0, columnspan=2, pady=8)


def render_card(record, row, column):
    config = CATEGORY_CONFIG[current_category]
    title = record.get(config["summary"][0]) or "Untitled"
    record_id = record["id"]
    card = tk.Frame(
        content_frame,
        bg=BG_CARD,
        highlightthickness=1,
        highlightbackground=BG_BORDER,
        cursor="hand2",
    )
    card.grid(row=row, column=column, sticky="nsew", padx=12, pady=12)
    card.grid_columnconfigure(1, weight=1)
    accent = tk.Frame(card, bg=BG_BORDER, width=5)
    accent.pack(side="left", fill="y")
    body = tk.Frame(card, bg=BG_CARD, padx=18, pady=16)
    body.pack(side="left", fill="both", expand=True)
    body.grid_columnconfigure(1, weight=1)
    icon_box = tk.Frame(body, bg="#262247", width=46, height=46)
    icon_box.grid(row=0, column=0, rowspan=2, sticky="w")
    icon_box.pack_propagate(False)
    tk.Label(
        icon_box,
        text=config["icon"],
        font=("Segoe UI Emoji", 18),
        bg="#262247",
        fg="#c7baff",
    ).pack(expand=True)
    text_wrap = tk.Frame(body, bg=BG_CARD)
    text_wrap.grid(row=0, column=1, sticky="ew", padx=(14, 0))
    tk.Label(
        text_wrap,
        text=title,
        font=("Segoe UI", 13, "bold"),
        bg=BG_CARD,
        fg=TEXT_MAIN,
        anchor="w",
    ).pack(anchor="w")
    tk.Label(
        text_wrap,
        text=preview_text(current_category, record),
        font=("Segoe UI", 10),
        bg=BG_CARD,
        fg=TEXT_MUTED,
        anchor="w",
    ).pack(anchor="w", pady=(2, 0))
    footer = tk.Frame(body, bg=BG_CARD)
    footer.grid(row=1, column=1, sticky="ew", padx=(14, 0), pady=(14, 0))
    tk.Label(
        footer,
        text=f"ID {record_id} • Click to select",
        bg=BG_CARD,
        fg=TEXT_DIM,
        font=("Segoe UI", 8, "bold"),
    ).pack(side="left")
    card_widgets_map[record_id] = {"frame": card, "accent": accent}
    for widget_item in [card, body, text_wrap, icon_box, footer]:
        widget_item.bind("<Button-1>", lambda _event, rid=record_id: select_card(rid))
        widget_item.bind("<Enter>", lambda _event, c=card: c.configure(bg=SELECTION_BG))
        widget_item.bind("<Leave>", lambda _event, c=card: c.configure(bg=BG_CARD))
    highlight_selected_card()


def get_record_by_id(category, record_id):
    row = execute_db(
        f"SELECT * FROM {CATEGORY_CONFIG[category]['table']} WHERE id=%s AND user_id=%s",
        (record_id, current_user_id()),
        fetch=True,
        one=True,
        dictionary=True,
    )
    return normalize_record(category, row) if row else None


def build_readonly_row(parent, field, value):
    row = tk.Frame(parent, bg=BG_CARD)
    row.pack(fill="x", pady=(0, 10))
    tk.Label(
        row,
        text=field["label"].upper(),
        font=("Segoe UI", 8, "bold"),
        bg=BG_CARD,
        fg=TEXT_MUTED,
    ).pack(anchor="w", pady=(0, 4))
    if is_multiline(field):
        box = create_text(row, value=value or "-", height=4)
        box.configure(state="disabled")
        box.pack(fill="x")
        return
    value_row = tk.Frame(row, bg=BG_CARD)
    value_row.pack(fill="x")
    value_row.grid_columnconfigure(1, weight=1)
    entry = create_entry(
        value_row,
        value=mask_value(value) if is_secret(field) else value or "-",
        readonly=True,
    )
    entry.grid(row=0, column=1, sticky="ew", ipady=7)
    if is_secret(field):
        state = {"shown": False}

        def toggle_secret():
            state["shown"] = not state["shown"]
            entry.configure(state="normal")
            entry.delete(0, "end")
            entry.insert(0, value if state["shown"] else mask_value(value))
            entry.configure(state="readonly")
            toggle_button.configure(text="👁 Hide" if state["shown"] else "👁 View")

        toggle_button = tk.Button(
            value_row,
            text="👁 View",
            command=toggle_secret,
            bg=BG_INPUT,
            fg=TEXT_MAIN,
            activebackground=BG_BORDER,
            activeforeground=TEXT_MAIN,
            relief="flat",
            font=("Segoe UI", 9, "bold"),
        )
        toggle_button.grid(row=0, column=0, padx=(0, 8), ipadx=8, ipady=4, sticky="w")
        tk.Button(
            value_row,
            text="Copy",
            command=lambda text=value: copy_to_clipboard(text),
            bg=BG_CARD,
            fg=TEXT_MAIN,
            activebackground=BG_CARD,
            activeforeground=TEXT_MAIN,
            relief="flat",
            font=("Segoe UI", 9, "bold"),
        ).grid(row=0, column=2, padx=(8, 0), ipadx=8, ipady=4, sticky="e")


def copy_to_clipboard(value):
    if value:
        root.clipboard_clear()
        root.clipboard_append(value)
        root.update()
        messagebox.showinfo("CredVault", "Copied to clipboard.")


def open_detail_popup(record_id):
    record = get_record_by_id(current_category, record_id)
    if not record:
        messagebox.showerror("CredVault", "Record not found.")
        return
    config = CATEGORY_CONFIG[current_category]
    root.withdraw()
    popup = tk.Toplevel(root)
    popup.title(config["title"])
    popup.configure(bg=BG_CARD)
    popup.attributes("-fullscreen", True)

    def close_popup():
        popup.destroy()
        root.deiconify()

    popup.protocol("WM_DELETE_WINDOW", close_popup)
    header = tk.Frame(popup, bg=BG_CARD, padx=26, pady=24)
    header.pack(fill="x")
    tk.Label(
        header,
        text=record.get(config["summary"][0]) or config["title"],
        font=("Segoe UI", 20, "bold"),
        bg=BG_CARD,
        fg=TEXT_MAIN,
    ).pack(anchor="w")
    tk.Label(
        header,
        text=f"Record ID {record['id']}",
        font=("Segoe UI", 10),
        bg=BG_CARD,
        fg=TEXT_MUTED,
    ).pack(anchor="w", pady=(3, 0))
    tk.Frame(popup, bg=BG_BORDER, height=1).pack(fill="x")
    details_frame = make_scroll_area(popup, BG_CARD)
    for section_title, keys in config["sections"]:
        section_frame = tk.Frame(details_frame, bg=BG_CARD, padx=26, pady=14)
        section_frame.pack(fill="x", pady=(0, 8))
        tk.Label(
            section_frame,
            text=section_title.upper(),
            font=("Segoe UI", 8, "bold"),
            bg=BG_CARD,
            fg=TEXT_DIM,
        ).pack(anchor="w", pady=(0, 10))
        for key in keys:
            build_readonly_row(
                section_frame,
                next(field for field in config["fields"] if field["key"] == key),
                record.get(key, ""),
            )
    action_row = tk.Frame(popup, bg=BG_CARD, padx=24, pady=18)
    action_row.pack(fill="x", side="bottom")
    tk.Button(
        action_row,
        text="Close",
        command=close_popup,
        bg=BG_INPUT,
        fg=TEXT_MAIN,
        relief="flat",
        font=("Segoe UI", 10, "bold"),
    ).pack(side="left", ipadx=12, ipady=6, padx=(0, 8))
    tk.Button(
        action_row,
        text="Edit",
        command=lambda: (popup.destroy(), open_form_popup("Edit", record_id)),
        bg=ACCENT,
        fg="white",
        relief="flat",
        font=("Segoe UI", 10, "bold"),
    ).pack(side="left", padx=(0, 10), ipadx=12, ipady=6)
    tk.Button(
        action_row,
        text="Delete",
        command=lambda: confirm_delete(record_id, popup),
        bg=DANGER,
        fg="white",
        relief="flat",
        font=("Segoe UI", 10, "bold"),
    ).pack(side="right", ipadx=12, ipady=6, padx=(8, 0))


def confirm_delete(record_id, popup=None):
    if record_id and messagebox.askyesno("CredVault", "Delete this item?"):
        delete_record(record_id)
        if popup is not None:
            popup.destroy()
            root.deiconify()


def delete_record(record_id):
    global selected_record_id
    try:
        execute_db(
            f"DELETE FROM {CATEGORY_CONFIG[current_category]['table']} WHERE id=%s AND user_id=%s",
            (record_id, current_user_id()),
            commit=True,
        )
        if selected_record_id == record_id:
            selected_record_id = None
        update_action_toolbar_state()
        render_records()
        header_subtitle.configure(
            text=f"{category_count(current_category)} saved items"
        )
    except Exception as exc:
        messagebox.showerror("CredVault", f"Could not delete record: {exc}")


def field_widget(parent, field, value=""):
    tk.Label(
        parent,
        text=field["label"].upper(),
        font=("Segoe UI", 8, "bold"),
        bg=BG_CARD,
        fg=TEXT_MUTED,
    ).pack(anchor="w", pady=(12, 4))
    if is_multiline(field):
        text = create_text(parent, value=value)
        text.pack(fill="x", ipady=6)
        return text
    row = tk.Frame(parent, bg=BG_CARD)
    row.pack(fill="x")
    row.grid_columnconfigure(1, weight=1)
    entry = create_entry(
        row, value=value, show="*" if is_secret(field) else "", width=1
    )
    entry.grid(row=0, column=1, sticky="ew", ipady=8)
    if is_secret(field):
        state = {"shown": False}

        def toggle_show():
            state["shown"] = not state["shown"]
            entry.configure(show="" if state["shown"] else "*")
            toggle_button.configure(text="👁 Hide" if state["shown"] else "👁 View")

        toggle_button = tk.Button(
            row,
            text="👁 View",
            command=toggle_show,
            bg=BG_INPUT,
            fg=TEXT_MAIN,
            relief="flat",
            font=("Segoe UI", 9, "bold"),
        )
        toggle_button.grid(row=0, column=0, padx=(0, 8), ipadx=8, ipady=4)
        if field["key"] in ("password", "net_banking_password"):
            tk.Button(
                row,
                text="🔑",
                command=lambda: (entry.delete(0, tk.END), entry.insert(0, pass_gen())),
                bg=BG_INPUT,
                fg=TEXT_MAIN,
                activebackground=BG_BORDER,
                activeforeground=TEXT_MAIN,
                relief="flat",
                font=("Segoe UI", 9, "bold"),
            ).grid(row=0, column=2, padx=(8, 0), ipadx=8, ipady=4)
    return entry


def open_form_popup(mode, record_id=None):
    config = CATEGORY_CONFIG[current_category]
    record = get_record_by_id(current_category, record_id) if record_id else {}
    root.withdraw()
    popup = tk.Toplevel(root)
    popup.title(f"{mode} {config['singular']}")
    popup.attributes("-fullscreen", True)
    popup.configure(bg=BG_CARD)

    def close_form():
        popup.destroy()
        root.deiconify()

    popup.protocol("WM_DELETE_WINDOW", close_form)
    header = tk.Frame(popup, bg=BG_CARD, padx=26, pady=22)
    header.pack(fill="x")
    tk.Label(
        header,
        text=f"{mode} {config['title']}",
        font=("Segoe UI", 20, "bold"),
        bg=BG_CARD,
        fg=TEXT_MAIN,
    ).pack(anchor="w")
    tk.Label(
        header,
        text="Use the form below to store secure information.",
        font=("Segoe UI", 10),
        bg=BG_CARD,
        fg=TEXT_MUTED,
    ).pack(anchor="w", pady=(4, 0))
    tk.Frame(popup, bg=BG_BORDER, height=1).pack(fill="x")
    form_frame = make_scroll_area(popup, BG_CARD)
    form_frame.configure(padx=26, pady=20)
    widgets = {}
    for section_title, keys in config["sections"]:
        section = tk.Frame(form_frame, bg=BG_CARD)
        section.pack(fill="x", pady=(0, 12))
        tk.Label(
            section,
            text=section_title.upper(),
            font=("Segoe UI", 8, "bold"),
            bg=BG_CARD,
            fg=TEXT_DIM,
        ).pack(anchor="w", pady=(0, 8))
        section_fields = tk.Frame(section, bg=BG_CARD)
        section_fields.pack(fill="x")
        for key in keys:
            field = next(field for field in config["fields"] if field["key"] == key)
            widgets[key] = field_widget(
                section_fields, field, record.get(key, "") if record else ""
            )

    def save_record():
        values = {}
        for field in config["fields"]:
            widget = widgets[field["key"]]
            values[field["key"]] = (
                widget.get("1.0", "end").strip()
                if is_multiline(field)
                else widget.get().strip()
            )
        error = validate_payload(config, values)
        if error:
            messagebox.showerror("CredVault", error)
            return
        payload = [
            (
                encode_text(values[field["key"]])
                if field.get("store") == "encoded"
                else values[field["key"]]
            )
            for field in config["fields"]
        ]
        try:
            table = config["table"]
            if mode == "Add":
                columns = "user_id, " + ", ".join(
                    field["key"] for field in config["fields"]
                )
                placeholders = "%s, " + ", ".join(["%s"] * len(config["fields"]))
                execute_db(
                    f"INSERT INTO {table} ({columns}) VALUES ({placeholders})",
                    [current_user_id()] + payload,
                    commit=True,
                )
            else:
                assignments = ", ".join(
                    f"{field['key']}=%s" for field in config["fields"]
                )
                execute_db(
                    f"UPDATE {table} SET {assignments} WHERE id=%s AND user_id=%s",
                    payload + [record_id, current_user_id()],
                    commit=True,
                )
            popup.destroy()
            root.deiconify()
            render_records()
            header_subtitle.configure(
                text=f"{category_count(current_category)} saved items"
            )
        except Exception as exc:
            messagebox.showerror("CredVault", f"Could not save record: {exc}")

    popup.bind("<Return>", lambda _event: save_record())
    popup.bind("<Control-s>", lambda _event: save_record())
    action_row = tk.Frame(popup, bg=BG_CARD, padx=24, pady=18)
    action_row.pack(fill="x", side="bottom")
    tk.Button(
        action_row,
        text="Cancel",
        command=close_form,
        bg=BG_INPUT,
        fg=TEXT_MAIN,
        relief="flat",
        font=("Segoe UI", 10, "bold"),
    ).pack(side="left", ipadx=12, ipady=6)
    right_buttons = tk.Frame(action_row, bg=BG_CARD)
    right_buttons.pack(side="right")
    tk.Button(
        right_buttons,
        text="Save Item",
        command=save_record,
        bg=ACCENT,
        fg="white",
        activebackground=ACCENT_DARK,
        activeforeground="white",
        relief="flat",
        font=("Segoe UI", 10, "bold"),
        padx=16,
    ).pack(side="right", ipadx=12, ipady=6)
    if mode == "Edit":
        tk.Button(
            right_buttons,
            text="Delete",
            command=lambda: confirm_delete(record_id, popup),
            bg=DANGER,
            fg="white",
            relief="flat",
            font=("Segoe UI", 10, "bold"),
        ).pack(side="right", ipadx=12, ipady=6, padx=(0, 12))


if __name__ == "__main__":
    try:
        setup_database()
    except Exception as exc:
        startup_root = tk.Tk()
        startup_root.withdraw()
        messagebox.showerror(
            "Database Setup Error",
            f"CredVault could not prepare the database. Details: {exc}",
        )
        startup_root.destroy()
        raise
    root = tk.Tk()
    root.title("CredVault")
    root.attributes("-fullscreen", True)
    root.minsize(1100, 700)
    root.configure(bg=BG_MAIN)
    root.protocol("WM_DELETE_WINDOW", lambda: (finish_login_history(), root.destroy()))
    show_login_screen()
    root.mainloop()
