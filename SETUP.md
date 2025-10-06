# Инструкции по настройке ITAM Courses

## 1. Настройка переменных окружения

Создайте файл `.env` в корне проекта со следующим содержимым:

```env
# Database Configuration
DB_USERNAME=postgres
DB_PASSWORD=password
DB_NAME=courses_db
DB_HOST=localhost

# JWT Configuration
JWT_SECRET_KEY=your-super-secret-jwt-key-change-this-in-production
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30

# Application Configuration
APP_NAME=ITAM Courses
DEBUG=True
```

**⚠️ ВАЖНО**: Измените `JWT_SECRET_KEY` на уникальный секретный ключ в продакшене!

## 2. Запуск через Docker Compose

```bash
# Запуск приложения и базы данных
docker-compose up --build

# Приложение будет доступно по адресу: http://localhost:8080
```

## 3. Запуск локально

```bash
# Установка зависимостей
pip install -r requirements.txt

# Запуск приложения
uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# Приложение будет доступно по адресу: http://localhost:8000
```

## 4. Тестовые пользователи

Согласно README, в системе уже есть 2 администратора:
- ID: 1, роль: admin
- ID: 2, роль: admin

## 5. API Documentation

После запуска приложения документация API будет доступна по адресам:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 6. Аутентификация

Для использования API необходимо:

1. **Войти в систему**:
   ```
   POST /api/v1/login
   Body: {"uid": 1}
   ```

2. **Использовать полученный токен**:
   ```
   Authorization: Bearer <your-jwt-token>
   ```

## 7. Основные эндпоинты

### Управление курсами
- `POST /api/v1/course` - Создание курса (только админы)
- `GET /api/v1/courses` - Получение всех курсов
- `PUT /api/v1/course/{course_id}` - Обновление курса (админы/преподаватели)
- `DELETE /api/v1/course/{course_id}` - Удаление курса (только админы)

### Посещаемость
- `POST /api/v1/attendance` - Отметка посещения (преподаватели/админы)
- `GET /api/v1/attendance/{attendance_id}` - Получение информации о посещении
- `PUT /api/v1/attendance/{attendance_id}` - Обновление посещения
- `DELETE /api/v1/attendance/{attendance_id}` - Удаление посещения

### Статистика
- `GET /api/v1/courses/{course_id}/statistics` - Статистика курса
- `GET /api/v1/statistics/overview` - Общая статистика (только админы)
- `GET /api/v1/users/{user_id}/statistics` - Статистика пользователя

## 8. Роли пользователей

- **admin**: Полный доступ ко всем функциям
- **teacher**: Доступ к своим курсам и их статистике
- **student**: Просмотр курсов, регистрация, отправка отзывов

## 9. Структура JWT токена

```json
{
  "user_id": 1,
  "role": "admin",
  "exp": 1234567890,
  "iat": 1234567890
}
```

## 10. Troubleshooting

### Ошибка подключения к БД
- Проверьте, что PostgreSQL запущен
- Убедитесь, что переменные окружения настроены правильно
- Проверьте доступность хоста БД

### Ошибка аутентификации
- Убедитесь, что JWT_SECRET_KEY установлен
- Проверьте формат токена: `Bearer <token>`
- Убедитесь, что токен не истек

### Ошибки прав доступа
- Проверьте роль пользователя
- Убедитесь, что преподаватель привязан к курсу
- Проверьте, что пользователь существует в системе
