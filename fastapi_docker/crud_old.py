# crud.py - Clean FastAPI with PostgreSQL
import os
from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Numeric, DateTime, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

# ==========================================
# 1️⃣ Database Configuration
# ==========================================
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_NAME = os.getenv('DB_NAME', 'ecom_db')
DB_USER = os.getenv('DB_USER', 'ecom_user')
DB_PASSWORD = os.getenv('DB_PASSWORD', 'ecom_password')
DB_PORT = os.getenv('DB_PORT', '5432')

DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# Create engine
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# ==========================================
# 2️⃣ SQLAlchemy Models
# ==========================================
class User(Base):
    __tablename__ = "auth_user"  # Django's user table
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(150), unique=True, nullable=False)
    first_name = Column(String(150))
    last_name = Column(String(150))
    email = Column(String(254))
    password = Column(String(128))
    is_staff = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    date_joined = Column(DateTime, default=datetime.utcnow)

class ShippingAddress(Base):
    __tablename__ = "shipping_addresses"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=True)
    shipping_full_name = Column(String(200), nullable=False)
    shipping_email = Column(String(254), nullable=False)
    shipping_address1 = Column(String(255), nullable=False)
    shipping_address2 = Column(String(255), nullable=True)
    shipping_city = Column(String(100), nullable=False)
    shipping_state = Column(String(100), nullable=True)
    shipping_zipcode = Column(String(20), nullable=True)
    shipping_country = Column(String(100), nullable=False)

class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=True)
    full_name = Column(String(200), nullable=False)
    email = Column(String(254), nullable=False)
    shipping_address = Column(String(500), nullable=False)
    amount_paid = Column(Numeric(10, 2), nullable=False)
    date_ordered = Column(DateTime, default=datetime.utcnow)
    shipped = Column(Boolean, default=False)
    date_shipped = Column(DateTime, nullable=True)

class OrderItem(Base):
    __tablename__ = "order_items"
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, nullable=False)
    product_id = Column(Integer, nullable=False)
    user_id = Column(Integer, nullable=True)
    quantity = Column(Integer, default=1)
    price = Column(Numeric(10, 2), nullable=False)

class CartItemDB(Base):
    __tablename__ = "cart_items"
    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, nullable=False)
    user_id = Column(Integer, nullable=True)
    quantity = Column(Integer, default=1)

# Create tables
Base.metadata.create_all(bind=engine)

# ==========================================
# 3️⃣ Pydantic Schemas
# ==========================================
class ShippingAddressCreate(BaseModel):
    user_id: Optional[int] = None
    shipping_full_name: str
    shipping_email: str
    shipping_address1: str
    shipping_address2: Optional[str] = None
    shipping_city: str
    shipping_state: Optional[str] = None
    shipping_zipcode: Optional[str] = None
    shipping_country: str

class ShippingAddressResponse(ShippingAddressCreate):
    id: int
    class Config:
        from_attributes = True

class OrderCreate(BaseModel):
    user_id: Optional[int] = None
    full_name: str
    email: str
    shipping_address: str
    amount_paid: float
    shipped: bool = False

class OrderResponse(OrderCreate):
    id: int
    date_ordered: datetime
    date_shipped: Optional[datetime] = None
    class Config:
        from_attributes = True

class CartItemBase(BaseModel):
    product_id: int
    user_id: Optional[int] = None
    quantity: int

class CartItemResponse(CartItemBase):
    id: int
    class Config:
        from_attributes = True

# ==========================================
# 4️⃣ Initialize FastAPI
# ==========================================
app = FastAPI(title="🛍️ E-commerce FastAPI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ==========================================
# 5️⃣ API Endpoints
# ==========================================

@app.get("/")
def read_root():
    return {"message": "FastAPI E-commerce API", "status": "running"}

# Shipping Address Endpoints
@app.post("/shipping_addresses/", response_model=ShippingAddressResponse)
def create_shipping_address(address: ShippingAddressCreate, db: Session = Depends(get_db)):
    new_address = ShippingAddress(**address.dict())
    db.add(new_address)
    db.commit()
    db.refresh(new_address)
    return new_address

@app.get("/shipping_addresses/{address_id}", response_model=ShippingAddressResponse)
def get_shipping_address(address_id: int, db: Session = Depends(get_db)):
    address = db.query(ShippingAddress).filter(ShippingAddress.id == address_id).first()
    if not address:
        raise HTTPException(status_code=404, detail="Shipping address not found")
    return address

@app.get("/shipping_addresses/", response_model=List[ShippingAddressResponse])
def get_all_shipping_addresses(db: Session = Depends(get_db)):
    return db.query(ShippingAddress).all()

@app.put("/shipping_addresses/{address_id}", response_model=ShippingAddressResponse)
def update_shipping_address(address_id: int, updated_address: ShippingAddressCreate, db: Session = Depends(get_db)):
    address = db.query(ShippingAddress).filter(ShippingAddress.id == address_id).first()
    if not address:
        raise HTTPException(status_code=404, detail="Shipping address not found")
    for key, value in updated_address.dict().items():
        setattr(address, key, value)
    db.commit()
    db.refresh(address)
    return address

@app.delete("/shipping_addresses/{address_id}")
def delete_shipping_address(address_id: int, db: Session = Depends(get_db)):
    address = db.query(ShippingAddress).filter(ShippingAddress.id == address_id).first()
    if not address:
        raise HTTPException(status_code=404, detail="Shipping address not found")
    db.delete(address)
    db.commit()
    return {"message": f"Shipping address {address_id} deleted successfully"}

# Order Endpoints
@app.post("/orders/", response_model=OrderResponse)
def create_order(order: OrderCreate, db: Session = Depends(get_db)):
    new_order = Order(**order.dict())
    db.add(new_order)
    db.commit()
    db.refresh(new_order)
    return new_order

@app.get("/orders/{order_id}", response_model=OrderResponse)
def get_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

@app.get("/orders/", response_model=List[OrderResponse])
def get_all_orders(db: Session = Depends(get_db)):
    return db.query(Order).all()

@app.put("/orders/{order_id}", response_model=OrderResponse)
def update_order(order_id: int, updated_order: OrderCreate, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    for key, value in updated_order.dict().items():
        setattr(order, key, value)
    db.commit()
    db.refresh(order)
    return order

@app.delete("/orders/{order_id}")
def delete_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    db.delete(order)
    db.commit()
    return {"message": f"Order {order_id} deleted successfully"}

# Cart Endpoints
@app.post("/cart/add", response_model=CartItemResponse)
def add_to_cart(item: CartItemBase, db: Session = Depends(get_db)):
    cart_item = db.query(CartItemDB).filter(
        CartItemDB.product_id == item.product_id,
        CartItemDB.user_id == item.user_id
    ).first()

    if cart_item:
        cart_item.quantity += item.quantity
    else:
        cart_item = CartItemDB(**item.dict())
        db.add(cart_item)
    
    db.commit()
    db.refresh(cart_item)
    return cart_item

@app.put("/cart/update", response_model=CartItemResponse)
def update_cart(item: CartItemBase, db: Session = Depends(get_db)):
    cart_item = db.query(CartItemDB).filter(
        CartItemDB.product_id == item.product_id,
        CartItemDB.user_id == item.user_id
    ).first()

    if not cart_item:
        raise HTTPException(status_code=404, detail="Cart item not found")

    cart_item.quantity = item.quantity
    db.commit()
    db.refresh(cart_item)
    return cart_item

@app.delete("/cart/delete/{product_id}")
def delete_cart_item(product_id: int, user_id: Optional[int] = None, db: Session = Depends(get_db)):
    cart_item = db.query(CartItemDB).filter(
        CartItemDB.product_id == product_id,
        CartItemDB.user_id == user_id
    ).first()

    if not cart_item:
        raise HTTPException(status_code=404, detail="Cart item not found")

    db.delete(cart_item)
    db.commit()
    return {"message": f"Product {product_id} removed from cart"}

@app.get("/cart/view", response_model=List[CartItemResponse])
def view_cart(user_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(CartItemDB)
    if user_id is not None:
        query = query.filter(CartItemDB.user_id == user_id)
    
    cart_items = query.all()
    return cart_items

@app.get("/cart/", response_model=List[CartItemResponse])
def get_all_cart(db: Session = Depends(get_db)):
    return db.query(CartItemDB).all()