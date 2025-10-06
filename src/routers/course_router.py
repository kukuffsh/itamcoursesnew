from typing import List

from fastapi import APIRouter, status, UploadFile, File, Depends, HTTPException, Body
from sqlalchemy import Sequence

from src.service import courses_service
from src.schemas import courses_dto, user_dto, enrollment_dto, feedback_dto
from src.auth.dependencies import require_admin, require_teacher, require_any_user, get_current_user
from src.database.models.models import UserRow
import os

UPLOAD_FOLDER = "courses/banners"
courses_router = APIRouter(tags=['courses'])

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@courses_router.post('/course', response_model=courses_dto.Course, status_code=status.HTTP_201_CREATED)
async def create_course(
    course: courses_dto.CourseCreate, 
    current_user: UserRow = Depends(require_admin)
) -> courses_dto.Course:
    """
    Creating new course.

    :param course:
    :param current_user: Текущий пользователь (должен быть админом)
    :return: course:
    """
    return await courses_service.create_course(current_user, course)


@courses_router.put('/course/{course_id}/banner', response_model=courses_dto.Course)
async def update_banner(
    course_id: int, 
    file: UploadFile = File(...),
    current_user: UserRow = Depends(require_teacher)
) -> courses_dto.Course:
    """
    Update banner.

    :param course_id:
    :param file:
    :param current_user: Текущий пользователь (должен быть админом или преподавателем курса)
    :return:
    """
    return await courses_service.update_banner(current_user, course_id, file)


# @courses_router.put('/course/{course_id}/update_schedule', response_model=courses_dto.Course)
# async def update_schedule(course_id: int, schedule: courses_dto.CourseUpdate) -> courses_dto.Course:
#     return await courses_service.update_schedule("admin", course_id, schedule)


@courses_router.delete('/course/{course_id}/', response_model=courses_dto.Course, status_code=status.HTTP_200_OK)
async def delete_course(
    course_id: int,
    current_user: UserRow = Depends(require_admin)
) -> courses_dto.Course:
    return await courses_service.delete_course(current_user, course_id)


@courses_router.put("/course/{course_id}", response_model=courses_dto.Course, status_code=status.HTTP_200_OK)
async def update_course(
    course_id: int, 
    filter: courses_dto.CourseUpdate,
    current_user: UserRow = Depends(require_teacher)
) -> courses_dto.Course:
    return await courses_service.update_course(current_user, course_id, filter)


@courses_router.get("/course/{course_id}/enrollments", response_model=list[user_dto.User], status_code=status.HTTP_200_OK)
async def get_enrollments(
    course_id: int,
    current_user: UserRow = Depends(require_teacher)
) -> list[user_dto.User]:
    return await courses_service.get_all_users_in_course(current_user, course_id)


@courses_router.get("/courses", response_model=List[courses_dto.Course], status_code=status.HTTP_200_OK)
async def get_courses() -> Sequence[courses_dto.Course]:
    return await courses_service.get_all_courses()


@courses_router.post('/courses/{course_id}/teachers', response_model=courses_dto.Course, status_code=status.HTTP_200_OK)
async def add_course_teachers(
    course_id: int, 
    teacher_ids: List[int],
    current_user: UserRow = Depends(require_admin)
) -> courses_dto.Course:
    """
    Adding teachers to a course.

    :param course_id: Course ID
    :param teacher_ids: List of teachers ID
    :param current_user: Текущий пользователь (должен быть админом)
    :return: Updated course
    """
    return await courses_service.add_course_teachers(current_user, course_id, teacher_ids)


@courses_router.post("/enroll", response_model=enrollment_dto.Enrollment, status_code=status.HTTP_201_CREATED)
async def enroll_on_course(
    course_id: int = Body(..., embed=True), 
    user_id: int = Body(..., embed=True),
    current_user: UserRow = Depends(require_any_user)
) -> enrollment_dto.Enrollment:
    enrollment_data = enrollment_dto.EnrollmentCreate(
        course_id=course_id,
        user_id=user_id
    )
    return await courses_service.register_user_on_course(enrollment_data)


@courses_router.post("/feedback", response_model=feedback_dto.Feedback, status_code=status.HTTP_201_CREATED)
async def submit_feedback(
    filter: feedback_dto.FeedbackCreate,
    current_user: UserRow = Depends(require_any_user)
) -> feedback_dto.Feedback:
    return await courses_service.write_feedback(filter)
