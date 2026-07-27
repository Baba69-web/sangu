import base64
import hashlib
import tkinter as tk
from tkinter import messagebox, ttk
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

CATEGORY_CONFIG = {
    "logins": {
        "title": "Logins",
        "singular": "Login",
        "icon": "🔑",
        "table": "logins",
        "summary": ["name", "username", "uri"],
        "fields": [
            {"key": "name", "label": "Name", "kind": "text"},
            {"key": "username", "label": "Username", "kind": "text"},
            {"key": "password", "label": "Password", "kind": "secret", "store": "encoded"},
            {"key": "uri", "label": "Website URL", "kind": "text"},
            {"key": "notes", "label": "Notes", "kind": "multiline"},
        ],
        "sections": [("Login Details", ["name", "username", "password", "uri", "notes"])],
    },
    "cards": {
        "title": "Cards",
        "singular": "Card",
        "icon": "💳",
        "table": "cards",
        "summary": ["card_name", "holder", "number"],
        "fields": [
            {"key": "card_name", "label": "Card Name", "kind": "text"},
            {"key": "holder", "label": "Cardholder Name", "kind": "text"},
            {"key": "number", "label": "Card Number", "kind": "secret", "store": "encoded"},
            {"key": "expiry", "label": "Expiry (MM/YY)", "kind": "text"},
            {"key": "cvv", "label": "CVV", "kind": "secret", "store": "encoded"},
            {"key": "notes", "label": "Notes", "kind": "multiline"},
        ],
        "sections": [("Card Details", ["card_name", "holder", "number", "expiry", "cvv", "notes"])],
    },
    "identities": {
        "title": "Identities",
        "singular": "Identity",
        "icon": '🎫', 
        "table": "identities",
        "summary": ["name", "email", "mobile"],
        "fields": [
            {"key": "name", "label": "Full Name", "kind": "text"},
            {"key": "email", "label": "Email", "kind": "text"},
            {"key": "mobile", "label": "Mobile Number", "kind": "text"},
            {"key": "passport_number", "label": "Passport Number", "kind": "text"},
            {"key": "voter_id", "label": "Voter ID", "kind": "text"},
            {"key": "driving_license", "label": "Driving Licence", "kind": "text"},
            {"key": "aadhar", "label": "Aadhar Number", "kind": "secret", "store": "encoded"},
            {"key": "pan", "label": "PAN Number", "kind": "secret", "store": "encoded"},
            {"key": "address", "label": "Address", "kind": "multiline"},
            {"key": "bank_name", "label": "Bank Name", "kind": "text"},
            {"key": "account_number", "label": "Bank Account Number", "kind": "secret", "store": "encoded"},
            {"key": "ifsc", "label": "IFSC Code", "kind": "text"},
            {"key": "account_type", "label": "Account Type", "kind": "text"},
            {"key": "net_banking_user_id", "label": "Net Banking User ID", "kind": "text"},
            {"key": "net_banking_password", "label": "Net Banking Password", "kind": "secret", "store": "encoded"},
            {"key": "linked_card", "label": "Linked Card (Optional)", "kind": "text"},
            {"key": "notes", "label": "Notes", "kind": "multiline"},
        ],
        "sections": [
            ("Personal Details", ["name", "email", "mobile"]),
            ("Documents", ["passport_number", "voter_id", "driving_license", "aadhar", "pan"]),
            ("Address", ["address"]),
            ("Bank Details", ["bank_name", "account_number", "ifsc", "account_type", "net_banking_user_id", "net_banking_password", "linked_card"]),
            ("Notes", ["notes"]),
        ],
    },
}

root = None
current_category = "logins"
sidebar_buttons = {}
search_var = None
sort_var = None
content_canvas = None
content_frame = None
header_title = None
header_subtitle = None
add_button = None
search_entry = None
current_user = None
selected_record_id = None
action_toolbar = None
card_widgets_map = {}

def encode_text(value):
    if not value:
        return ""
    return base64.b64encode(value.encode("utf-8")).decode("utf-8")

def decode_text(value):
    if not value:
        return ""
    try:
        return base64.b64decode(value.encode("utf-8")).decode("utf-8")
    except Exception:
        return ""

def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def get_db_connection():
    return myl.connect(host=DB_HOST, user=DB_USER, password=DB_PASSWORD, database=DB_NAME, use_pure=True)

def setup_database():
    conn = myl.connect(host=DB_HOST, user=DB_USER, password=DB_PASSWORD, use_pure=True)
    cursor = conn.cursor()
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
    conn.close()

    connection = get_db_connection()
    cursor = connection.cursor()
    cursor.execute("""CREATE TABLE IF NOT EXISTS users (id INT AUTO_INCREMENT PRIMARY KEY,username VARCHAR(100) UNIQUE NOT NULL,password_hash VARCHAR(64) NOT NULL)""")
    cursor.execute("""CREATE TABLE IF NOT EXISTS logins (id INT PRIMARY KEY AUTO_INCREMENT,user_id INT,name VARCHAR(120),username VARCHAR(120),password TEXT,uri VARCHAR(255),notes TEXT)""")
    cursor.execute("CREATE TABLE IF NOT EXISTS cards (id INT PRIMARY KEY AUTO_INCREMENT, user_id INT, card_name VARCHAR(120), holder VARCHAR(120), number TEXT, expiry VARCHAR(20), cvv TEXT, notes TEXT)")
    cursor.execute("CREATE TABLE IF NOT EXISTS identities (id INT PRIMARY KEY AUTO_INCREMENT, user_id INT, name VARCHAR(120), email VARCHAR(120), mobile VARCHAR(30), passport_number VARCHAR(60), voter_id VARCHAR(60), driving_license VARCHAR(60), aadhar TEXT, pan TEXT, address TEXT, bank_name VARCHAR(120), account_number TEXT, ifsc VARCHAR(40), account_type VARCHAR(40), net_banking_user_id VARCHAR(120), net_banking_password TEXT, linked_card VARCHAR(120), notes TEXT)")
    connection.commit()
    connection.close()

def pass_gen():
    l = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i', 'j', 'k', 'l', 'm', 'n', 'o', 'p', 'q', 'r', 's', 't', 'u', 'v', 'w', 'x', 'y', 'z', 'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z', '0', '1', '2', '3', '4', '5', '6', '7', '8', '9', '!', '"', '#', '$', '%', '&', "'", '(', ')', '*', '+', ',', '-', '.', '/', ':', ';', '<', '=', '>', '?', '@', '[', '\\', ']', '^', '_', '`', '{', '|', '}', '~']
    pas = ''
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

def create_entry(parent, *, value="", show="", readonly=False, width=None):
    entry = tk.Entry(parent,bg=BG_INPUT,fg=TEXT_MAIN,insertbackground=TEXT_MAIN,relief="flat",font=("Segoe UI", 10),highlightthickness=1,highlightbackground=BG_BORDER,highlightcolor=ACCENT,disabledforeground=TEXT_MAIN,readonlybackground=BG_INPUT,show=show,)
    if width is not None:
        entry.configure(width=width)
    if value is not None:
        entry.insert(0, value)
    if readonly:
        entry.configure(state="readonly")
    return entry

def create_text(parent, *, value="", height=4):
    text = tk.Text(parent,height=height,bg=BG_INPUT,fg=TEXT_MAIN,insertbackground=TEXT_MAIN,relief="flat",wrap="word",font=("Segoe UI", 10),highlightthickness=1,highlightbackground=BG_BORDER,highlightcolor=ACCENT,)
    if value:
        text.insert("1.0", value)
    return text

def mask_value(value):
    clean_value = (value or "").strip()
    if not clean_value:
        return "-"
    return "•" * len(clean_value)

def preview_text(category, record):
    config = CATEGORY_CONFIG[category]
    values = []
    for key in config["summary"]:
        value = record.get(key) or ""
        if value:
            values.append(value)
    if not values:
        return "No details yet"
    if category == "cards" and record.get("number"):
        return mask_value(record.get("number"))
    return values[0] if len(values) == 1 else values[1]

def register_user(username, password, name, email, mobile):
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        
        cursor.execute("INSERT INTO users (username, password_hash) VALUES (%s, %s)", (username, hash_password(password)))
        user_id = cursor.lastrowid
        
        cursor.execute(
            "INSERT INTO identities (user_id, name, email, mobile) VALUES (%s, %s, %s, %s)", 
            (user_id, name, email, mobile)
        )
        
        connection.commit()
        connection.close()
        return True
    except Exception as e:
        print(f"Registration Error: {e}")
        return False

def verify_login(username, password):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE username=%s", (username,))
    user = cursor.fetchone()
    connection.close()
    if not user:
        return False
    return user["password_hash"] == hash_password(password)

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

    name_frame = tk.Frame(card, bg=BG_CARD)
    name_frame.pack(fill="x", padx=32, pady=(0, 8))
    tk.Label(name_frame, text="Full Name:", font=("Segoe UI", 10, "bold"), bg=BG_CARD, fg=TEXT_MAIN).pack(anchor="w", pady=(0, 2))
    name_entry = create_entry(name_frame, width=28)
    name_entry.pack(fill="x", ipady=7)

    email_frame = tk.Frame(card, bg=BG_CARD)
    email_frame.pack(fill="x", padx=32, pady=(0, 8))
    tk.Label(email_frame, text="Email Address:", font=("Segoe UI", 10, "bold"), bg=BG_CARD, fg=TEXT_MAIN).pack(anchor="w", pady=(0, 2))
    email_entry = create_entry(email_frame, width=28)
    email_entry.pack(fill="x", ipady=7)

    mobile_frame = tk.Frame(card, bg=BG_CARD)
    mobile_frame.pack(fill="x", padx=32, pady=(0, 12))
    tk.Label(mobile_frame, text="Mobile Number:", font=("Segoe UI", 10, "bold"), bg=BG_CARD, fg=TEXT_MAIN).pack(anchor="w", pady=(0, 2))
    mobile_entry = create_entry(mobile_frame, width=28)
    mobile_entry.pack(fill="x", ipady=7)

    username_frame = tk.Frame(card, bg=BG_CARD)
    username_frame.pack(fill="x", padx=32, pady=(0, 8))
    tk.Label(username_frame, text="Username:", font=("Segoe UI", 10, "bold"), bg=BG_CARD, fg=TEXT_MAIN).pack(anchor="w", pady=(0, 2))
    username_entry = create_entry(username_frame, width=28)
    username_entry.pack(fill="x", ipady=7)
    password_frame = tk.Frame(card, bg=BG_CARD)
    password_frame.pack(fill="x", padx=32, pady=(0, 15))
    tk.Label(password_frame, text="Password:", font=("Segoe UI", 10, "bold"), bg=BG_CARD, fg=TEXT_MAIN).pack(anchor="w", pady=(0, 2))
    password_entry = create_entry(password_frame, show="*", width=28)
    password_entry.pack(fill="x", ipady=7)
    
    def register():
        full_name = name_entry.get().strip()
        email = email_entry.get().strip()
        mobile = mobile_entry.get().strip()
        uname = username_entry.get().strip()
        pwd = password_entry.get().strip()
        
        if not uname or not pwd or not full_name or not email or not mobile:
            messagebox.showerror("Register", "Please fill in all identity and credential fields.")
            return
            
        if uname.lower() == 'admin':
            messagebox.showerror("Register", "Username 'admin' is reserved.")
            return

        if register_user(uname, pwd, full_name, email, mobile):
            messagebox.showinfo("Success", "Account created successfully!")
            show_login_screen()
        else:
            messagebox.showerror("Register", "Username already exists or database failed.")

    def quitt():
        root.destroy()

    tk.Button(card, text="Register", command=register, bg=ACCENT, fg="white", relief="flat", font=("Segoe UI", 11, "bold"), activebackground=ACCENT_DARK, activeforeground="white").pack(fill="x", padx=32, pady=(5, 10), ipady=8)
    tk.Button(card, text="Back to Login", command=show_login_screen, bg=BG_INPUT, fg=TEXT_MAIN, relief="flat", font=("Segoe UI", 11, "bold"), activebackground=BG_BORDER, activeforeground=TEXT_MAIN).pack(fill="x", padx=32, ipady=8)
    tk.Button(root, text="Quit", command=quitt, bg='red', fg="white", relief="flat", font=("Segoe UI", 11, "bold"), activebackground=ACCENT_DARK, activeforeground="white").place(relx=1.0, rely=0.0, anchor="ne", x=-10, y=10)

def show_login_screen():
    clear_window()
    root.configure(bg="#0f1220")
    outer = tk.Frame(root, bg="#0f1220")
    outer.pack(fill="both", expand=True)
    card = tk.Frame(outer, bg=BG_CARD, highlightbackground=BG_BORDER, highlightthickness=1)
    card.place(relx=0.5, rely=0.5, anchor="center", width=450, height=500)

    tk.Label(card, text="🔐", font=("Segoe UI Emoji", 34), bg=BG_CARD, fg=ACCENT).pack(pady=(20, 10))
    tk.Label(card, text="CredVault Login", font=("Segoe UI", 22, "bold"), bg=BG_CARD, fg=TEXT_MAIN).pack()
    tk.Label(card, text="Login to continue", bg=BG_CARD, fg=TEXT_MUTED).pack(pady=(0, 20))

    username_frame = tk.Frame(card, bg=BG_CARD)
    username_frame.pack(fill="x", padx=32, pady=(0, 10))
    tk.Label(username_frame, text="Username:", font=("Segoe UI", 10, "bold"), bg=BG_CARD, fg=TEXT_MAIN).pack(anchor="w", pady=(0, 2))
    username_entry = create_entry(username_frame, width=28)
    username_entry.pack(fill="x", ipady=9)

    password_frame = tk.Frame(card, bg=BG_CARD)
    password_frame.pack(fill="x", padx=32, pady=(0, 15))
    tk.Label(password_frame, text="Password:", font=("Segoe UI", 10, "bold"), bg=BG_CARD, fg=TEXT_MAIN).pack(anchor="w", pady=(0, 2))
    password_entry = create_entry(password_frame, show="*", width=28)
    password_entry.pack(fill="x", ipady=9)

    def login():
        global current_user
        uname = username_entry.get().strip()
        pwd = password_entry.get().strip()
        
        if uname == "admin" and pwd == "root":
            current_user = "admin"
            show_admin_dashboard()
            return
        if verify_login(uname, pwd):
            current_user = uname
            show_dashboard()
        else:
            messagebox.showerror("Login Failed", "Invalid username or password.")

    def quitt():
        root.destroy()

    tk.Button(card, text="Sign In", command=login, bg=ACCENT, fg="white", relief="flat", font=("Segoe UI", 11, "bold"), activebackground=ACCENT_DARK, activeforeground="white").pack(fill="x", padx=32, pady=10, ipady=8)
    tk.Button(card, text="Create Account", command=show_register_screen, bg=BG_INPUT, fg=TEXT_MAIN, relief="flat", font=("Segoe UI", 11, "bold"), activebackground=BG_BORDER, activeforeground=TEXT_MAIN).pack(fill="x", padx=32, pady=5, ipady=8)
    tk.Button(root, text="Quit", command=quitt, bg=DANGER, fg="white", relief="flat", font=("Segoe UI", 11, "bold"), activebackground=ACCENT_DARK, activeforeground="white").place(relx=1.0, rely=0.0, anchor="ne", x=-10, y=10)

def fetch_admin_data():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    cursor.execute('SELECT u.id, u.username, MIN(i.name) as name, MIN(i.email) as email, MIN(i.mobile) as mobile FROM users u LEFT JOIN identities i ON u.id = i.user_idWHERE u.username != 'admin'GROUP BY u.id, u.username')
    data = cursor.fetchall()
    connection.close()
    return data

def show_admin_dashboard():
    clear_window()
    root.configure(bg=BG_MAIN)
    header = tk.Frame(root, bg=BG_SIDEBAR, height=90)
    header.pack(fill="x")
    header.pack_propagate(False)
    tk.Label(header, text="🛡 Admin Dashboard - User Identities", font=("Segoe UI", 22, "bold"), bg=BG_SIDEBAR, fg=TEXT_MAIN).pack(side="left", padx=24, pady=20)
    tk.Button(header, text="Secure Logout", command=show_login_screen, bg=DANGER, fg="white", font=("Segoe UI", 10, "bold"), relief="flat", activebackground=ACCENT_DARK, activeforeground="white").pack(side="right", padx=24, pady=24, ipadx=10, ipady=5)
    content_frame = tk.Frame(root, bg=BG_MAIN, padx=24, pady=24)
    content_frame.pack(fill="both", expand=True)
    tk.Label(content_frame, text="Registered Users Platform Overview", font=("Segoe UI", 14, "bold"), bg=BG_MAIN, fg=TEXT_MUTED).pack(anchor="w", pady=(0, 15))
    style = ttk.Style()
    style.theme_use("clam")
    style.configure("Treeview", background=BG_INPUT, foreground=TEXT_MAIN, fieldbackground=BG_INPUT, borderwidth=0, rowheight=35, font=("Segoe UI", 10))
    style.configure("Treeview.Heading", background=BG_BORDER, foreground=TEXT_MAIN, borderwidth=0, font=("Segoe UI", 11, "bold"), padding=5)
    style.map('Treeview', background=[('selected', ACCENT)])
    tree_frame = tk.Frame(content_frame, highlightthickness=1, highlightbackground=BG_BORDER)
    tree_frame.pack(fill="both", expand=True)
    cols = ("id", "username", "name", "email", "mobile")
    tree = ttk.Treeview(tree_frame, columns=cols, show="headings", height=15)
    tree.heading("id", text="User ID")
    tree.heading("username", text="System Username")
    tree.heading("name", text="Full Name")
    tree.heading("email", text="Email Address")
    tree.heading("mobile", text="Mobile Number")
    tree.column("id", width=80, anchor="center")
    tree.column("username", width=150, anchor="w")
    tree.column("name", width=200, anchor="w")
    tree.column("email", width=250, anchor="w")
    tree.column("mobile", width=150, anchor="center")
    scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scrollbar.set)
    tree.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")
    data = fetch_admin_data()
    for row in data:
        display_name = row["name"] if row["name"] else "N/A"
        display_email = row["email"] if row["email"] else "N/A"
        display_mobile = row["mobile"] if row["mobile"] else "N/A"
        tree.insert("", "end", values=(row["id"], row["username"], display_name, display_email, display_mobile))

def show_dashboard():
    global content_canvas, content_frame, header_title, header_subtitle, add_button, search_var, sidebar_buttons, sort_var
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
    load_category(current_category)

def build_sidebar(sidebar):
    global search_entry
    header = tk.Frame(sidebar, bg=ACCENT, height=130)
    header.pack(fill="x")
    header.pack_propagate(False)

    tk.Label(header, text="👤", font=("Segoe UI Emoji", 24), bg=ACCENT, fg="white").pack(pady=(16, 2))
    tk.Label(header, text="CredVault", font=("Segoe UI", 15, "bold"), bg=ACCENT, fg="white").pack()
    tk.Label(header, text="Password Manager", font=("Segoe UI", 9), bg=ACCENT, fg="#e9e5ff").pack()

    search_wrap = tk.Frame(sidebar, bg=BG_SIDEBAR)
    search_wrap.pack(fill="x", padx=16, pady=(18, 10))
    tk.Label(search_wrap, text="Search Vault", font=("Segoe UI", 8, "bold"), bg=BG_SIDEBAR, fg=TEXT_DIM).pack(anchor="w", pady=(0, 6))
    search_entry = create_entry(search_wrap, width=28)
    search_entry.configure(textvariable=search_var, font=("Segoe UI", 10))
    search_entry.pack(fill="x", ipady=8)
    search_entry.bind("<KeyRelease>", lambda _event: render_records())

    tk.Label(sidebar, text="CATEGORIES", font=("Segoe UI", 8, "bold"), bg=BG_SIDEBAR, fg=TEXT_DIM).pack(anchor="w", padx=18, pady=(12, 6))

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

    lock_row = tk.Frame(footer, bg=BG_SIDEBAR)
    lock_row.pack(fill="x", pady=(0, 10))

    tk.Button(
        lock_row,
        text="🔒",
        command=show_login_screen,
        bg=DANGER,
        fg="white",
        relief="flat",
        font=("Segoe UI", 10, "bold"),
        activebackground=ACCENT_DARK,
        activeforeground="white",
        width=3,  
        height=1   
    ).pack(side="left")

    tk.Label(footer, text="Simple, secure, organized.", bg=BG_SIDEBAR, fg=TEXT_DIM, font=("Segoe UI", 9)).pack(anchor="w")

def build_main_area(main):
    global header_title, header_subtitle, add_button, content_canvas, content_frame, action_toolbar
    topbar = tk.Frame(main, bg=BG_MAIN, padx=28, pady=22)
    topbar.pack(fill="x")

    left = tk.Frame(topbar, bg=BG_MAIN)
    left.pack(side="left", fill="y")
    header_title = tk.Label(left, text="", font=("Segoe UI", 24, "bold"), bg=BG_MAIN, fg=TEXT_MAIN)
    header_title.pack(anchor="w")
    header_subtitle = tk.Label(left, text="", font=("Segoe UI", 10), bg=BG_MAIN, fg=TEXT_MUTED)
    header_subtitle.pack(anchor="w", pady=(2, 0))

    right = tk.Frame(topbar, bg=BG_MAIN)
    right.pack(side="right", fill="y")
    add_button = tk.Button(right,text="＋ Add Item",bg=ACCENT,fg="white",activebackground=ACCENT_DARK,activeforeground="white",relief="flat",font=("Segoe UI", 11, "bold"),command=lambda: open_form_popup("Add"))
    add_button.pack(anchor="e", padx=2, pady=4, ipady=8, ipadx=10)

    toolbar_frame = tk.Frame(main, bg=BG_INPUT, padx=20, height=48, highlightthickness=1, highlightbackground=BG_BORDER)
    toolbar_frame.pack(fill="x", padx=24, pady=(0, 10))
    toolbar_frame.pack_propagate(False)

    sort_left = tk.Frame(toolbar_frame, bg=BG_INPUT)
    sort_left.pack(side="left", fill="y")
    tk.Label(sort_left, text="📁 File Manager — Sort by:", font=("Segoe UI", 9, "bold"), bg=BG_INPUT, fg=TEXT_MUTED).pack(side="left", padx=(0, 8))

    sort_options = ["Name (A-Z)", "Name (Z-A)", "Newest First", "Oldest First", "ID Number"]
    sort_menu = ttk.OptionMenu(sort_left, sort_var, sort_options[0], *sort_options, command=lambda _val: render_records())
    sort_menu.pack(side="left")

    action_toolbar = tk.Frame(toolbar_frame, bg=BG_INPUT)
    action_toolbar.pack(side="right", fill="y")
    update_action_toolbar_state()

    canvas_holder = tk.Frame(main, bg=BG_MAIN)
    canvas_holder.pack(fill="both", expand=True, padx=24, pady=(0, 20))

    content_canvas = tk.Canvas(canvas_holder, bg=BG_MAIN, highlightthickness=0)
    scrollbar = ttk.Scrollbar(canvas_holder, orient="vertical", command=content_canvas.yview)
    content_frame = tk.Frame(content_canvas, bg=BG_MAIN)

    content_frame.bind("<Configure>", lambda _event: content_canvas.configure(scrollregion=content_canvas.bbox("all")))
    content_canvas.create_window((0, 0), window=content_frame, anchor="nw")
    content_canvas.configure(yscrollcommand=scrollbar.set)

    content_canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

def update_action_toolbar_state():
    for widget in action_toolbar.winfo_children():
        widget.destroy()

    tk.Label(action_toolbar, text="Selected Actions: ", font=("Segoe UI", 9), bg=BG_INPUT, fg=TEXT_MUTED).pack(side="left", padx=(0, 6))

    is_selected = selected_record_id is not None
    normal_state = "normal" if is_selected else "disabled"

    tk.Button(action_toolbar, text="👁 View", command=lambda: open_detail_popup(selected_record_id) if is_selected else None, bg=ACCENT, fg="white", relief="flat", font=("Segoe UI", 9, "bold"), activebackground=ACCENT_DARK, activeforeground="white", state=normal_state).pack(side="left", padx=4, ipadx=8, ipady=3)
    tk.Button(action_toolbar, text="✏ Edit", command=lambda: open_form_popup("Edit", selected_record_id) if is_selected else None, bg=BG_CARD, fg=TEXT_MAIN, relief="flat", font=("Segoe UI", 9, "bold"), activebackground=BG_BORDER, activeforeground=TEXT_MAIN, state=normal_state).pack(side="left", padx=4, ipadx=8, ipady=3)
    tk.Button(action_toolbar, text="🗑 Delete", command=lambda: confirm_delete(selected_record_id) if is_selected else None, bg=DANGER, fg="white", relief="flat", font=("Segoe UI", 9, "bold"), activebackground=ACCENT_DARK, activeforeground="white", state=normal_state).pack(side="left", padx=4, ipadx=8, ipady=3)
    tk.Button(action_toolbar,text="❌ Deselect",command=clear_selection,bg=BG_INPUT,fg=TEXT_MUTED,relief="flat",font=("Segoe UI", 9),activebackground=BG_BORDER,activeforeground=TEXT_MAIN,state=normal_state).pack(side="left", padx=(8, 0), ipadx=6, ipady=3)

def clear_selection():
    global selected_record_id
    selected_record_id = None
    update_action_toolbar_state()
    highlight_selected_card()

def highlight_selected_card():
    for rec_id, card_info in card_widgets_map.items():
        frame = card_info["frame"]
        accent = card_info["accent"]
        if rec_id == selected_record_id:
            frame.configure(highlightbackground=ACCENT, highlightthickness=2)
            accent.configure(bg=ACCENT)
        else:
            frame.configure(highlightbackground=BG_BORDER, highlightthickness=1)
            accent.configure(bg=BG_BORDER)

def select_card(record_id):
    global selected_record_id
    selected_record_id = record_id
    update_action_toolbar_state()
    highlight_selected_card()

def category_count(category):
    global current_user
    connection = get_db_connection()
    cursor = connection.cursor()
    table = CATEGORY_CONFIG[category]["table"]
    user_id = current_user["id"] if isinstance(current_user, dict) else current_user
    
    cursor.execute(f"SELECT COUNT(*) AS total FROM {table} WHERE user_id = %s", (user_id,))
    row = cursor.fetchone()
    connection.close()
    return int(row[0] if row and row[0] is not None else 0)

def update_sidebar_styles():
    for category, button in sidebar_buttons.items():
        if category == current_category:
            button.configure(bg=BG_INPUT, fg=TEXT_MAIN)
        else:
            button.configure(bg=BG_SIDEBAR, fg=TEXT_MUTED)

def load_category(category):
    global current_category, selected_record_id
    current_category = category
    selected_record_id = None
    config = CATEGORY_CONFIG[category]
    header_title.configure(text=config["title"])
    header_subtitle.configure(text=f"{category_count(category)} saved items")
    add_button.configure(command=lambda: open_form_popup("Add"))
    update_sidebar_styles()
    update_action_toolbar_state()
    render_records()

def get_records(category):
    global current_user 
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    table = CATEGORY_CONFIG[category]["table"]
    
    if isinstance(current_user, dict):
        user_id = current_user.get("id")
    elif isinstance(current_user, int):
        user_id = current_user
    else:
        cursor.execute("SELECT id FROM users WHERE username = %s", (str(current_user),))
        row = cursor.fetchone()
        user_id = row["id"] if row else None
    
    cursor.execute(f"SELECT * FROM {table} WHERE user_id = %s", (user_id,))
    rows = cursor.fetchall()
    connection.close()
    
    records = [normalize_record(category, row) for row in rows]
    sort_choice = sort_var.get() if sort_var else "Name (A-Z)"
    config = CATEGORY_CONFIG[category]
    title_key = config["summary"][0]

    if sort_choice == "Name (A-Z)":
        records.sort(key=lambda x: str(x.get(title_key, "")).lower())
    elif sort_choice == "Name (Z-A)":
        records.sort(key=lambda x: str(x.get(title_key, "")).lower(), reverse=True)
    elif sort_choice == "Newest First":
        records.sort(key=lambda x: int(x.get("id", 0)), reverse=True)
    elif sort_choice == "Oldest First":
        records.sort(key=lambda x: int(x.get("id", 0)))
    elif sort_choice == "ID Number":
        records.sort(key=lambda x: int(x.get("id", 0)))

    return records

def normalize_record(category, row):
    record = dict(row)
    for field in CATEGORY_CONFIG[category]["fields"]:
        key = field["key"]
        value = record.get(key)
        if key == "mobile" and not value and record.get("phone"):
            value = record.get("phone")
        if value is None:
            record[key] = ""
        elif is_secret(field) and field.get("store") == "encoded":
            record[key] = decode_text(value)
        else:
            record[key] = value
    return record

def filtered_records():
    query = search_var.get().strip().lower() if search_var else ""
    records = get_records(current_category)
    if not query:
        return records
    filtered = []
    for record in records:
        searchable = " ".join(str(value) for value in record.values() if value)
        if query in searchable.lower():
            filtered.append(record)
    return filtered

def render_records():
    global card_widgets_map
    card_widgets_map = {}

    for widget in content_frame.winfo_children():
        widget.destroy()

    records = filtered_records()
    if not records:
        empty = tk.Frame(content_frame, bg=BG_CARD, highlightthickness=1, highlightbackground=BG_BORDER)
        empty.pack(fill="both", expand=True, padx=12, pady=12)
        tk.Label(empty, text="No items found", font=("Segoe UI", 16, "bold"), bg=BG_CARD, fg=TEXT_MAIN).pack(pady=(42, 6))
        tk.Label(empty, text="Add a record or try a different search term.", font=("Segoe UI", 10), bg=BG_CARD, fg=TEXT_MUTED).pack(pady=(0, 42))
        return

    content_frame.grid_columnconfigure(0, weight=1)
    content_frame.grid_columnconfigure(1, weight=1)

    for index, record in enumerate(records):
        row = index // 2
        column = index % 2
        render_card(record, row, column)

def render_card(record, row, column):
    config = CATEGORY_CONFIG[current_category]
    title_key = config["summary"][0]
    title = record.get(title_key) or "Untitled"
    subtitle = preview_text(current_category, record)
    record_id = record["id"]

    card = tk.Frame(content_frame, bg=BG_CARD, highlightthickness=1, highlightbackground=BG_BORDER, cursor="hand2")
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
    tk.Label(icon_box, text=config["icon"], font=("Segoe UI Emoji", 18), bg="#262247", fg="#c7baff").pack(expand=True)

    text_wrap = tk.Frame(body, bg=BG_CARD)
    text_wrap.grid(row=0, column=1, sticky="ew", padx=(14, 0))
    tk.Label(text_wrap, text=title, font=("Segoe UI", 13, "bold"), bg=BG_CARD, fg=TEXT_MAIN, anchor="w").pack(anchor="w")
    tk.Label(text_wrap, text=subtitle, font=("Segoe UI", 10), bg=BG_CARD, fg=TEXT_MUTED, anchor="w").pack(anchor="w", pady=(2, 0))

    footer = tk.Frame(body, bg=BG_CARD)
    footer.grid(row=1, column=1, sticky="ew", padx=(14, 0), pady=(14, 0))
    tk.Label(footer, text=f"ID {record_id} • Click to select", bg=BG_CARD, fg=TEXT_DIM, font=("Segoe UI", 8, "bold")).pack(side="left")
    
    card_widgets_map[record_id] = {"frame": card, "accent": accent}

    def on_card_click(_event, rid=record_id):
        select_card(rid)

    for widget_item in [card, body, text_wrap, icon_box, footer]:
        widget_item.bind("<Button-1>", on_card_click)

    if record_id == selected_record_id:
        card.configure(highlightbackground=ACCENT, highlightthickness=2)
        accent.configure(bg=ACCENT)

def get_record_by_id(category, record_id):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    table = CATEGORY_CONFIG[category]["table"]
    cursor.execute(f"SELECT * FROM {table} WHERE id=%s", (record_id,))
    row = cursor.fetchone()
    connection.close()
    return normalize_record(category, row) if row else None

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
    popup.attributes('-fullscreen', True)

    def close_popup():
        popup.destroy()
        root.deiconify() 
        
    popup.protocol("WM_DELETE_WINDOW", close_popup)

    header = tk.Frame(popup, bg=BG_CARD, padx=26, pady=24)
    header.pack(fill="x")

    tk.Label(header, text=record.get(config["summary"][0]) or config["title"], font=("Segoe UI", 20, "bold"), bg=BG_CARD, fg=TEXT_MAIN).pack(anchor="w")
    tk.Label(header, text=f"Record ID {record['id']}", font=("Segoe UI", 10), bg=BG_CARD, fg=TEXT_MUTED).pack(anchor="w", pady=(3, 0))

    separator = tk.Frame(popup, bg=BG_BORDER, height=1)
    separator.pack(fill="x")

    scroll_canvas = tk.Canvas(popup, bg=BG_CARD, highlightthickness=0)
    scroll_bar = ttk.Scrollbar(popup, orient="vertical", command=scroll_canvas.yview)

    details_frame = tk.Frame(scroll_canvas, bg=BG_CARD)
    details_frame.bind("<Configure>", lambda _event: scroll_canvas.configure(scrollregion=scroll_canvas.bbox("all")))

    scroll_canvas.create_window((0, 0), window=details_frame, anchor="nw")
    scroll_canvas.configure(yscrollcommand=scroll_bar.set)

    scroll_canvas.pack(side="left", fill="both", expand=True)
    scroll_bar.pack(side="right", fill="y")

    for section_title, keys in config["sections"]:
        section_frame = tk.Frame(details_frame, bg=BG_CARD, padx=26, pady=14)
        section_frame.pack(fill="x", pady=(0, 8))

        tk.Label(section_frame, text=section_title.upper(), font=("Segoe UI", 8, "bold"), bg=BG_CARD, fg=TEXT_DIM).pack(anchor="w", pady=(0, 10))

        for key in keys:
            field = next(
                field for field in config["fields"]
                if field["key"] == key
            )
            value = record.get(key, "")
            build_readonly_row(section_frame, field, value)

    action_row = tk.Frame(popup, bg=BG_CARD, padx=24, pady=18)
    action_row.pack(fill="x", side="bottom")

    tk.Button(action_row, text="Close", command=close_popup, bg=BG_INPUT, fg=TEXT_MAIN, relief="flat", font=("Segoe UI", 10, "bold")).pack(side="left", ipadx=12, ipady=6, padx=(0, 8))
    tk.Button(action_row, text="Edit", command=lambda: switch_to_edit(popup, record_id), bg=ACCENT, fg="white", relief="flat", font=("Segoe UI", 10, "bold")).pack(side="left", padx=(0, 10), ipadx=12, ipady=6)
    tk.Button(action_row,text="Delete",command=lambda: confirm_delete(record_id, popup),bg=DANGER,fg="white",relief="flat",font=("Segoe UI", 10, "bold")).pack(side="right", ipadx=12, ipady=6, padx=(8, 0))

def build_readonly_row(parent, field, value):
    row = tk.Frame(parent, bg=BG_CARD)
    row.pack(fill="x", pady=(0, 10))
    tk.Label(row, text=field["label"].upper(), font=("Segoe UI", 8, "bold"), bg=BG_CARD, fg=TEXT_MUTED).pack(anchor="w", pady=(0, 4))

    if is_multiline(field):
        box = create_text(row, value=value or "-", height=4)
        box.configure(state="disabled")
        box.pack(fill="x")
        return

    if is_secret(field):
        value_row = tk.Frame(row, bg=BG_CARD)
        value_row.pack(fill="x")
        value_row.grid_columnconfigure(1, weight=1)
        reveal_state = {"shown": False}

        entry_value = mask_value(value)
        entry = create_entry(value_row, value=entry_value, readonly=True)
        entry.grid(row=0, column=1, sticky="ew", ipady=7)

        def toggle_secret():
            reveal_state["shown"] = not reveal_state["shown"]
            entry.configure(state="normal")
            entry.delete(0, "end")
            entry.insert(0, value if reveal_state["shown"] else mask_value(value))
            entry.configure(state="readonly")
            toggle_button.configure(text="👁 Hide" if reveal_state["shown"] else "👁 View")

        toggle_button = tk.Button(value_row, text="👁 View", command=toggle_secret, bg=BG_INPUT, fg=TEXT_MAIN, activebackground=BG_BORDER, activeforeground=TEXT_MAIN, relief="flat", font=("Segoe UI", 9, "bold"))
        toggle_button.grid(row=0, column=0, padx=(0, 8), ipadx=8, ipady=4, sticky="w")

        copy_button = tk.Button(value_row, text="Copy", command=lambda text=value: copy_to_clipboard(text), bg=BG_CARD, fg=TEXT_MAIN, activebackground=BG_CARD, activeforeground=TEXT_MAIN, relief="flat", font=("Segoe UI", 9, "bold"))
        copy_button.grid(row=0, column=2, padx=(8, 0), ipadx=8, ipady=4, sticky="e")
        return

    value_row = tk.Frame(row, bg=BG_CARD)
    value_row.pack(fill="x")
    entry = create_entry(value_row, value=value or "-", readonly=True)
    entry.pack(fill="x", ipady=7)

def copy_to_clipboard(value):
    if not value:
        return
    root.clipboard_clear()
    root.clipboard_append(value)
    root.update()
    messagebox.showinfo("CredVault", "Copied to clipboard.")

def switch_to_edit(popup, record_id):
    popup.destroy()
    open_form_popup("Edit", record_id)

def confirm_delete(record_id, popup=None):
    if not messagebox.askyesno("CredVault", "Delete this item?"):
        return
    delete_record(record_id)
    if popup is not None:
        popup.destroy()
        root.deiconify()
        
def delete_record(record_id):
    global selected_record_id
    connection = get_db_connection()
    cursor = connection.cursor()
    table = CATEGORY_CONFIG[current_category]["table"]
    cursor.execute(f"DELETE FROM {table} WHERE id=%s", (record_id,))
    connection.commit()
    connection.close()
    if selected_record_id == record_id:
        selected_record_id = None
    update_action_toolbar_state()
    render_records()
    header_subtitle.configure(text=f"{category_count(current_category)} saved items")

def field_widget(parent, field, value=""):
    tk.Label(parent, text=field["label"].upper(), font=("Segoe UI", 8, "bold"), bg=BG_CARD, fg=TEXT_MUTED).pack(anchor="w", pady=(12, 4))

    if is_multiline(field):
        text = create_text(parent, value=value)
        text.pack(fill="x", ipady=6)
        return text

    if is_secret(field):
        row = tk.Frame(parent, bg=BG_CARD)
        row.pack(fill="x")
        row.grid_columnconfigure(1, weight=1)
        toggle_state = {"shown": False}
        entry = create_entry(row, value=value, show="*", width=1)
        entry.grid(row=0, column=1, sticky="ew", ipady=8)

        def toggle_show():
            toggle_state["shown"] = not toggle_state["shown"]
            entry.configure(show="" if toggle_state["shown"] else "*")
            toggle_button.configure(text="👁 Hide" if toggle_state["shown"] else "👁 View")

        toggle_button = tk.Button(row,text="👁 View",command=toggle_show,bg=BG_INPUT,fg=TEXT_MAIN,relief="flat",font=("Segoe UI", 9, "bold"))
        toggle_button.grid(row=0, column=0, padx=(0, 8), ipadx=8, ipady=4)

        if field["key"] in ("password", "net_banking_password"):
            def generate_into_entry():
                password = pass_gen()
                entry.delete(0, tk.END)
                entry.insert(0, password)

            pass_btn = tk.Button(row,text="🔑",command=generate_into_entry,bg=BG_INPUT,fg=TEXT_MAIN,activebackground=BG_BORDER,activeforeground=TEXT_MAIN,relief="flat",font=("Segoe UI", 9, "bold"))
            pass_btn.grid(row=0,column=2,padx=(8, 0),ipadx=8,ipady=4)
        return entry

    row = tk.Frame(parent, bg=BG_CARD)
    row.pack(fill="x")
    entry = create_entry(row, value=value)
    entry.pack(fill="x", ipady=8)
    return entry

def open_form_popup(mode, record_id=None):
    config = CATEGORY_CONFIG[current_category]
    record = get_record_by_id(current_category, record_id) if record_id else {}

    root.withdraw() 

    popup = tk.Toplevel(root)
    popup.title(f"{mode} {config['singular']}")
    popup.attributes('-fullscreen',True)
    popup.configure(bg=BG_CARD)

    def close_form():
        popup.destroy()
        root.deiconify()

    popup.protocol("WM_DELETE_WINDOW", close_form)

    header = tk.Frame(popup, bg=BG_CARD, padx=26, pady=22)
    header.pack(fill="x")
    tk.Label(header, text=f"{mode} {config['title']}", font=("Segoe UI", 20, "bold"), bg=BG_CARD, fg=TEXT_MAIN).pack(anchor="w")
    tk.Label(header, text="Use the form below to store secure information.", font=("Segoe UI", 10), bg=BG_CARD, fg=TEXT_MUTED).pack(anchor="w", pady=(4, 0))

    separator = tk.Frame(popup, bg=BG_BORDER, height=1)
    separator.pack(fill="x")

    scroll_canvas = tk.Canvas(popup, bg=BG_CARD, highlightthickness=0)
    scroll_bar = ttk.Scrollbar(popup, orient="vertical", command=scroll_canvas.yview)
    form_frame = tk.Frame(scroll_canvas, bg=BG_CARD, padx=26, pady=20)
    
    form_frame.bind("<Configure>", lambda _event: scroll_canvas.configure(scrollregion=scroll_canvas.bbox("all")))
    scroll_canvas.create_window((0, 0), window=form_frame, anchor="nw")
    scroll_canvas.configure(yscrollcommand=scroll_bar.set)
    
    scroll_canvas.pack(side="left", fill="both", expand=True)
    scroll_bar.pack(side="right", fill="y")

    widgets = {}
    for section_title, keys in config["sections"]:
        section = tk.Frame(form_frame, bg=BG_CARD)
        section.pack(fill="x", pady=(0, 12))
        tk.Label(section, text=section_title.upper(), font=("Segoe UI", 8, "bold"), bg=BG_CARD, fg=TEXT_DIM).pack(anchor="w", pady=(0, 8))
        
        section_fields = tk.Frame(section, bg=BG_CARD)
        section_fields.pack(fill="x")
        for key in keys:
            field = next(field for field in config["fields"] if field["key"] == key)
            widgets[key] = field_widget(section_fields, field, record.get(key, "") if record else "")

    def save_record():
        global current_user
        
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        
        if isinstance(current_user, dict):
            user_id = current_user.get("id")
        elif isinstance(current_user, int):
            user_id = current_user
        else:
            cursor.execute("SELECT id FROM users WHERE username = %s", (str(current_user),))
            row = cursor.fetchone()
            user_id = row["id"] if row else None

        payload = []
        for field in config["fields"]:
            widget = widgets[field["key"]]
            if is_multiline(field):
                value = widget.get("1.0", "end").strip()
            else:
                value = widget.get().strip()
            if field.get("store") == "encoded":
                value = encode_text(value)
            payload.append(value)

        table = config["table"]
        
        if mode == "Add":
            columns = "user_id, " + ", ".join(field["key"] for field in config["fields"])
            placeholders = "%s, " + ", ".join(["%s"] * len(config["fields"]))
            cursor.execute(f"INSERT INTO {table} ({columns}) VALUES ({placeholders})", [user_id] + payload)
        else:
            assignments = ", ".join(f"{field['key']}=%s" for field in config["fields"])
            cursor.execute(f"UPDATE {table} SET {assignments} WHERE id=%s AND user_id=%s", payload + [record_id, user_id])

        connection.commit()
        connection.close()
        popup.destroy()
        root.deiconify() 
        
        render_records()
        header_subtitle.configure(text=f"{category_count(current_category)} saved items")

    action_row = tk.Frame(popup, bg=BG_CARD, padx=24, pady=18)
    action_row.pack(fill="x", side="bottom")
    
    tk.Button(action_row, text="Cancel", command=close_form, bg=BG_INPUT, fg=TEXT_MAIN, relief="flat", font=("Segoe UI", 10, "bold")).pack(side="left", ipadx=12, ipady=6)

    right_buttons = tk.Frame(action_row, bg=BG_CARD)
    right_buttons.pack(side="right")

    tk.Button(right_buttons, text="Save Item", command=save_record, bg=ACCENT, fg="white", activebackground=ACCENT_DARK, activeforeground="white", relief="flat", font=("Segoe UI", 10, "bold"), padx=16).pack(side="right", ipadx=12, ipady=6)

    if mode == "Edit":
        tk.Button(right_buttons, text="Delete", command=lambda: confirm_delete(record_id, popup), bg=DANGER, fg="white", relief="flat", font=("Segoe UI", 10, "bold")).pack(side="right", ipadx=12, ipady=6, padx=(0, 12))

if __name__ == "__main__":
    setup_database()
    root = tk.Tk()
    root.title("CredVault")
    root.attributes("-fullscreen", True)
    root.minsize(1100, 700)
    root.configure(bg=BG_MAIN)
    show_login_screen()
    root.mainloop()
