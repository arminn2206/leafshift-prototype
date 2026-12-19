FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY main.py model.py grabcut.py ./
COPY dist ./dist
RUN groupadd -g 1000 appuser && useradd -m -u 1000 -g appuser appuser
USER appuser
EXPOSE 10000
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-10000}"]
