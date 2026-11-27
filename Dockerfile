FROM python:3.11-slim
WORKDIR /service
RUN pip install --no-cache-dir poetry
ENV POETRY_VIRTUALENVS_CREATE=false \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
COPY pyproject.toml poetry.lock ./
RUN poetry install --only main --no-root
COPY app ./app
COPY src ./src
# Exécuter le service sans les droits root
RUN useradd --create-home --uid 1000 appuser
USER appuser
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
