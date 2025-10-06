from fastapi import FastAPI
import uvicorn
from src.routers.course_router import courses_router
from src.routers.login_router import router as auth_router
from src.routers.statistics_router import statistics_router
from src.routers.attendance_router import attendance_router
from src.database.database import engine
from src.database.models.models import Base

app = FastAPI(title="ITAM Courses API", description="Микросервис управления курсами")

# Подключаем роутеры
app.include_router(courses_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(statistics_router, prefix="/api/v1")
app.include_router(attendance_router, prefix="/api/v1")

@app.on_event("startup")
async def startup_event():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)