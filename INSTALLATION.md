# GhostMesh Installation Guide

Complete setup instructions for local development and production deployment.

## Table of Contents
1. [Local Development](#local-development)
2. [Docker Setup](#docker-setup)
3. [Production Deployment](#production-deployment)
4. [Database Management](#database-management)
5. [Troubleshooting](#troubleshooting)

## Local Development

### Prerequisites
- Python 3.9+
- PostgreSQL 12+
- Redis 6+
- Node.js 16+ (optional, for frontend)
- Git

### Step 1: Clone Repository
```bash
git clone https://github.com/ghostmesh/ghostmesh.git
cd ghostmesh
```

### Step 2: Create Virtual Environment
```bash
# macOS/Linux
python3 -m venv venv
source venv/bin/activate

# Windows
python -m venv venv
venv\Scripts\activate
```

### Step 3: Install Dependencies
```bash
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
```

### Step 4: Configure Environment
```bash
# Copy example file
cp .env.example .env

# Edit .env with your settings
nano .env
```

Required settings:
```
DEBUG=True
SECRET_KEY=dev-secret-key-change-in-production
DB_NAME=ghostmesh_db
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=localhost
DB_PORT=5432
REDIS_HOST=localhost
REDIS_PORT=6379
ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8000
```

### Step 5: Setup PostgreSQL
```bash
# Create database and user
createuser ghostmesh
createdb ghostmesh_db -O ghostmesh

# Or with psql
psql
CREATE USER ghostmesh WITH PASSWORD 'postgres';
CREATE DATABASE ghostmesh_db OWNER ghostmesh;
GRANT ALL PRIVILEGES ON DATABASE ghostmesh_db TO ghostmesh;
\q
```

### Step 6: Setup Redis
```bash
# macOS (Homebrew)
brew install redis
brew services start redis

# Ubuntu
sudo apt-get install redis-server
sudo systemctl start redis-server

# Docker
docker run -d -p 6379:6379 redis:7-alpine
```

### Step 7: Initialize Database
```bash
# Run migrations
python manage.py makemigrations
python manage.py migrate

# Create default data
python manage.py init_db

# Create admin user
python manage.py createsuperuser
```

### Step 8: Run Development Server
```bash
# Terminal 1: Daphne (WebSocket + HTTP)
daphne -b 0.0.0.0 -p 8000 ghostmesh.asgi:application

# Terminal 2: Serve frontend
cd frontend
python -m http.server 3000

# Optional Terminal 3: Celery worker (if using background tasks)
celery -A ghostmesh worker -l info
```

### Step 9: Access Application
- Frontend: http://localhost:3000
- API: http://localhost:8000/api/v1/
- Admin: http://localhost:8000/admin/

## Docker Setup

### Quick Start with Docker Compose
```bash
docker-compose up -d

# Initialize database
docker-compose exec web python manage.py migrate
docker-compose exec web python manage.py init_db

# View logs
docker-compose logs -f web
```

### Individual Containers

**PostgreSQL**
```bash
docker run -d \
  --name ghostmesh-postgres \
  -e POSTGRES_DB=ghostmesh_db \
  -e POSTGRES_USER=ghostmesh \
  -e POSTGRES_PASSWORD=postgres \
  -p 5432:5432 \
  postgres:15-alpine
```

**Redis**
```bash
docker run -d \
  --name ghostmesh-redis \
  -p 6379:6379 \
  redis:7-alpine
```

**Django App**
```bash
docker build -t ghostmesh:latest .

docker run -d \
  --name ghostmesh-web \
  -p 8000:8000 \
  -e DEBUG=False \
  -e SECRET_KEY=your-secret-key \
  -e DB_HOST=postgres \
  -e REDIS_HOST=redis \
  --link ghostmesh-postgres:postgres \
  --link ghostmesh-redis:redis \
  ghostmesh:latest
```

## Production Deployment

### Render.com Deployment

1. **Push to GitHub**
```bash
git remote add origin https://github.com/yourusername/ghostmesh.git
git push -u origin main
```

2. **Connect Render Account**
- Sign up at render.com
- Connect your GitHub account

3. **Create Services**

**PostgreSQL Database**
- Create → PostgreSQL
- Name: ghostmesh-postgres
- Database: ghostmesh_db
- User: ghostmesh
- Save connection string

**Redis**
- Create → Redis
- Name: ghostmesh-redis
- Plan: Starter
- Save connection string

**Web Service**
- Create → Web Service
- Connect GitHub repository
- Environment: Python
- Build Command: `pip install -r requirements.txt && python manage.py collectstatic --noinput`
- Start Command: `daphne -b 0.0.0.0 -p $PORT ghostmesh.asgi:application`

4. **Set Environment Variables**
In Web Service Settings → Environment:
```
DEBUG=False
SECRET_KEY=<random 50+ char string>
DB_NAME=ghostmesh_db
DB_USER=ghostmesh
DB_PASSWORD=<secure password>
DB_HOST=<postgres-internal-host>
DB_PORT=5432
REDIS_HOST=<redis-internal-host>
REDIS_PORT=6379
ALLOWED_HOSTS=<your-render-domain>.onrender.com
CORS_ALLOWED_ORIGINS=https://<your-render-domain>.onrender.com
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
```

5. **Deploy**
- Deploy service
- Run migrations:
```bash
# In Render shell
python manage.py migrate
python manage.py init_db
```

### AWS Deployment

**EC2 + RDS + ElastiCache**

```bash
# SSH into EC2 instance
ssh -i key.pem ec2-user@your-instance-ip

# Install dependencies
sudo yum update -y
sudo yum install python39 python39-pip postgresql postgresql-devel -y
sudo amazon-linux-extras install redis6 -y

# Clone repo
git clone https://github.com/ghostmesh/ghostmesh.git
cd ghostmesh

# Setup venv
python3.9 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Configure
cp .env.example .env
nano .env
# Set RDS and ElastiCache endpoints

# Run
daphne -b 0.0.0.0 -p 8000 ghostmesh.asgi:application &
```

**Use Nginx Reverse Proxy**
```nginx
server {
    listen 443 ssl;
    server_name yourdomain.com;
    
    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;
    
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # WebSocket support
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

## Database Management

### Migrations
```bash
# Create migrations
python manage.py makemigrations chat

# View migration status
python manage.py showmigrations

# Apply migrations
python manage.py migrate

# Rollback (dangerous!)
python manage.py migrate chat 0001_initial
```

### Backup
```bash
# PostgreSQL backup
pg_dump ghostmesh_db > backup.sql

# Restore
psql ghostmesh_db < backup.sql

# Docker backup
docker exec ghostmesh-postgres pg_dump -U ghostmesh ghostmesh_db > backup.sql
```

### Troubleshooting Migrations
```bash
# View SQL for migration
python manage.py sqlmigrate chat 0001

# Force mark as applied
python manage.py migrate chat --fake 0001

# Create empty migration
python manage.py makemigrations chat --empty chat --name fix_something
```

## Troubleshooting

### WebSocket Connection Refused
```bash
# Check Daphne is running
netstat -an | grep 8000

# Check Redis is running
redis-cli ping
# Should return: PONG

# Check firewall
sudo ufw status
sudo ufw allow 8000

# Check logs
docker-compose logs web
```

### Database Connection Error
```bash
# Test PostgreSQL connection
psql -U ghostmesh -d ghostmesh_db -h localhost

# Check credentials in .env
cat .env | grep DB_

# Reset database
dropdb ghostmesh_db
createdb ghostmesh_db -O ghostmesh
python manage.py migrate
```

### Redis Connection Error
```bash
# Test Redis
redis-cli ping

# Check configuration
redis-cli CONFIG GET "*"

# Clear Redis cache
redis-cli FLUSHALL
```

### Static Files Not Found
```bash
# Collect static files
python manage.py collectstatic --noinput

# Check STATIC_ROOT setting
python manage.py shell
>>> from django.conf import settings
>>> settings.STATIC_ROOT
```

### Encryption Errors
```bash
# Browser console check
console.log(window.crypto)

# Clear IndexedDB
// In browser dev tools:
// Clear site storage
// Delete all IndexedDB databases
// Reload page

# Check Web Crypto API support
// All modern browsers support it
// Check: https://caniuse.com/webcryptoapi
```

### High Memory Usage
```bash
# Check process memory
ps aux | grep daphne

# Limit Daphne workers
daphne -b 0.0.0.0 -p 8000 --workers 2 ghostmesh.asgi:application

# Monitor
top -p <daphne-pid>
```

### CORS Errors
```bash
# Check CORS_ALLOWED_ORIGINS in .env
cat .env | grep CORS

# Test OPTIONS request
curl -i -X OPTIONS \
  -H "Access-Control-Request-Method: GET" \
  http://localhost:8000/api/v1/rooms/
```

## Performance Tuning

### PostgreSQL
```sql
-- Connection pooling (add to settings.py)
DATABASES = {
    'default': {
        'CONN_MAX_AGE': 600,  # Keep connections alive
        'OPTIONS': {
            'connect_timeout': 10,
        }
    }
}

-- Index optimization
CREATE INDEX idx_messages_room_created 
ON chat_encryptedmessage(room_id, created_at);

CREATE INDEX idx_members_room_active 
ON chat_roommember(room_id, is_active);
```

### Redis
```bash
# Optimize Redis memory
CONFIG SET maxmemory-policy allkeys-lru
CONFIG SET maxmemory 2gb
CONFIG REWRITE
```

### Django
```python
# settings.py optimizations
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': 'redis://127.0.0.1:6379/1',
    }
}

# Use database connections efficiently
DATABASE_CONNECTION_POOLING = True

# Enable query caching
QUERY_CACHE_TIMEOUT = 300
```

## Support & Resources

- **Documentation**: See README.md
- **GitHub Issues**: Report bugs
- **Email**: support@ghostmesh.local
- **Security**: security@ghostmesh.local

---

Last updated: 2024-01-16
