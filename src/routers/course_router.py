from typing import List

from fastapi import APIRouter, status, UploadFile, File, Depends, HTTPException, Body
from sqlalchemy import Sequence

from src.service import courses_service
from src.schemas import courses_dto, user_dto, enrollment_dto, feedback_dto
import os

UPLOAD_FOLDER = "courses/banners"
courses_router = APIRouter(tags=['courses'])

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@courses_router.post('/course', response_model=courses_dto.Course, status_code=status.HTTP_201_CREATED)
async def create_course(course: courses_dto.CourseCreate) -> courses_dto.Course:
    """
    Creating new course.

    :param course:
    :return: course:
    """
    return await courses_service.create_course("admin", course)


@courses_router.put('/course/{course_id}', response_model=courses_dto.Course)
async def update_banner(course_id: int, file: UploadFile = File(...)) -> courses_dto.Course:
    """
    Update banner.

    :param course_id:
    :param file:
    :return:
    """
    return await courses_service.update_banner("admin", course_id, file)


# @courses_router.put('/course/{course_id}/update_schedule', response_model=courses_dto.Course)
# async def update_schedule(course_id: int, schedule: courses_dto.CourseUpdate) -> courses_dto.Course:
#     return await courses_service.update_schedule("admin", course_id, schedule)


@courses_router.delete('/course/{course_id}/', response_model=courses_dto.Course, status_code=status.HTTP_200_OK)
async def delete_course(course_id: int) -> courses_dto.Course:
    return await courses_service.delete_course("admin", course_id)


@courses_router.put("/course/{course_id}", response_model=courses_dto.Course, status_code=status.HTTP_200_OK)
async def update_course(course_id: int, filter: courses_dto.CourseUpdate) -> courses_dto.Course:
    return await courses_service.update_course("admin", course_id, filter)


@courses_router.get("/course/{course_id}/enrollments", response_model=list[user_dto.User], status_code=status.HTTP_200_OK)
async def get_enrollments(course_id: int) -> list[user_dto.User]:
    return await courses_service.get_all_users_in_course("admin", course_id)


@courses_router.get("/courses", response_model=List[courses_dto.Course], status_code=status.HTTP_200_OK)
async def get_courses() -> Sequence[courses_dto.Course]:
    return await courses_service.get_all_courses()


@courses_router.post('/courses/{course_id}/teachers', response_model=courses_dto.Course, status_code=status.HTTP_200_OK)
async def add_course_teachers(course_id: int, teacher_ids: List[int]) -> courses_dto.Course:
    """
    Adding teachers to a course.

    :param course_id: Course ID
    :param teacher_ids: List of teachers ID
    :return: Updated course
    """
    return await courses_service.add_course_teachers("admin", 1, course_id, teacher_ids)


@courses_router.post("/enroll", response_model=enrollment_dto.Enrollment, status_code=status.HTTP_201_CREATED)
async def enroll_on_course(course_id: int = Body(..., embed=True), user_id: int = Body(..., embed=True)) -> enrollment_dto.Enrollment:
    enrollment_data = enrollment_dto.EnrollmentCreate(
        course_id=course_id,
        user_id=user_id
    )
    return await courses_service.register_user_on_course(enrollment_data)


@courses_router.post("/feedback", response_model=feedback_dto.Feedback, status_code=status.HTTP_201_CREATED)
async def submit_feedback(filter: feedback_dto.FeedbackCreate) -> feedback_dto.Feedback:
    return await courses_service.write_feedback(filter)
