# OpenAlex Parser

Учебный MVP для поиска авторов и публикаций через OpenAlex API с сохранением результатов в локальную базу и экспортом в CSV.

## Возможности

- Поиск **авторов** по имени или ORCID
- Поиск **публикаций** по названию или DOI
- Отображение результатов в таблице
- Скачивание результатов в CSV
- Автоматическое сохранение найденных записей в SQLite

## Стек

| Слой | Технологии |
|------|------------|
| Frontend | Streamlit, pandas, requests |
| Backend | FastAPI, Pydantic, Uvicorn |
| Данные | SQLAlchemy, SQLite |
| Внешний API | OpenAlex (httpx) |
| Развёртывание | Docker, Docker Compose |

## Запуск

Из корня проекта:

```bash
docker compose up --build
```

После запуска:

- **Веб-интерфейс:** http://localhost:8501
- **Backend API:** http://localhost:8000

Остановка:

```bash
docker compose down
```

## Переменные окружения

`OPENALEX_API_KEY` - Ключ доступа к OpenAlex API - обязательно (можно получить на https://openalex.org/settings/api-key)
`BACKEND_URL` - URL backend для frontend (в контейнере задаётся автоматически) 