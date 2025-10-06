#!/usr/bin/env python3
"""
Скрипт для создания тестовых данных в базе данных ITAM Courses
"""

import asyncio
from datetime import date, datetime
from src.database.database import async_session
from src.database.models.models import UserRow, CourseRow, EnrollmentRow, FeedbackRow
from src.database.models import models
from sqlalchemy import select, insert

async def create_test_data():
    """Создает тестовые данные для демонстрации функционала"""
    
    async with async_session() as session:
        # Проверяем, есть ли уже тестовые данные
        existing_users = await session.execute(select(UserRow))
        if existing_users.scalars().first():
            print("Тестовые данные уже существуют. Пропускаем создание.")
            return
        
        print("Создание тестовых данных...")
        
        # Создаем тестовых пользователей
        users = [
            UserRow(id=1, email="admin1@itam.edu", role="admin"),
            UserRow(id=2, email="admin2@itam.edu", role="admin"),
            UserRow(id=3, email="teacher1@itam.edu", role="teacher"),
            UserRow(id=4, email="teacher2@itam.edu", role="teacher"),
            UserRow(id=5, email="student1@itam.edu", role="student"),
            UserRow(id=6, email="student2@itam.edu", role="student"),
            UserRow(id=7, email="student3@itam.edu", role="student"),
        ]
        
        for user in users:
            session.add(user)
        
        await session.commit()
        print("✓ Созданы пользователи")
        
        # Создаем тестовые курсы
        courses = [
            CourseRow(
                name="Основы программирования на Python",
                description="Изучение базовых концепций программирования на языке Python",
                banner_url=None,
                schedule={"days": ["Пн", "Ср", "Пт"], "time": "18:00-20:00"},
                is_from_misis=True,
                start_date=date(2024, 1, 15),
                end_date=date(2024, 3, 15),
                points_per_visit=10.0
            ),
            CourseRow(
                name="Веб-разработка с FastAPI",
                description="Создание современных веб-приложений с использованием FastAPI",
                banner_url=None,
                schedule={"days": ["Вт", "Чт"], "time": "19:00-21:00"},
                is_from_misis=False,
                start_date=date(2024, 2, 1),
                end_date=date(2024, 4, 1),
                points_per_visit=15.0
            ),
            CourseRow(
                name="Анализ данных с pandas",
                description="Работа с данными и их анализ с использованием библиотеки pandas",
                banner_url=None,
                schedule={"days": ["Сб"], "time": "10:00-14:00"},
                is_from_misis=True,
                start_date=date(2024, 1, 20),
                end_date=date(2024, 3, 20),
                points_per_visit=12.0
            )
        ]
        
        for course in courses:
            session.add(course)
        
        await session.commit()
        await session.refresh(courses[0])
        await session.refresh(courses[1])
        await session.refresh(courses[2])
        print("✓ Созданы курсы")
        
        # Привязываем преподавателей к курсам (через таблицу связей, без ленивых загрузок)
        links = [
            {"course_id": courses[0].id, "teacher_id": 3},  # teacher1 к курсу Python
            {"course_id": courses[1].id, "teacher_id": 4},  # teacher2 к курсу FastAPI
            {"course_id": courses[2].id, "teacher_id": 3},  # оба преподавателя к курсу pandas
            {"course_id": courses[2].id, "teacher_id": 4},
        ]
        await session.execute(insert(models.course_teachers), links)
        await session.commit()
        print("✓ Привязаны преподаватели к курсам")
        
        # Создаем записи на курсы
        enrollments = [
            EnrollmentRow(user_id=5, course_id=1, status="registered"),  # student1 на Python
            EnrollmentRow(user_id=6, course_id=1, status="registered"),  # student2 на Python
            EnrollmentRow(user_id=7, course_id=1, status="completed"),   # student3 завершил Python
            EnrollmentRow(user_id=5, course_id=2, status="registered"),  # student1 на FastAPI
            EnrollmentRow(user_id=6, course_id=3, status="registered"),  # student2 на pandas
            EnrollmentRow(user_id=7, course_id=3, status="registered"),  # student3 на pandas
        ]
        
        for enrollment in enrollments:
            session.add(enrollment)
        
        await session.commit()
        print("✓ Созданы записи на курсы")
        
        # Создаем отзывы
        feedbacks = [
            FeedbackRow(
                user_id=7,
                course_id=1,
                rating=5,
                comment="Отличный курс! Очень понятно объясняют основы Python."
            ),
            FeedbackRow(
                user_id=5,
                course_id=1,
                rating=4,
                comment="Хороший курс, но можно было бы добавить больше практических заданий."
            ),
            FeedbackRow(
                user_id=6,
                course_id=1,
                rating=5,
                comment="Преподаватель очень профессиональный, рекомендую!"
            )
        ]
        
        for feedback in feedbacks:
            session.add(feedback)
        
        await session.commit()
        print("✓ Созданы отзывы")
        
        print("\n🎉 Тестовые данные успешно созданы!")
        print("\nТестовые пользователи:")
        print("  Админы: uid=1, uid=2")
        print("  Преподаватели: uid=3, uid=4")
        print("  Студенты: uid=5, uid=6, uid=7")
        print("\nДля входа используйте:")
        print("  POST /api/v1/login")
        print("  Body: {\"uid\": 1}  # для входа как админ")

if __name__ == "__main__":
    asyncio.run(create_test_data())
