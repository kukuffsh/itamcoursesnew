from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Optional
from datetime import date
from src.auth.dependencies import require_teacher, require_any_user, get_current_user
from src.database.models.models import UserRow, AttendanceRow, EnrollmentRow
from src.database.database import async_session
from sqlalchemy import select, and_
from pydantic import BaseModel

attendance_router = APIRouter(tags=['attendance'])

class AttendanceCreate(BaseModel):
    enrollment_id: int
    lesson_date: date
    is_attended: bool

class AttendanceUpdate(BaseModel):
    is_attended: bool

class AttendanceResponse(BaseModel):
    id: int
    enrollment_id: int
    lesson_date: date
    is_attended: bool
    user_id: int
    course_id: int
    user_email: str
    course_name: str

    class Config:
        orm_mode = True

@attendance_router.post("/attendance", response_model=AttendanceResponse, status_code=status.HTTP_201_CREATED)
async def mark_attendance(
    attendance_data: AttendanceCreate,
    current_user: UserRow = Depends(require_teacher)
) -> AttendanceResponse:
    """
    Отметить посещение пользователя (только для преподавателей и админов)
    
    :param attendance_data: Данные о посещении
    :param current_user: Текущий пользователь
    :return: Информация о посещении
    """
    async with async_session() as session:
        # Проверяем, что запись на курс существует
        enrollment_result = await session.execute(
            select(EnrollmentRow).where(EnrollmentRow.id == attendance_data.enrollment_id)
        )
        enrollment = enrollment_result.scalar_one_or_none()
        
        if not enrollment:
            raise HTTPException(status_code=404, detail="Запись на курс не найдена")
        
        # Проверяем права доступа (админ или преподаватель курса)
        if current_user.role != "admin":
            # Получаем курс для проверки преподавателей
            from src.database.models.models import CourseRow
            course_result = await session.execute(
                select(CourseRow).where(CourseRow.id == enrollment.course_id)
            )
            course = course_result.scalar_one_or_none()
            
            if not course:
                raise HTTPException(status_code=404, detail="Курс не найден")
            
            # Проверяем, является ли пользователь преподавателем курса
            is_teacher = any(teacher.id == current_user.id for teacher in course.teachers)
            if not is_teacher:
                raise HTTPException(
                    status_code=403, 
                    detail="Нет прав для отметки посещений на этом курсе"
                )
        
        # Проверяем, не существует ли уже запись о посещении на эту дату
        existing_attendance = await session.execute(
            select(AttendanceRow).where(
                and_(
                    AttendanceRow.enrollment_id == attendance_data.enrollment_id,
                    AttendanceRow.lesson_date == attendance_data.lesson_date
                )
            )
        )
        if existing_attendance.scalar_one_or_none():
            raise HTTPException(
                status_code=400, 
                detail="Посещение на эту дату уже отмечено"
            )
        
        # Создаем новую запись о посещении
        new_attendance = AttendanceRow(
            enrollment_id=attendance_data.enrollment_id,
            lesson_date=attendance_data.lesson_date,
            is_attended=attendance_data.is_attended
        )
        
        session.add(new_attendance)
        await session.commit()
        await session.refresh(new_attendance)
        
        # Получаем информацию о пользователе и курсе для ответа
        user_result = await session.execute(
            select(UserRow).where(UserRow.id == enrollment.user_id)
        )
        user = user_result.scalar_one_or_none()
        
        from src.database.models.models import CourseRow
        course_result = await session.execute(
            select(CourseRow).where(CourseRow.id == enrollment.course_id)
        )
        course = course_result.scalar_one_or_none()
        
        return AttendanceResponse(
            id=new_attendance.id,
            enrollment_id=new_attendance.enrollment_id,
            lesson_date=new_attendance.lesson_date,
            is_attended=new_attendance.is_attended,
            user_id=enrollment.user_id,
            course_id=enrollment.course_id,
            user_email=user.email if user else "",
            course_name=course.name if course else ""
        )

@attendance_router.get("/attendance/{attendance_id}", response_model=AttendanceResponse)
async def get_attendance(
    attendance_id: int,
    current_user: UserRow = Depends(require_any_user)
) -> AttendanceResponse:
    """
    Получить информацию о посещении
    
    :param attendance_id: ID посещения
    :param current_user: Текущий пользователь
    :return: Информация о посещении
    """
    async with async_session() as session:
        attendance_result = await session.execute(
            select(AttendanceRow).where(AttendanceRow.id == attendance_id)
        )
        attendance = attendance_result.scalar_one_or_none()
        
        if not attendance:
            raise HTTPException(status_code=404, detail="Посещение не найдено")
        
        # Получаем информацию о записи на курс
        enrollment_result = await session.execute(
            select(EnrollmentRow).where(EnrollmentRow.id == attendance.enrollment_id)
        )
        enrollment = enrollment_result.scalar_one_or_none()
        
        if not enrollment:
            raise HTTPException(status_code=404, detail="Запись на курс не найдена")
        
        # Проверяем права доступа
        if current_user.role not in ["admin", "teacher"] and current_user.id != enrollment.user_id:
            raise HTTPException(
                status_code=403, 
                detail="Нет прав доступа к этой информации"
            )
        
        # Получаем информацию о пользователе и курсе
        user_result = await session.execute(
            select(UserRow).where(UserRow.id == enrollment.user_id)
        )
        user = user_result.scalar_one_or_none()
        
        from src.database.models.models import CourseRow
        course_result = await session.execute(
            select(CourseRow).where(CourseRow.id == enrollment.course_id)
        )
        course = course_result.scalar_one_or_none()
        
        return AttendanceResponse(
            id=attendance.id,
            enrollment_id=attendance.enrollment_id,
            lesson_date=attendance.lesson_date,
            is_attended=attendance.is_attended,
            user_id=enrollment.user_id,
            course_id=enrollment.course_id,
            user_email=user.email if user else "",
            course_name=course.name if course else ""
        )

@attendance_router.put("/attendance/{attendance_id}", response_model=AttendanceResponse)
async def update_attendance(
    attendance_id: int,
    attendance_data: AttendanceUpdate,
    current_user: UserRow = Depends(require_teacher)
) -> AttendanceResponse:
    """
    Обновить статус посещения (только для преподавателей и админов)
    
    :param attendance_id: ID посещения
    :param attendance_data: Новые данные о посещении
    :param current_user: Текущий пользователь
    :return: Обновленная информация о посещении
    """
    async with async_session() as session:
        attendance_result = await session.execute(
            select(AttendanceRow).where(AttendanceRow.id == attendance_id)
        )
        attendance = attendance_result.scalar_one_or_none()
        
        if not attendance:
            raise HTTPException(status_code=404, detail="Посещение не найдено")
        
        # Получаем информацию о записи на курс для проверки прав
        enrollment_result = await session.execute(
            select(EnrollmentRow).where(EnrollmentRow.id == attendance.enrollment_id)
        )
        enrollment = enrollment_result.scalar_one_or_none()
        
        if not enrollment:
            raise HTTPException(status_code=404, detail="Запись на курс не найдена")
        
        # Проверяем права доступа (админ или преподаватель курса)
        if current_user.role != "admin":
            from src.database.models.models import CourseRow
            course_result = await session.execute(
                select(CourseRow).where(CourseRow.id == enrollment.course_id)
            )
            course = course_result.scalar_one_or_none()
            
            if not course:
                raise HTTPException(status_code=404, detail="Курс не найден")
            
            # Проверяем, является ли пользователь преподавателем курса
            is_teacher = any(teacher.id == current_user.id for teacher in course.teachers)
            if not is_teacher:
                raise HTTPException(
                    status_code=403, 
                    detail="Нет прав для изменения посещений на этом курсе"
                )
        
        # Обновляем статус посещения
        attendance.is_attended = attendance_data.is_attended
        await session.commit()
        await session.refresh(attendance)
        
        # Получаем информацию о пользователе и курсе для ответа
        user_result = await session.execute(
            select(UserRow).where(UserRow.id == enrollment.user_id)
        )
        user = user_result.scalar_one_or_none()
        
        from src.database.models.models import CourseRow
        course_result = await session.execute(
            select(CourseRow).where(CourseRow.id == enrollment.course_id)
        )
        course = course_result.scalar_one_or_none()
        
        return AttendanceResponse(
            id=attendance.id,
            enrollment_id=attendance.enrollment_id,
            lesson_date=attendance.lesson_date,
            is_attended=attendance.is_attended,
            user_id=enrollment.user_id,
            course_id=enrollment.course_id,
            user_email=user.email if user else "",
            course_name=course.name if course else ""
        )

@attendance_router.delete("/attendance/{attendance_id}", status_code=status.HTTP_200_OK)
async def delete_attendance(
    attendance_id: int,
    current_user: UserRow = Depends(require_teacher)
) -> dict:
    """
    Удалить запись о посещении (только для преподавателей и админов)
    
    :param attendance_id: ID посещения
    :param current_user: Текущий пользователь
    :return: Сообщение об успешном удалении
    """
    async with async_session() as session:
        attendance_result = await session.execute(
            select(AttendanceRow).where(AttendanceRow.id == attendance_id)
        )
        attendance = attendance_result.scalar_one_or_none()
        
        if not attendance:
            raise HTTPException(status_code=404, detail="Посещение не найдено")
        
        # Получаем информацию о записи на курс для проверки прав
        enrollment_result = await session.execute(
            select(EnrollmentRow).where(EnrollmentRow.id == attendance.enrollment_id)
        )
        enrollment = enrollment_result.scalar_one_or_none()
        
        if not enrollment:
            raise HTTPException(status_code=404, detail="Запись на курс не найдена")
        
        # Проверяем права доступа (админ или преподаватель курса)
        if current_user.role != "admin":
            from src.database.models.models import CourseRow
            course_result = await session.execute(
                select(CourseRow).where(CourseRow.id == enrollment.course_id)
            )
            course = course_result.scalar_one_or_none()
            
            if not course:
                raise HTTPException(status_code=404, detail="Курс не найден")
            
            # Проверяем, является ли пользователь преподавателем курса
            is_teacher = any(teacher.id == current_user.id for teacher in course.teachers)
            if not is_teacher:
                raise HTTPException(
                    status_code=403, 
                    detail="Нет прав для удаления посещений на этом курсе"
                )
        
        # Удаляем запись о посещении
        await session.delete(attendance)
        await session.commit()
        
        return {"message": "Посещение успешно удалено"}

@attendance_router.get("/courses/{course_id}/attendance", response_model=List[AttendanceResponse])
async def get_course_attendance(
    course_id: int,
    current_user: UserRow = Depends(require_teacher)
) -> List[AttendanceResponse]:
    """
    Получить все посещения по курсу (только для преподавателей и админов)
    
    :param course_id: ID курса
    :param current_user: Текущий пользователь
    :return: Список посещений
    """
    async with async_session() as session:
        # Проверяем, что курс существует
        from src.database.models.models import CourseRow
        course_result = await session.execute(
            select(CourseRow).where(CourseRow.id == course_id)
        )
        course = course_result.scalar_one_or_none()
        
        if not course:
            raise HTTPException(status_code=404, detail="Курс не найден")
        
        # Проверяем права доступа (админ или преподаватель курса)
        if current_user.role != "admin":
            # Проверяем, является ли пользователь преподавателем курса
            is_teacher = any(teacher.id == current_user.id for teacher in course.teachers)
            if not is_teacher:
                raise HTTPException(
                    status_code=403, 
                    detail="Нет прав доступа к посещениям этого курса"
                )
        
        # Получаем все посещения по курсу
        attendances_result = await session.execute(
            select(AttendanceRow)
            .join(EnrollmentRow)
            .where(EnrollmentRow.course_id == course_id)
        )
        attendances = attendances_result.scalars().all()
        
        # Формируем ответ
        attendance_responses = []
        for attendance in attendances:
            # Получаем информацию о записи на курс
            enrollment_result = await session.execute(
                select(EnrollmentRow).where(EnrollmentRow.id == attendance.enrollment_id)
            )
            enrollment = enrollment_result.scalar_one_or_none()
            
            if enrollment:
                # Получаем информацию о пользователе
                user_result = await session.execute(
                    select(UserRow).where(UserRow.id == enrollment.user_id)
                )
                user = user_result.scalar_one_or_none()
                
                attendance_responses.append(AttendanceResponse(
                    id=attendance.id,
                    enrollment_id=attendance.enrollment_id,
                    lesson_date=attendance.lesson_date,
                    is_attended=attendance.is_attended,
                    user_id=enrollment.user_id,
                    course_id=enrollment.course_id,
                    user_email=user.email if user else "",
                    course_name=course.name
                ))
        
        return attendance_responses
