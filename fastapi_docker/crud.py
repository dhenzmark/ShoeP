# crud.py - Clean FastAPI with PostgreSQL
import os
from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Numeric, DateTime, Boolean, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

# ==========================================
# 1️⃣ Database Configuration
# ==========================================
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_NAME = os.getenv('DB_NAME', 'ecommerce_db')
DB_USER = os.getenv('DB_USER', 'ecommerce_user')
DB_PASSWORD = os.getenv('DB_PASSWORD', 'ecommerce_secure_pass_123')
DB_PORT = os.getenv('DB_PORT', '5432')

DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

print(f"🔗 FastAPI Database Configuration:")
print(f"   - Host: {DB_HOST}")
print(f"   - Port: {DB_PORT}")
print(f"   - Database: {DB_NAME}")
print(f"   - User: {DB_USER}")
print(f"   - Connection URL: postgresql://{DB_USER}:***@{DB_HOST}:{DB_PORT}/{DB_NAME}")

# Create engine with connection pooling and error handling
try:
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,  # Test connections before using
        pool_size=5,
        max_overflow=10,
        echo=False  # Set to True to see SQL queries
    )
    
    # Test connection
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    print("✅ FastAPI successfully connected to PostgreSQL!")
    
except Exception as e:
    print(f"❌ FastAPI failed to connect to PostgreSQL: {e}")
    print(f"   Check if database container is running and environment variables are set correctly")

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
    __tablename__ = "payment_shippingaddress"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=True)
    # Change nullable=False to nullable=True
    shipping_full_name = Column(String(200), nullable=True) 
    shipping_email = Column(String(254), nullable=True)
    shipping_address1 = Column(String(255), nullable=True)
    shipping_address2 = Column(String(255), nullable=True)
    shipping_city = Column(String(100), nullable=True)
    shipping_state = Column(String(100), nullable=True)
    shipping_zipcode = Column(String(20), nullable=True)
    shipping_country = Column(String(100), nullable=True)

class Order(Base):
    __tablename__ = "payment_order"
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
    __tablename__ = "payment_orderitem"
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, nullable=False)
    product_id = Column(Integer, nullable=False)
    user_id = Column(Integer, nullable=True)
    quantity = Column(Integer, default=1)
    price = Column(Numeric(10, 2), nullable=False)

class CartItemDB(Base):
    __tablename__ = "cart_cartitem"
    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, nullable=False)
    user_id = Column(Integer, nullable=True)
    quantity = Column(Integer, default=1)

# Create tables
# Base.metadata.create_all(bind=engine)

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

class ShippingAddressResponse(BaseModel): # Use a separate response model
    id: int
    user_id: Optional[int] = None
    shipping_full_name: Optional[str] = None # Make Optional
    shipping_email: Optional[str] = None     # Make Optional
    shipping_address1: Optional[str] = None  # Make Optional
    shipping_address2: Optional[str] = None
    shipping_city: Optional[str] = None      # Make Optional
    shipping_state: Optional[str] = None
    shipping_zipcode: Optional[str] = None
    shipping_country: Optional[str] = None   # Make Optional
    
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
    allow_origins=[
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://ecom-django:8000",
        "http://django:8000",
        "*"  # For development - remove in production
    ],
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
    return {
        "message": "FastAPI E-commerce API",
        "status": "running",
        "database": {
            "host": DB_HOST,
            "port": DB_PORT,
            "database": DB_NAME
        }
    }

@app.get("/health")
def health_check():
    """Check if FastAPI can connect to PostgreSQL database"""
    try:
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db.close()
        return {
            "status": "healthy",
            "database": "connected",
            "host": DB_HOST,
            "database_name": DB_NAME
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "database": "disconnected",
            "error": str(e)
        }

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
# Cart Endpoints - Improved with better error handling

@app.post("/cart/add")
def add_to_cart(item: CartItemBase, db: Session = Depends(get_db)):
    """Add item to cart or update quantity if exists"""
    try:
        # Check if item already exists in cart
        cart_item = db.query(CartItemDB).filter(
            CartItemDB.product_id == item.product_id,
            CartItemDB.user_id == item.user_id
        ).first()

        if cart_item:
            # Item exists, update quantity
            cart_item.quantity += item.quantity
            action = "updated"
        else:
            # Create new cart item
            cart_item = CartItemDB(
                product_id=item.product_id,
                user_id=item.user_id,
                quantity=item.quantity
            )
            db.add(cart_item)
            action = "added"
        
        db.commit()
        db.refresh(cart_item)
        
        return {
            "status": "success",
            "action": action,
            "cart_item": {
                "id": cart_item.id,
                "product_id": cart_item.product_id,
                "user_id": cart_item.user_id,
                "quantity": cart_item.quantity
            }
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error adding to cart: {str(e)}")


@app.put("/cart/update")
def update_cart(item: CartItemBase, db: Session = Depends(get_db)):
    """Update cart item quantity"""
    try:
        cart_item = db.query(CartItemDB).filter(
            CartItemDB.product_id == item.product_id,
            CartItemDB.user_id == item.user_id
        ).first()

        if not cart_item:
            raise HTTPException(status_code=404, detail="Cart item not found")

        cart_item.quantity = item.quantity
        db.commit()
        db.refresh(cart_item)
        
        return {
            "status": "success",
            "action": "updated",
            "cart_item": {
                "id": cart_item.id,
                "product_id": cart_item.product_id,
                "user_id": cart_item.user_id,
                "quantity": cart_item.quantity
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error updating cart: {str(e)}")


@app.delete("/cart/delete/{product_id}")
def delete_cart_item(product_id: int, user_id: Optional[int] = None, db: Session = Depends(get_db)):
    """Delete item from cart"""
    try:
        query = db.query(CartItemDB).filter(CartItemDB.product_id == product_id)
        
        if user_id is not None:
            query = query.filter(CartItemDB.user_id == user_id)
        
        cart_item = query.first()

        if not cart_item:
            raise HTTPException(status_code=404, detail="Cart item not found")

        db.delete(cart_item)
        db.commit()
        
        return {
            "status": "success",
            "action": "deleted",
            "message": f"Product {product_id} removed from cart"
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error deleting cart item: {str(e)}")


@app.get("/cart/view")
def view_cart(user_id: Optional[int] = None, db: Session = Depends(get_db)):
    """View cart contents for a user"""
    try:
        query = db.query(CartItemDB)
        
        if user_id is not None:
            query = query.filter(CartItemDB.user_id == user_id)
        
        cart_items = query.all()
        
        return {
            "status": "success",
            "count": len(cart_items),
            "items": [
                {
                    "id": item.id,
                    "product_id": item.product_id,
                    "user_id": item.user_id,
                    "quantity": item.quantity
                }
                for item in cart_items
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error viewing cart: {str(e)}")


@app.get("/cart/")
def get_all_cart(db: Session = Depends(get_db)):
    """Get all cart items (admin only)"""
    try:
        cart_items = db.query(CartItemDB).all()
        return {
            "status": "success",
            "count": len(cart_items),
            "items": [
                {
                    "id": item.id,
                    "product_id": item.product_id,
                    "user_id": item.user_id,
                    "quantity": item.quantity
                }
                for item in cart_items
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting cart items: {str(e)}")
# ==========================================
# Startup Message
# ==========================================
print("="*50)
print("🚀 FastAPI E-commerce API Started Successfully!")
print(f"📍 Running on: http://0.0.0.0:8001")
print(f"📚 API Docs: http://localhost:8001/docs")
print(f"🔍 Health Check: http://localhost:8001/health")
print("="*50)