FROM python:3.13-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY kungfu_chess/ ./kungfu_chess/

# No CMD — each service in docker-compose.yml sets its own command
