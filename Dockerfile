FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=7860

WORKDIR /app

# Cài đặt thư viện cho bản Web gọn nhẹ (không cần GUI X11 hay loa vật lý trên Server)
COPY requirements-web.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements-web.txt

# Sao chép mã nguồn cần thiết
COPY core/ ./core/
COPY exercises/ ./exercises/
COPY web/ ./web/
COPY web_app.py ./

# Cấp quyền ghi thư mục SQLite cho non-root user (tương thích Hugging Face Spaces uid=1000 & Render)
RUN mkdir -p /app/data && chmod -R 777 /app/data

EXPOSE 7860

CMD ["sh", "-c", "uvicorn web_app:app --host 0.0.0.0 --port ${PORT:-7860}"]
