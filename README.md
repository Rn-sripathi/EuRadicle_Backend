# Certificate Management Backend API

FastAPI backend for certificate management with MongoDB, supporting user form submission, certificate downloads, and admin authentication.

## Quick Start

### 1. Setup Environment

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file and configure
cp .env.example .env
# Edit .env with your settings (MongoDB URL, secrets, etc.)
```

### 2. Configure Environment Variables

Edit `.env` file:

```env
MONGODB_URL=mongodb://localhost:27017
DATABASE_NAME=certificate_db
JWT_SECRET_KEY=your-super-secret-jwt-key
ADMIN_SECRET_KEY=your-admin-registration-secret
ALLOWED_ORIGINS=https://your-framer-site.framer.app
```

### 3. Run the Server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API will be available at `http://localhost:8000`

## API Documentation

- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

## Endpoints

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/api/users` | POST | - | Submit user form |
| `/api/certificates/{cert_no}` | GET | - | Download certificate |
| `/api/certificates/{cert_no}/verify` | GET | - | Verify certificate exists |
| `/api/admin/signup` | POST | Secret | Register admin |
| `/api/admin/login` | POST | - | Admin login |
| `/api/admin/logout` | POST | JWT | Admin logout |
| `/api/admin/me` | GET | JWT | Get admin info |
| `/api/admin/certificates` | POST | JWT | Upload certificate |
| `/api/admin/certificates` | GET | JWT | List certificates |
| `/api/admin/certificates/{id}` | DELETE | JWT | Delete certificate |

## Security Features

- JWT authentication with token blacklisting
- bcrypt password hashing
- Rate limiting (configurable per endpoint)
- CORS protection
- Input validation with Pydantic
