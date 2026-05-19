FROM python:3.11-alpine

WORKDIR /app

# Install system dependencies
RUN apk add --no-cache \
    postgresql-client \
    gcc \
    musl-dev \
    linux-headers \
    g++ \
    && rm -rf /var/cache/apk/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy project
COPY . .

# Collect static files
RUN python manage.py collectstatic --noinput

# Create non-root user
RUN adduser -D ghostmesh && \
    chown -R ghostmesh:ghostmesh /app
USER ghostmesh

EXPOSE 8000

CMD ["daphne", "-b", "0.0.0.0", "-p", "8000", "ghostmesh.asgi:application"]
