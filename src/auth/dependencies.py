from fastapi import HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
from src.auth.handler_auth import decodeJWT
from src.database.database import async_session
from sqlalchemy import select
from src.database.models.models import UserRow

security = HTTPBearer()

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> UserRow:
    """
    Получает текущего пользователя из JWT токена
    
    :param credentials: JWT токен из заголовка Authorization
    :return: Данные пользователя
    :raises HTTPException: При невалидном токене
    """
    token = credentials.credentials
    payload = decodeJWT(token)
    
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user_id = payload.get("user_id")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Получаем актуальные данные пользователя из БД
    async with async_session() as session:
        result = await session.execute(
            select(UserRow).where(UserRow.id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found",
                headers={"WWW-Authenticate": "Bearer"},
            )
    
    return user

def require_role(allowed_roles: list[str]):
    """
    Декоратор для проверки роли пользователя
    
    :param allowed_roles: Список разрешенных ролей
    :return: Функция-зависимость для FastAPI
    """
    def role_checker(current_user: UserRow = Depends(get_current_user)) -> UserRow:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required roles: {allowed_roles}"
            )
        return current_user
    
    return role_checker

# Готовые зависимости для разных ролей
require_admin = require_role(["admin"])
require_teacher = require_role(["admin", "teacher"])
require_any_user = require_role(["admin", "teacher", "student"])

async def get_current_user_optional(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)) -> Optional[UserRow]:
    """
    Опциональная аутентификация - возвращает пользователя если токен валиден, иначе None
    
    :param credentials: JWT токен из заголовка Authorization (может быть None)
    :return: Данные пользователя или None
    """
    if credentials is None:
        return None
    
    try:
        return await get_current_user(credentials)
    except HTTPException:
        return None
