from fastapi import APIRouter, Depends, HTTPException, status
from typing import Dict, Any
from src.auth.dependencies import require_admin, require_teacher, get_current_user
from src.database.models.models import UserRow
from src.database.database import async_session
from sqlalchemy import select, func, and_
from src.database.models.models import CourseRow, EnrollmentRow, AttendanceRow, FeedbackRow

statistics_router = APIRouter(tags=['statistics'])

@statistics_router.get("/courses/{course_id}/statistics", response_model=Dict[str, Any])
async def get_course_statistics(
    course_id: int,
    current_user: UserRow = Depends(require_teacher)
) -> Dict[str, Any]:
    """
    Получить статистику по конкретному курсу
    
    :param course_id: ID курса
    :param current_user: Текущий пользователь
    :return: Статистика курса
    """
    async with async_session() as session:
        # Проверяем, что курс существует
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
                    detail="Нет прав доступа к статистике этого курса"
                )
        
        # Общее количество регистраций
        total_enrollments = await session.execute(
            select(func.count(EnrollmentRow.id)).where(EnrollmentRow.course_id == course_id)
        )
        total_registrations = total_enrollments.scalar()
        
        # Количество завершивших курс
        completed_enrollments = await session.execute(
            select(func.count(EnrollmentRow.id)).where(
                and_(
                    EnrollmentRow.course_id == course_id,
                    EnrollmentRow.status == "completed"
                )
            )
        )
        completed_count = completed_enrollments.scalar()
        
        # Общее количество посещений
        total_attendance = await session.execute(
            select(func.count(AttendanceRow.id))
            .join(EnrollmentRow)
            .where(EnrollmentRow.course_id == course_id)
        )
        total_visits = total_attendance.scalar()
        
        # Количество фактических посещений
        actual_attendance = await session.execute(
            select(func.count(AttendanceRow.id))
            .join(EnrollmentRow)
            .where(
                and_(
                    EnrollmentRow.course_id == course_id,
                    AttendanceRow.is_attended == True
                )
            )
        )
        actual_visits = actual_attendance.scalar()
        
        # Средняя оценка курса
        avg_rating = await session.execute(
            select(func.avg(FeedbackRow.rating)).where(FeedbackRow.course_id == course_id)
        )
        average_rating = avg_rating.scalar() or 0
        
        # Количество отзывов
        feedback_count = await session.execute(
            select(func.count(FeedbackRow.id)).where(FeedbackRow.course_id == course_id)
        )
        reviews_count = feedback_count.scalar()
        
        return {
            "course_id": course_id,
            "course_name": course.name,
            "total_registrations": total_registrations,
            "completed_count": completed_count,
            "completion_rate": round((completed_count / total_registrations * 100) if total_registrations > 0 else 0, 2),
            "total_visits": total_visits,
            "actual_visits": actual_visits,
            "attendance_rate": round((actual_visits / total_visits * 100) if total_visits > 0 else 0, 2),
            "average_rating": round(float(average_rating), 2),
            "reviews_count": reviews_count
        }

@statistics_router.get("/statistics/overview", response_model=Dict[str, Any])
async def get_overview_statistics(
    current_user: UserRow = Depends(require_admin)
) -> Dict[str, Any]:
    """
    Получить общую статистику по всем курсам (только для админов)
    
    :param current_user: Текущий пользователь (должен быть админом)
    :return: Общая статистика
    """
    async with async_session() as session:
        # Общее количество курсов
        total_courses = await session.execute(select(func.count(CourseRow.id)))
        total_courses_count = total_courses.scalar()
        
        # Общее количество пользователей
        total_users = await session.execute(select(func.count(UserRow.id)))
        total_users_count = total_users.scalar()
        
        # Общее количество регистраций
        total_enrollments = await session.execute(select(func.count(EnrollmentRow.id)))
        total_enrollments_count = total_enrollments.scalar()
        
        # Общее количество завершивших
        completed_enrollments = await session.execute(
            select(func.count(EnrollmentRow.id)).where(EnrollmentRow.status == "completed")
        )
        completed_count = completed_enrollments.scalar()
        
        # Общая средняя оценка
        avg_rating = await session.execute(select(func.avg(FeedbackRow.rating)))
        overall_avg_rating = avg_rating.scalar() or 0
        
        # Количество отзывов
        total_feedback = await session.execute(select(func.count(FeedbackRow.id)))
        total_feedback_count = total_feedback.scalar()
        
        return {
            "total_courses": total_courses_count,
            "total_users": total_users_count,
            "total_enrollments": total_enrollments_count,
            "completed_enrollments": completed_count,
            "overall_completion_rate": round((completed_count / total_enrollments_count * 100) if total_enrollments_count > 0 else 0, 2),
            "overall_average_rating": round(float(overall_avg_rating), 2),
            "total_feedback": total_feedback_count
        }

@statistics_router.get("/users/{user_id}/statistics", response_model=Dict[str, Any])
async def get_user_statistics(
    user_id: int,
    current_user: UserRow = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Получить статистику пользователя
    
    :param user_id: ID пользователя
    :param current_user: Текущий пользователь
    :return: Статистика пользователя
    """
    # Проверяем, что пользователь может видеть свою статистику или это админ
    if current_user.id != user_id and current_user.role != "admin":
        raise HTTPException(
            status_code=403, 
            detail="Нет прав доступа к статистике этого пользователя"
        )
    
    async with async_session() as session:
        # Проверяем, что пользователь существует
        user_result = await session.execute(
            select(UserRow).where(UserRow.id == user_id)
        )
        user = user_result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(status_code=404, detail="Пользователь не найден")
        
        # Количество записей на курсы
        total_enrollments = await session.execute(
            select(func.count(EnrollmentRow.id)).where(EnrollmentRow.user_id == user_id)
        )
        total_enrollments_count = total_enrollments.scalar()
        
        # Количество завершенных курсов
        completed_enrollments = await session.execute(
            select(func.count(EnrollmentRow.id)).where(
                and_(
                    EnrollmentRow.user_id == user_id,
                    EnrollmentRow.status == "completed"
                )
            )
        )
        completed_count = completed_enrollments.scalar()
        
        # Общее количество посещений
        total_attendance = await session.execute(
            select(func.count(AttendanceRow.id))
            .join(EnrollmentRow)
            .where(EnrollmentRow.user_id == user_id)
        )
        total_visits = total_attendance.scalar()
        
        # Количество фактических посещений
        actual_attendance = await session.execute(
            select(func.count(AttendanceRow.id))
            .join(EnrollmentRow)
            .where(
                and_(
                    EnrollmentRow.user_id == user_id,
                    AttendanceRow.is_attended == True
                )
            )
        )
        actual_visits = actual_attendance.scalar()
        
        # Количество оставленных отзывов
        feedback_count = await session.execute(
            select(func.count(FeedbackRow.id)).where(FeedbackRow.user_id == user_id)
        )
        reviews_left = feedback_count.scalar()
        
        return {
            "user_id": user_id,
            "user_email": user.email,
            "user_role": user.role,
            "total_enrollments": total_enrollments_count,
            "completed_courses": completed_count,
            "completion_rate": round((completed_count / total_enrollments_count * 100) if total_enrollments_count > 0 else 0, 2),
            "total_visits": total_visits,
            "actual_visits": actual_visits,
            "attendance_rate": round((actual_visits / total_visits * 100) if total_visits > 0 else 0, 2),
            "reviews_left": reviews_left
        }
