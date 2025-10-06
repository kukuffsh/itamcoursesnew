from datetime import datetime, timedelta
from typing import Optional
import jwt
from decouple import config

JWT_SECRET_KEY = config("JWT_SECRET_KEY", default="your-super-secret-jwt-key")
JWT_ALGORITHM = config("JWT_ALGORITHM", default="HS256")
JWT_ACCESS_TOKEN_EXPIRE_MINUTES = int(config("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", default=30))

def signJWT(user_id: int, role: str) -> dict:
    """
    Создает JWT токен для пользователя
    
    :param user_id: ID пользователя
    :param role: Роль пользователя
    :return: Словарь с токеном и типом
    """
    payload = {
        "user_id": user_id,
        "role": role,
        "exp": datetime.utcnow() + timedelta(minutes=JWT_ACCESS_TOKEN_EXPIRE_MINUTES),
        "iat": datetime.utcnow()
    }
    
    token = jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    
    return {
        "access_token": token,
        "token_type": "bearer",
        "user_id": user_id,
        "role": role
    }

def decodeJWT(token: str) -> Optional[dict]:
    """
    Декодирует JWT токен
    
    :param token: JWT токен
    :return: Данные пользователя или None при ошибке
    """
    try:
        decoded_token = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return decoded_token if decoded_token["exp"] >= datetime.utcnow().timestamp() else None
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None
