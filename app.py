from fastapi import FastAPI, HTTPException, Request, Response, Cookie, Header
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
import uuid
import time
from datetime import datetime, timezone

app = FastAPI()

# ==================== ЗАДАНИЕ 3.1 ====================
class UserCreate(BaseModel):
    name: str
    email: EmailStr
    age: Optional[int] = Field(None, ge=1)
    is_subscribed: Optional[bool] = False

@app.post("/create_user")
async def create_user(user: UserCreate):
    return user

# ==================== ЗАДАНИЕ 3.2 ====================
products = [
    {"product_id": 123, "name": "Smartphone", "category": "Electronics", "price": 599.99},
    {"product_id": 456, "name": "Phone Case", "category": "Accessories", "price": 19.99},
    {"product_id": 789, "name": "Iphone", "category": "Electronics", "price": 1299.99},
    {"product_id": 101, "name": "Headphones", "category": "Accessories", "price": 99.99},
    {"product_id": 202, "name": "Smartwatch", "category": "Electronics", "price": 299.99},
]

@app.get("/product/{product_id}")
async def get_product(product_id: int):
    for p in products:
        if p["product_id"] == product_id:
            return p
    raise HTTPException(status_code=404, detail="Product not found")

@app.get("/products/search")
async def search_products(keyword: str, category: Optional[str] = None, limit: int = 10):
    results = [p for p in products if keyword.lower() in p["name"].lower()]
    if category:
        results = [p for p in results if p["category"].lower() == category.lower()]
    return results[:limit]

# ==================== ЗАДАНИЕ 5.1 ====================
# Простая аутентификация без подписи
sessions = {}  # token -> user_id

@app.post("/login_simple")
async def login_simple(username: str, password: str, response: Response):
    # Простая проверка (для теста)
    if username == "user123" and password == "password123":
        token = str(uuid.uuid4())
        sessions[token] = username
        response.set_cookie(key="session_token", value=token, httponly=True, max_age=300)
        return {"message": "Login successful", "token": token}
    raise HTTPException(status_code=401, detail="Invalid credentials")

@app.get("/user_simple")
async def get_user_simple(session_token: Optional[str] = Cookie(None)):
    if not session_token or session_token not in sessions:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return {"user_id": sessions[session_token], "name": "Test User", "email": "test@example.com"}

# ==================== ЗАДАНИЕ 5.2 (с подписью) ====================
SECRET_KEY = "my-secret-key-2024"

def create_signed_token(user_id: str, timestamp: int) -> str:
    """Создает подписанный токен (простая имитация подписи)"""
    data = f"{user_id}:{timestamp}"
    # Простая подпись (для демонстрации)
    signature = str(hash(data + SECRET_KEY))[-8:]
    return f"{data}:{signature}"

def verify_signed_token(token: str):
    """Проверяет подписанный токен"""
    try:
        parts = token.split(":")
        if len(parts) != 3:
            return None, None
        user_id, timestamp_str, signature = parts
        timestamp = int(timestamp_str)
        # Проверяем подпись
        expected_signature = str(hash(f"{user_id}:{timestamp}" + SECRET_KEY))[-8:]
        if signature == expected_signature:
            return user_id, timestamp
        return None, None
    except:
        return None, None

@app.post("/login")
async def login(username: str, password: str, response: Response):
    if username == "user123" and password == "password123":
        user_id = username
        timestamp = int(time.time())
        token = create_signed_token(user_id, timestamp)
        response.set_cookie(key="session_token", value=token, httponly=True, max_age=300)
        return {"message": "Login successful"}
    raise HTTPException(status_code=401, detail="Invalid credentials")

@app.get("/user")
async def get_user(session_token: Optional[str] = Cookie(None)):
    if not session_token:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    user_id, timestamp = verify_signed_token(session_token)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid session")
    
    # Проверяем время (5 минут)
    if int(time.time()) - timestamp > 300:
        raise HTTPException(status_code=401, detail="Session expired")
    
    return {
        "user_id": user_id,
        "name": "Test User",
        "email": "test@example.com",
        "login_time": timestamp
    }

# ==================== ЗАДАНИЕ 5.3 (с обновлением сессии) ====================
@app.get("/profile")
async def get_profile(request: Request, response: Response, session_token: Optional[str] = Cookie(None)):
    if not session_token:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    user_id, timestamp = verify_signed_token(session_token)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid session")
    
    now = int(time.time())
    time_passed = now - timestamp
    
    # Проверяем, не истекла ли сессия
    if time_passed >= 300:
        raise HTTPException(status_code=401, detail="Session expired")
    
    # Обновляем сессию, если прошло 3-5 минут
    if 180 <= time_passed < 300:
        new_token = create_signed_token(user_id, now)
        response.set_cookie(key="session_token", value=new_token, httponly=True, max_age=300)
        return {
            "message": "Profile accessed, session renewed",
            "user_id": user_id,
            "name": "Test User",
            "email": "test@example.com",
            "time_passed": time_passed
        }
    
    return {
        "user_id": user_id,
        "name": "Test User",
        "email": "test@example.com",
        "time_passed": time_passed
    }

# ==================== ЗАДАНИЕ 5.4 (Headers) ====================
@app.get("/headers")
async def get_headers(
    user_agent: Optional[str] = Header(None),
    accept_language: Optional[str] = Header(None)
):
    return {
        "User-Agent": user_agent or "Not provided",
        "Accept-Language": accept_language or "Not provided"
    }

@app.get("/info")
async def get_info(
    request: Request,
    response: Response,
    user_agent: Optional[str] = Header(None),
    accept_language: Optional[str] = Header(None)
):
    # Добавляем заголовок с текущим временем
    current_time = datetime.now(timezone.utc).isoformat()
    response.headers["X-Server-Time"] = current_time
    
    return {
        "message": "Добро пожаловать! Ваши заголовки успешно обработаны.",
        "headers": {
            "User-Agent": user_agent or "Not provided",
            "Accept-Language": accept_language or "Not provided"
        }
    }

# ==================== ТЕСТОВЫЙ МАРШРУТ ====================
@app.get("/")
async def root():
    return {
        "status": "Server is running!",
        "available_endpoints": [
            "POST /create_user - Create user",
            "GET /product/{product_id} - Get product",
            "GET /products/search?keyword=... - Search products",
            "POST /login - Login with session",
            "GET /user - Get user info",
            "GET /profile - Get profile with session renewal",
            "GET /headers - Get headers",
            "GET /info - Get info with server time"
        ]
    }

@app.get("/test")
async def test():
    return {"message": "Test endpoint works!"}