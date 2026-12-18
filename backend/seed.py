from backend.database import get_connection

SAMPLE_PRODUCTS = [
    ("Masala Instant Noodles", "Snacks", 25.0, 40, "pack", "Quick late-night study bowl."),
    ("Electrolyte Hydration Drink", "Beverages", 45.0, 30, "bottle", "Chilled citrus recovery drink."),
    ("Roasted Trail Mix", "Snacks", 80.0, 22, "pouch", "Almonds, cashews, raisins & seeds."),
    ("Cold Brew Coffee Can", "Beverages", 65.0, 28, "can", "Unsweetened espresso for exams."),
    ("Microfiber Bath Towel", "Essentials", 220.0, 15, "piece", "Fast-drying hostel laundry essential."),
    ("3-Socket Surge Strip", "Electronics", 490.0, 12, "unit", "Safe desk charging with overload guard."),
    ("A4 Ruled Spiral Notebook", "Stationery", 95.0, 35, "book", "200 GSM pages for lecture notes."),
    ("Herbal Green Tea Box", "Beverages", 140.0, 18, "box", "25 tea bags for calm evenings."),
]


def seed_products() -> None:
    with get_connection() as conn:
        count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        if count == 0:
            conn.executemany(
                """
                INSERT INTO products (name, category, price, stock, unit, description)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                SAMPLE_PRODUCTS,
            )