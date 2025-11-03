from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional
import os
import motor.motor_asyncio

MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "marketdb")
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")

app = FastAPI(title="Market API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in CORS_ORIGINS if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

client = motor.motor_asyncio.AsyncIOMotorClient(MONGO_URL)
db = client[DB_NAME]

class ProductIn(BaseModel):
    sku: str
    name: str
    price: float
    image: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    stock: int = 0

class Product(ProductIn):
    id: str = Field(default_factory=str)

class CartItem(BaseModel):
    sku: str
    qty: int = 1

class OrderIn(BaseModel):
    name: str
    phone: str
    city: Optional[str] = None
    address: Optional[str] = None
    method: str
    items: List[CartItem]

@app.get("/api/health")
async def health():
    return {"status": "ok"}

@app.get("/api/products", response_model=List[Product])
async def list_products(category: Optional[str] = None):
    q = {}
    if category:
        q["category"] = category
    cur = db.products.find(q)
    out = []
    async for doc in cur:
        doc["id"] = str(doc.get("_id"))
        out.append(Product(**{k: v for k, v in doc.items() if k != "_id"}))
    return out

@app.post("/api/products", response_model=Product)
async def create_product(p: ProductIn):
    doc = p.dict()
    await db.products.insert_one(doc)
    doc["id"] = str(doc.get("_id", ""))
    return Product(**{k: v for k, v in doc.items() if k != "_id"})

@app.post("/api/orders")
async def create_order(order: OrderIn):
    data = order.dict()
    await db.orders.insert_one(data)
    return {"ok": True}