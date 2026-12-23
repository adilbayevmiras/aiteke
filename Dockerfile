FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd --no-create-home --shell /usr/sbin/nologin aiteke
USER aiteke
EXPOSE 8080
CMD ["sh", "-c", "gunicorn --workers 1 --threads 8 --timeout 90 --bind 0.0.0.0:${PORT:-8080} app:app"]
