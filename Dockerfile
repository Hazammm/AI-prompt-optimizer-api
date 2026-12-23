FROM python:3.13-slim

ARG INSTALL_LOCAL_AI=true

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/home/app/huggingface

RUN useradd --create-home app && install -d -o app -g app "$HF_HOME"

WORKDIR /app

COPY requirements.txt requirements-local-ai.txt ./
RUN pip install --no-cache-dir -r requirements.txt
RUN if [ "$INSTALL_LOCAL_AI" = "true" ]; then \
        pip install --no-cache-dir -r requirements-local-ai.txt \
            --extra-index-url https://download.pytorch.org/whl/cpu; \
    fi

COPY . .

USER app
EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && exec uvicorn apps.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
