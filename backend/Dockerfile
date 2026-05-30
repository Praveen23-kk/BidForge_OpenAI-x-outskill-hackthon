FROM python:3.10-slim

WORKDIR /app

# Install build dependencies to support any compiled packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY . .

# Bind to 0.0.0.0 on the port supplied by Cloud Run ($PORT)
CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
