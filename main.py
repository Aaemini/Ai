from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from pathlib import Path
from datetime import datetime, timedelta
import sqlite3, hashlib, secrets, os

BASE = Path(__file__).parent
DB = BASE / "dukaan_v2.db"
app = FastAPI(title="Smart Dukaan AI V2 Offline")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")

def connect():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def pw_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 240000).hex()
    return salt + "$" + digest

def pw_ok(password, stored):
    try:
        salt, digest = stored.split("$", 1)
        return secrets.compare_digest(pw_hash(password, salt).split("$", 1)[1], digest)
    except Exception:
        return False

def init():
    with connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(
          id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL,
          password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('owner','staff'))
        );
        CREATE TABLE IF NOT EXISTS sessions(
          token TEXT PRIMARY KEY, user_id INTEGER NOT NULL, expires_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS products(
          id INTEGER PRIMARY KEY, name TEXT NOT NULL, barcode TEXT UNIQUE,
          unit TEXT NOT NULL DEFAULT 'piece', price REAL NOT NULL DEFAULT 0,
          stock REAL NOT NULL DEFAULT 0, low_stock REAL NOT NULL DEFAULT 5
        );
        CREATE TABLE IF NOT EXISTS customers(
          id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, phone TEXT DEFAULT '',
          balance REAL NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS entries(
          id INTEGER PRIMARY KEY, kind TEXT NOT NULL, description TEXT NOT NULL,
          amount REAL NOT NULL, customer TEXT DEFAULT '', created_at TEXT NOT NULL,
          user TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS stock_log(
          id INTEGER PRIMARY KEY, product_id INTEGER NOT NULL, delta REAL NOT NULL,
          reason TEXT NOT NULL, created_at TEXT NOT NULL, user TEXT NOT NULL
        );
        """)
        if not c.execute("SELECT 1 FROM users LIMIT 1").fetchone():
            c.execute("INSERT INTO users(username,password_hash,role) VALUES(?,?,?)",
                      ("owner", pw_hash("ChangeMe123!"), "owner"))
init()

def current_user(request: Request):
    token = request.cookies.get("sd_session")
    if not token:
        raise HTTPException(401, "पहले login करें")
    with connect() as c:
        row = c.execute("""SELECT users.username,users.role FROM sessions
          JOIN users ON users.id=sessions.user_id
          WHERE sessions.token=? AND sessions.expires_at>?""",
          (token, datetime.now().isoformat())).fetchone()
    if not row:
        raise HTTPException(401, "Session समाप्त। दोबारा login करें।")
    return dict(row)

def owner(user=Depends(current_user)):
    if user["role"] != "owner":
        raise HTTPException(403, "यह सुविधा केवल मालिक के लिए है")
    return user

class LoginIn(BaseModel):
    username: str
    password: str

class UserIn(BaseModel):
    username: str = Field(min_length=3, max_length=40)
    password: str = Field(min_length=8, max_length=100)
    role: str = "staff"

class ProductIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    barcode: str = ""
    unit: str = "piece"
    price: float = Field(ge=0)
    stock: float = Field(ge=0)
    low_stock: float = Field(ge=0, default=5)

class EntryIn(BaseModel):
    kind: str
    description: str
    amount: float = Field(ge=0)
    customer: str = ""

class StockIn(BaseModel):
    delta: float
    reason: str = "manual adjustment"

@app.get("/")
def home():
    return FileResponse(BASE / "static" / "index.html")

@app.post("/api/login")
def login(data: LoginIn, request: Request):
    with connect() as c:
        u = c.execute("SELECT * FROM users WHERE username=?", (data.username,)).fetchone()
        if not u or not pw_ok(data.password, u["password_hash"]):
            raise HTTPException(401, "गलत username या password")
        token = secrets.token_urlsafe(32)
        expires = (datetime.now() + timedelta(days=1)).isoformat()
        c.execute("INSERT INTO sessions(token,user_id,expires_at) VALUES(?,?,?)",
                  (token, u["id"], expires))
    from fastapi.responses import JSONResponse
    r = JSONResponse({"ok": True, "username": u["username"], "role": u["role"]})
    r.set_cookie("sd_session", token, httponly=True, samesite="strict", max_age=86400)
    return r

@app.post("/api/logout")
def logout(request: Request):
    token = request.cookies.get("sd_session")
    if token:
        with connect() as c: c.execute("DELETE FROM sessions WHERE token=?", (token,))
    from fastapi.responses import JSONResponse
    r = JSONResponse({"ok": True}); r.delete_cookie("sd_session"); return r

@app.get("/api/me")
def me(user=Depends(current_user)): return user

@app.get("/api/users")
def users(user=Depends(owner)):
    with connect() as c:
        return [dict(x) for x in c.execute("SELECT id,username,role FROM users ORDER BY id")]

@app.post("/api/users")
def add_user(data: UserIn, user=Depends(owner)):
    if data.role not in ("staff", "owner"): raise HTTPException(400, "अमान्य role")
    try:
        with connect() as c:
            cur = c.execute("INSERT INTO users(username,password_hash,role) VALUES(?,?,?)",
                            (data.username, pw_hash(data.password), data.role))
            return {"ok": True, "id": cur.lastrowid}
    except sqlite3.IntegrityError:
        raise HTTPException(409, "यह username पहले से मौजूद है")

@app.get("/api/products")
def products(user=Depends(current_user)):
    with connect() as c:
        return [dict(x) for x in c.execute("SELECT * FROM products ORDER BY name")]

@app.post("/api/products")
def add_product(data: ProductIn, user=Depends(current_user)):
    try:
        with connect() as c:
            cur = c.execute("""INSERT INTO products(name,barcode,unit,price,stock,low_stock)
              VALUES(?,?,?,?,?,?)""",
              (data.name, data.barcode or None, data.unit, data.price, data.stock, data.low_stock))
            c.execute("INSERT INTO stock_log(product_id,delta,reason,created_at,user) VALUES(?,?,?,?,?)",
                      (cur.lastrowid, data.stock, "opening stock", datetime.now().isoformat(), user["username"]))
            return {"ok": True, "id": cur.lastrowid}
    except sqlite3.IntegrityError: raise HTTPException(409, "Barcode पहले से मौजूद है")

@app.post("/api/stock/{pid}")
def stock_change(pid: int, data: StockIn, user=Depends(current_user)):
    with connect() as c:
        row = c.execute("SELECT stock FROM products WHERE id=?", (pid,)).fetchone()
        if not row: raise HTTPException(404, "सामान नहीं मिला")
        if row["stock"] + data.delta < 0: raise HTTPException(400, "स्टॉक पर्याप्त नहीं")
        c.execute("UPDATE products SET stock=stock+? WHERE id=?", (data.delta, pid))
        c.execute("INSERT INTO stock_log(product_id,delta,reason,created_at,user) VALUES(?,?,?,?,?)",
                  (pid, data.delta, data.reason, datetime.now().isoformat(), user["username"]))
    return {"ok": True}

@app.post("/api/entries")
def add_entry(data: EntryIn, user=Depends(current_user)):
    if data.kind not in ("sale","purchase","credit","payment","expense"):
        raise HTTPException(400, "अमान्य entry type")
    with connect() as c:
        c.execute("INSERT INTO entries(kind,description,amount,customer,created_at,user) VALUES(?,?,?,?,?,?)",
                  (data.kind, data.description, data.amount, data.customer,
                   datetime.now().isoformat(timespec="seconds"), user["username"]))
        # Customer balance convention: credit increases due; payment decreases due.
        if data.customer and data.kind in ("credit","payment"):
            c.execute("INSERT OR IGNORE INTO customers(name) VALUES(?)", (data.customer,))
            change = data.amount if data.kind == "credit" else -data.amount
            c.execute("UPDATE customers SET balance=balance+? WHERE name=?", (change, data.customer))
    return {"ok": True}

@app.get("/api/entries")
def entries(user=Depends(current_user)):
    with connect() as c:
        return [dict(x) for x in c.execute("SELECT * FROM entries ORDER BY id DESC LIMIT 150")]

@app.get("/api/customers")
def customers(user=Depends(current_user)):
    with connect() as c:
        return [dict(x) for x in c.execute("SELECT * FROM customers ORDER BY name")]

@app.get("/api/summary")
def summary(user=Depends(current_user)):
    with connect() as c:
        def total(kind):
            return c.execute("SELECT COALESCE(SUM(amount),0) n FROM entries WHERE kind=?", (kind,)).fetchone()["n"]
        return {"sales":total("sale"),"purchases":total("purchase"),"credit":total("credit"),
          "expenses":total("expense"),
          "low_stock":c.execute("SELECT COUNT(*) n FROM products WHERE stock<=low_stock").fetchone()["n"],
          "products":c.execute("SELECT COUNT(*) n FROM products").fetchone()["n"]}

@app.get("/api/alerts")
def alerts(user=Depends(current_user)):
    with connect() as c:
        return [dict(x) for x in c.execute("SELECT * FROM products WHERE stock<=low_stock ORDER BY stock")]

@app.get("/api/stock-log")
def stock_log(user=Depends(owner)):
    with connect() as c:
        return [dict(x) for x in c.execute("""SELECT stock_log.*,products.name FROM stock_log
          JOIN products ON products.id=stock_log.product_id ORDER BY stock_log.id DESC LIMIT 200""")]

@app.get("/api/camera-info")
def camera_info(user=Depends(owner)):
    return {"message":"CCTV connection requires a camera/NVR RTSP or ONVIF stream URL and a local video relay. Do not expose camera credentials publicly.",
            "supported_setup":"RTSP/ONVIF compatible camera or NVR"}
