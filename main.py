import sqlite3
import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pathlib import Path

DB_PATH = "fruit_shop.db"
app = FastAPI(title="水果商店管理系统")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS fruits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            price REAL NOT NULL,
            stock INTEGER NOT NULL DEFAULT 0,
            description TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fruit_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            total_price REAL NOT NULL,
            customer_name TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (fruit_id) REFERENCES fruits(id)
        );
    """)
    conn.commit()
    conn.close()

init_db()

class FruitIn(BaseModel):
    name: str
    price: float
    stock: int = 0
    description: str = ""

class FruitUpdate(BaseModel):
    price: float | None = None
    stock: int | None = None
    description: str | None = None

class OrderIn(BaseModel):
    fruit_id: int
    quantity: int
    customer_name: str

@app.get("/api")
def home():
    return {"msg": "水果商店管理系统后端启动成功"}

@app.get("/api/fruits")
def list_fruits():
    conn = get_db()
    rows = conn.execute("SELECT * FROM fruits ORDER BY id").fetchall()
    conn.close()
    return [dict(r) for r in rows]

@app.post("/api/fruits")
def add_fruit(fruit: FruitIn):
    conn = get_db()
    try:
        cur = conn.execute(
            "INSERT INTO fruits (name, price, stock, description) VALUES (?, ?, ?, ?)",
            (fruit.name, fruit.price, fruit.stock, fruit.description)
        )
        conn.commit()
        new_id = cur.lastrowid
        row = conn.execute("SELECT * FROM fruits WHERE id = ?", (new_id,)).fetchone()
        return dict(row)
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="水果名称已存在")
    finally:
        conn.close()

@app.put("/api/fruits/{fruit_id}")
def update_fruit(fruit_id: int, update: FruitUpdate):
    conn = get_db()
    row = conn.execute("SELECT * FROM fruits WHERE id = ?", (fruit_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="水果不存在")
    data = dict(row)
    if update.price is not None:
        data["price"] = update.price
    if update.stock is not None:
        data["stock"] = update.stock
    if update.description is not None:
        data["description"] = update.description
    conn.execute(
        "UPDATE fruits SET price=?, stock=?, description=? WHERE id=?",
        (data["price"], data["stock"], data["description"], fruit_id)
    )
    conn.commit()
    row = conn.execute("SELECT * FROM fruits WHERE id = ?", (fruit_id,)).fetchone()
    conn.close()
    return dict(row)

@app.delete("/api/fruits/{fruit_id}")
def delete_fruit(fruit_id: int):
    conn = get_db()
    row = conn.execute("SELECT * FROM fruits WHERE id = ?", (fruit_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="水果不存在")
    conn.execute("DELETE FROM fruits WHERE id = ?", (fruit_id,))
    conn.execute("DELETE FROM orders WHERE fruit_id = ?", (fruit_id,))
    conn.commit()
    conn.close()
    return {"msg": "删除成功"}

@app.post("/api/orders")
def place_order(order: OrderIn):
    conn = get_db()
    fruit = conn.execute("SELECT * FROM fruits WHERE id = ?", (order.fruit_id,)).fetchone()
    if not fruit:
        conn.close()
        raise HTTPException(status_code=404, detail="水果不存在")
    fruit = dict(fruit)
    if fruit["stock"] < order.quantity:
        conn.close()
        raise HTTPException(status_code=400, detail=f"库存不足，当前库存: {fruit['stock']}")
    total_price = round(fruit["price"] * order.quantity, 2)
    conn.execute(
        "INSERT INTO orders (fruit_id, quantity, total_price, customer_name) VALUES (?, ?, ?, ?)",
        (order.fruit_id, order.quantity, total_price, order.customer_name)
    )
    conn.execute(
        "UPDATE fruits SET stock = stock - ? WHERE id = ?",
        (order.quantity, order.fruit_id)
    )
    conn.commit()
    row = conn.execute("SELECT * FROM orders WHERE id = (SELECT MAX(id) FROM orders)").fetchone()
    conn.close()
    return dict(row)

@app.get("/api/orders")
def list_orders():
    conn = get_db()
    rows = conn.execute("""
        SELECT o.*, f.name AS fruit_name
        FROM orders o
        JOIN fruits f ON o.fruit_id = f.id
        ORDER BY o.id DESC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]

html_path = Path(__file__).parent / "templates" / "index.html"

@app.get("/", response_class=HTMLResponse)
def serve_frontend():
    return HTMLResponse(html_path.read_text(encoding="utf-8"))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app="main:app", host="127.0.0.1", port=8000, reload=True)
