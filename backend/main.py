from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.database import get_connection, init_db
from backend.models import OrderCreate, OrderItemOut, OrderOut, ProductCreate, ProductOut
from backend.seed import seed_products

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"


class RestockIn(BaseModel):
    add_stock: int = Field(..., gt=0, le=500)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    seed_products()
    yield


app = FastAPI(title="Hostel Smart Mart API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.api_route("/", methods=["GET", "HEAD"])
def serve_index() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/api/products", response_model=list[ProductOut])
def list_products(
    category: str | None = Query(default=None),
    q: str | None = Query(default=None),
):
    query = "SELECT * FROM products WHERE 1=1"
    params: list[object] = []

    if category and category.lower() != "all":
        query += " AND LOWER(category) = LOWER(?)"
        params.append(category.strip())

    if q:
        query += " AND (LOWER(name) LIKE ? OR LOWER(description) LIKE ?)"
        pattern = f"%{q.strip().lower()}%"
        params.extend([pattern, pattern])

    query += " ORDER BY category, name"

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(r) for r in rows]


@app.post("/api/products", response_model=ProductOut, status_code=201)
def create_product(payload: ProductCreate):
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO products (name, category, price, stock, unit, description)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                payload.name.strip(),
                payload.category.strip(),
                payload.price,
                payload.stock,
                payload.unit.strip(),
                payload.description.strip(),
            ),
        )
        row = conn.execute("SELECT * FROM products WHERE id = ?", (cur.lastrowid,)).fetchone()
    return dict(row)


@app.patch("/api/products/{product_id}/restock", response_model=ProductOut)
def restock_product(product_id: int, payload: RestockIn):
    with get_connection() as conn:
        existing = conn.execute(
            "SELECT id FROM products WHERE id = ?", (product_id,)
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail=f"Product {product_id} not found")

        conn.execute(
            "UPDATE products SET stock = stock + ? WHERE id = ?",
            (payload.add_stock, product_id),
        )
        row = conn.execute(
            "SELECT * FROM products WHERE id = ?", (product_id,)
        ).fetchone()
    return dict(row)


@app.post("/api/orders", response_model=OrderOut, status_code=201)
def create_order(payload: OrderCreate):
    with get_connection() as conn:
        total = 0.0
        resolved_items: list[tuple[int, str, int, float]] = []

        for item in payload.items:
            product = conn.execute(
                "SELECT id, name, price, stock FROM products WHERE id = ?",
                (item.product_id,),
            ).fetchone()
            if not product:
                raise HTTPException(status_code=404, detail=f"Product {item.product_id} not found")
            if product["stock"] < item.quantity:
                raise HTTPException(
                    status_code=409,
                    detail=f"Insufficient stock for {product['name']} (available: {product['stock']})",
                )
            unit_price = float(product["price"])
            total += unit_price * item.quantity
            resolved_items.append((product["id"], product["name"], item.quantity, unit_price))

        cur = conn.execute(
            """
            INSERT INTO orders (student_name, room_number, phone, payment_method, total_amount)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                payload.student_name.strip(),
                payload.room_number.strip(),
                payload.phone.strip(),
                payload.payment_method.strip(),
                round(total, 2),
            ),
        )
        order_id = cur.lastrowid

        for product_id, _, qty, unit_price in resolved_items:
            conn.execute(
                """
                INSERT INTO order_items (order_id, product_id, quantity, unit_price)
                VALUES (?, ?, ?, ?)
                """,
                (order_id, product_id, qty, unit_price),
            )
            conn.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ?",
                (qty, product_id),
            )

        order_row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()

    return OrderOut(
        id=order_row["id"],
        student_name=order_row["student_name"],
        room_number=order_row["room_number"],
        phone=order_row["phone"],
        payment_method=order_row["payment_method"],
        total_amount=order_row["total_amount"],
        status=order_row["status"],
        created_at=str(order_row["created_at"]),
        items=[
            OrderItemOut(product_id=pid, product_name=pname, quantity=qty, unit_price=price)
            for pid, pname, qty, price in resolved_items
        ],
    )


@app.get("/api/orders", response_model=list[OrderOut])
def list_orders():
    with get_connection() as conn:
        order_rows = conn.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 30").fetchall()
        results: list[OrderOut] = []
        for o in order_rows:
            item_rows = conn.execute(
                """
                SELECT oi.product_id, p.name AS product_name, oi.quantity, oi.unit_price
                FROM order_items oi
                JOIN products p ON p.id = oi.product_id
                WHERE oi.order_id = ?
                """,
                (o["id"],),
            ).fetchall()
            results.append(
                OrderOut(
                    id=o["id"],
                    student_name=o["student_name"],
                    room_number=o["room_number"],
                    phone=o["phone"],
                    payment_method=o["payment_method"],
                    total_amount=o["total_amount"],
                    status=o["status"],
                    created_at=str(o["created_at"]),
                    items=[OrderItemOut(**dict(ir)) for ir in item_rows],
                )
            )
    return results