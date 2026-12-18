from pydantic import BaseModel, Field


class ProductOut(BaseModel):
    id: int
    name: str
    category: str
    price: float
    stock: int
    unit: str
    description: str


class ProductCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    category: str = Field(..., min_length=1, max_length=60)
    price: float = Field(..., ge=0)
    stock: int = Field(..., ge=0)
    unit: str = Field(default="pack", max_length=30)
    description: str = Field(default="", max_length=300)


class OrderItemIn(BaseModel):
    product_id: int = Field(..., gt=0)
    quantity: int = Field(..., gt=0, le=50)


class OrderCreate(BaseModel):
    student_name: str = Field(..., min_length=1, max_length=120)
    room_number: str = Field(..., min_length=1, max_length=40)
    phone: str = Field(..., min_length=5, max_length=30)
    payment_method: str = Field(default="Room Ledger", max_length=40)
    items: list[OrderItemIn] = Field(..., min_length=1)


class OrderItemOut(BaseModel):
    product_id: int
    product_name: str
    quantity: int
    unit_price: float


class OrderOut(BaseModel):
    id: int
    student_name: str
    room_number: str
    phone: str
    payment_method: str
    total_amount: float
    status: str
    created_at: str
    items: list[OrderItemOut]