FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libegl1 libgles2 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/* && useradd -m -u 10001 fitova
WORKDIR /app
COPY engine /app/engine
COPY backend /app/backend
RUN pip install --no-cache-dir -e "/app/engine[pose]" -e "/app/backend[postgres]"
USER fitova
WORKDIR /app/backend
ENV FITOVA_MODEL_DIR=/home/fitova/.cache/fitova
EXPOSE 8000
CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
