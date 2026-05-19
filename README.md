# GhostMesh - Encrypted Realtime Chat Platform

![GhostMesh](https://img.shields.io/badge/security-encrypted-brightgreen) ![Status](https://img.shields.io/badge/status-production--ready-blue) ![License](https://img.shields.io/badge/license-MIT-green)

A production-grade, end-to-end encrypted realtime chat platform with a cyberpunk aesthetic. Built with Django, Channels, PostgreSQL, Redis, and vanilla JavaScript.

## Features

### Security & Encryption
- **End-to-End Encryption**: X25519 ECDH key exchange + AES-GCM message encryption
- **Server Zero-Knowledge**: Server never sees plaintext messages
- **Device Fingerprinting**: Multi-device session management with fingerprint validation
- **Security Dashboard**: Monitor active sessions and suspicious login attempts
- **OWASP Compliance**: Implements Top 10 protections

### Realtime Messaging
- **WebSocket Support**: Django Channels with Redis channel layers
- **Encrypted P2P File Transfer**: Direct relay through server (no storage)
- **Typing Indicators**: Real-time presence updates
- **Message Queue & Retry**: Automatic reconnection and message delivery
- **Disappearing Messages**: Time-based message expiration

### User Management
- **Anonymous Identities**: No email required, pure pseudonymity
- **Optional Persistence**: Create accounts for password recovery
- **Guest Sessions**: Ephemeral identities destroyed on logout
- **Avatar Sigils**: Unique cryptographic avatars

### Room System
- **Public Rooms**: Open to all authenticated users
- **Private Rooms**: Invite-only with access control
- **Blackout Rooms**: Temporary auto-delete rooms
- **Room Members List**: Live presence with online indicators

### Cyberpunk UI
- **Dark Theme**: Custom cyberpunk aesthetic (#0a0e27 + neon accents)
- **Glassmorphism**: Frosted glass effect panels
- **Animations**: Smooth transitions and glitch effects
- **Responsive**: Mobile-first design
- **Terminal Style**: Monospace fonts and grid overlays

## Architecture

```
ghostmesh/
├── ghostmesh/              # Django project settings
│   ├── settings.py         # Security-hardened config
│   ├── asgi.py            # Daphne ASGI config
│   ├── wsgi.py            # Gunicorn WSGI config
│   └── urls.py            # URL routing
├── chat/                  # Django app
│   ├── models.py          # Database models
│   ├── views.py           # REST API views
│   ├── consumers.py       # WebSocket consumers
│   ├── serializers.py     # Data validation
│   ├── authentication.py  # Token & device auth
│   └── middleware.py      # Security headers
├── frontend/              # Vanilla JS frontend
│   ├── index.html        # Main UI
│   ├── css/              # Theme & components
│   └── js/               # ES6 modules
│       ├── crypto/       # Encryption system
│       ├── storage/      # IndexedDB layer
│       ├── websocket/    # Real-time messaging
│       ├── api/          # REST client
│       └── ui/           # UI renderer
├── requirements.txt       # Python dependencies
├── Dockerfile            # Container config
└── docker-compose.yml    # Local dev setup
```

## Stack

**Backend**
- Django 4.2 (Web framework)
- Django REST Framework (API)
- Django Channels (WebSocket)
- Daphne/ASGI (Async server)
- PostgreSQL (Database)
- Redis (Channel layers)
- Gunicorn (Production WSGI)

**Frontend**
- Vanilla ES6+ JavaScript (no frameworks)
- Web Crypto API (encryption)
- IndexedDB (local caching)
- WebSocket API (realtime)
- CSS3 (glassmorphism, animations)
- Font Awesome (icons)
- Google Poppins (typography)

**Deployment**
- Docker & Docker Compose
- Render.com (cloud hosting)
- WhiteNoise (static files)
- Environment variables (.env)

## Quick Start

### Development

1. **Clone and setup**
```bash
cd ghostmesh
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

2. **Configure environment**
```bash
cp .env.example .env
# Edit .env with your settings
```

3. **Initialize database**
```bash
python manage.py makemigrations
python manage.py migrate
python manage.py init_db
```

4. **Run dev server**
```bash
# Terminal 1: Daphne (WebSocket + HTTP)
daphne -b 0.0.0.0 -p 8000 ghostmesh.asgi:application

# Terminal 2: Serve frontend static files
python -m http.server 3000 -d frontend
```

5. **Access**
- Frontend: http://localhost:3000
- API: http://localhost:8000/api/v1/
- Admin: http://localhost:8000/admin/ (user: admin / password: admin)

### Docker

```bash
docker-compose up -d

# Initialize database
docker-compose exec web python manage.py migrate
docker-compose exec web python manage.py init_db
```

Access at http://localhost:8000

## Encryption Details

### Key Exchange (X25519)
1. Client generates X25519 keypair on first login
2. Public key uploaded to server (used for user identification)
3. When user joins room, retrieve other users' public keys
4. Perform ECDH with each user's public key to derive shared secret
5. AES-GCM uses this shared secret for message encryption

### Message Encryption (AES-GCM)
- **Algorithm**: AES-256-GCM
- **Nonce**: 96-bit (12 bytes) random IV
- **Tag**: 128-bit (16 bytes) authentication tag
- **Plaintext**: Never transmitted to server
- **Format**: Base64 encoded ciphertext, nonce, and tag

### Device Fingerprinting
- Browser characteristics hashing (SHA-256)
- User agent, language, timezone, platform
- Canvas fingerprinting (optional)
- Prevents session hijacking across devices

## API Endpoints

### Authentication
- `POST /api/v1/auth/guest-login/` - Create ephemeral identity
- `POST /api/v1/auth/login/` - Recover persistent identity
- `POST /api/v1/auth/logout/` - End session
- `POST /api/v1/auth/refresh/` - Extend session

### Identities
- `GET /api/v1/identities/me/` - Current user
- `GET /api/v1/identities/online/` - Online users
- `GET /api/v1/identities/{id}/` - User by ID

### Rooms
- `GET /api/v1/rooms/` - List rooms
- `POST /api/v1/rooms/` - Create room
- `GET /api/v1/rooms/{id}/` - Get room
- `POST /api/v1/rooms/{id}/join/` - Join room
- `POST /api/v1/rooms/{id}/leave/` - Leave room

### Messages
- `GET /api/v1/messages/` - List messages
- `POST /api/v1/messages/{id}/mark_read/` - Mark as read

### Security
- `GET /api/v1/device-sessions/` - User's sessions
- `POST /api/v1/device-sessions/{id}/revoke/` - Revoke session
- `GET /api/v1/security-events/` - Security log

## WebSocket Protocol

### Connection
```
ws://localhost:8000/ws/chat/{room_id}/?token={token}&device_fingerprint={fp}
```

### Message Types

**Send: encrypted_message**
```json
{
  "type": "encrypted_message",
  "ciphertext": "base64-encoded",
  "nonce": "base64-12bytes",
  "tag": "base64-16bytes",
  "message_type": "text"
}
```

**Receive: encrypted_message**
```json
{
  "type": "encrypted_message",
  "message_id": "uuid",
  "ciphertext": "base64-encoded",
  "nonce": "base64-12bytes",
  "tag": "base64-16bytes",
  "sender_codename": "user123",
  "sender_fingerprint": "sha256-hash",
  "timestamp": "2024-01-01T00:00:00Z"
}
```

**Send: typing**
```json
{
  "type": "typing",
  "is_typing": true
}
```

**Receive: typing_indicator**
```json
{
  "type": "typing_indicator",
  "user_codename": "user123",
  "is_typing": true
}
```

## Environment Variables

```
# Core
DEBUG=False
SECRET_KEY=your-secret-key
ALLOWED_HOSTS=localhost,127.0.0.1

# Database
DB_NAME=ghostmesh_db
DB_USER=postgres
DB_PASSWORD=password
DB_HOST=localhost
DB_PORT=5432

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379

# CORS
CORS_ALLOWED_ORIGINS=http://localhost:3000

# Security
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
```

## Security Considerations

### Production Checklist
- [ ] Change `SECRET_KEY` to random 50+ char string
- [ ] Set `DEBUG=False`
- [ ] Use HTTPS only (`SECURE_SSL_REDIRECT=True`)
- [ ] Set strong database password
- [ ] Configure email for password recovery
- [ ] Enable HSTS headers
- [ ] Use managed PostgreSQL (RDS, Render, etc.)
- [ ] Use managed Redis (ElastiCache, Render, etc.)
- [ ] Setup automated backups
- [ ] Monitor security events
- [ ] Rate limit API endpoints
- [ ] Use strong admin credentials

### Known Limitations
- No database-level encryption (use TDE/EBS encryption)
- File transfers stored in memory (set timeout)
- No end-to-end group key management
- Single-server architecture (scale with load balancing)

## Deployment (Render.com)

1. Create Render account
2. Connect GitHub repository
3. Create PostgreSQL instance
4. Create Redis instance
5. Create Web Service pointing to `manage.py`
6. Set environment variables
7. Deploy!

See `render.yaml` for blueprint configuration.

## Development

### Running Tests
```bash
python manage.py test
```

### Code Formatting
```bash
black .
isort .
```

### Linting
```bash
pylint chat/
flake8 chat/
```

## Troubleshooting

### WebSocket connection refused
- Check Redis is running: `redis-cli ping`
- Verify Daphne is listening: `netstat -an | grep 8000`
- Check CORS origins in settings

### Message encryption failing
- Verify browser supports Web Crypto API
- Check device fingerprint matches server
- Clear IndexedDB and re-login

### Database migration errors
- Ensure PostgreSQL is running
- Check DB credentials in .env
- Run: `python manage.py makemigrations chat`

## License

MIT License - See LICENSE file

## Contributing

Contributions welcome! Please:
1. Fork repository
2. Create feature branch
3. Write tests
4. Submit pull request

## Security Disclosure

Please report security vulnerabilities to security@ghostmesh.local

## Support

- Docs: See README.md
- Issues: GitHub Issues
- Email: beelyboss100@gmail.com
- author beelyn smith (pain)
---

**GhostMesh** - Building encrypted communication for a decentralized future.
# Ghostmesh
# Ghostmesh
