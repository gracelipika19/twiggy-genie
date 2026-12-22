FROM python:3.11-slim
WORKDIR /service/backend
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ .
COPY data/restaurants.json data/dishes.json data/intents.json /service/data/
USER 10001
ENV PORT=8000
CMD ["sh", "-c", "python -m app.startup && exec python -m uvicorn app.main:app --host 0.0.0.0 --port \"$PORT\""]
