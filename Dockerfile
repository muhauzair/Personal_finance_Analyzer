FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py ./
COPY database/ database/
COPY dsa/ dsa/
COPY templates/ templates/
COPY Static/ Static/
USER 10001
CMD ["sh", "-c", "exec gunicorn --workers 1 --timeout 120 --bind 0.0.0.0:${PORT:-8080} app:app"]
