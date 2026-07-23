FROM python:3.12-slim

WORKDIR /app

COPY ingestion/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY ingestion/ ingestion/

CMD ["python", "ingestion/fetch_station_status.py"]
