# IBO-TS backend, always-on image (API + scanner + Telegram + agents in ONE process).
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN pip install -r requirements.txt
COPY backend /app/backend
COPY scanner /app/scanner
COPY auto_set_full /app/auto_set_full
WORKDIR /app/backend
EXPOSE 8080
CMD ["python", "main.py"]
