FROM python:3.11-slim AS backend

WORKDIR /app

COPY pyproject.toml .
RUN pip install --no-cache-dir poetry && \
    poetry config virtualenvs.create false && \
    poetry install --no-dev --no-interaction --no-ansi || \
    pip install --no-cache-dir fastapi uvicorn pandas numpy python-dotenv yfinance ta textblob nltk scipy openai langchain langgraph pydantic httpx sqlalchemy colorama questionary rich

COPY src/ src/
COPY app/ app/

EXPOSE 8000

CMD ["uvicorn", "app.backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
