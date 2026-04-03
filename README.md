<p align="center">
  <img src="https://img.shields.io/badge/Django-5.2.7-092E20?logo=django&logoColor=white" alt="Django" />
  <img src="https://img.shields.io/badge/DRF-3.16-FF1709?logo=django&logoColor=white" alt="DRF" />
  <img src="https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/PostgreSQL-14-4169E1?logo=postgresql&logoColor=white" alt="PostgreSQL" />
  <img src="https://img.shields.io/badge/Redis-7-DC382D?logo=redis&logoColor=white" alt="Redis" />
  <img src="https://img.shields.io/badge/Channels-4.3-FF6B6B?logo=django&logoColor=white" alt="Channels" />
</p>

<h1 align="center">MedFlow Backend</h1>

<p align="center">
  <strong>Django REST API + WebSockets for Healthcare SaaS</strong>
</p>

<p align="center">
  A robust, scalable backend powering the MedFlow healthcare platform. 
  Built with <strong>Django 5</strong>, <strong>Django REST Framework</strong>, and <strong>Django Channels</strong> 
  for real-time capabilities.
</p>

---

## 👥 Team & Methodology

**Developed collaboratively by:**
- **Nourhene Ferchichi** — Full Stack Engineer & Database Architect
- **Malak Benhassine** — Frontend Engineer
- **Jesser Mdimegh** — Full-Stack Developer
- **Badii Msalmi** — Backend & DevOps Lead

**Methodology:** Agile (Scrum) — Iterative development with real-time feedback integration and bi-weekly sprints.

---

## 🏥 About MedFlow

> *"Digitalizing private healthcare in Tunisia, one clinic at a time."*

**MedFlow** is a secure, scalable **SaaS platform** designed to help private clinics transition into the digital era. It eliminates paper files, phone call chaos, and manual prescription management.

### Key Capabilities

| Feature | Description |
|---------|-------------|
| **Real-time Appointments** | Instant scheduling with WebSocket notifications to all connected clients |
| **Patient Management** | Complete medical records, consultation history, diagnoses & treatments |
| **Billing & Payments** | Invoice management with Stripe integration for online payments |
| **AI Diagnostics** | BioMistral-7B powered diagnostic suggestions for doctors |
| **PDF Generation** | Server-side prescription & invoice PDF generation |
| **Multi-Tenant** | Complete clinic isolation with tenant-based data segregation |

---

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           MedFlow Backend API                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐ │
│  │   accounts  │  │ appointment │  │   billing   │  │      medical        │ │
│  │   (Users)   │  │  (Calendar) │  │  (Invoices) │  │  (Records/PDFs)     │ │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └──────────┬──────────┘ │
│         │                │                │                    │            │
│  ┌──────┴────────────────┴────────────────┴────────────────────┴──────────┐ │
│  │                     Django REST Framework (API Layer)                 │ │
│  ├───────────────────────────────────────────────────────────────────────┤ │
│  │  JWT Auth (SimpleJWT)  │  Django Filters  │  CORS  │  Prometheus     │ │
│  └───────────────────────────────────────────────────────────────────────┘ │
│                                    │                                        │
│  ┌─────────────────────────────────┴─────────────────────────────────────┐  │
│  │                         Real-Time Layer (WebSockets)                 │  │
│  │   Django Channels → Redis Channel Layer → Daphne ASGI Server         │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                    │                                        │
│         ┌────────────────────────┼────────────────────────┐              │
│         ▼                        ▼                        ▼              │
│  ┌──────────────┐      ┌──────────────┐      ┌──────────────────┐        │
│  │  PostgreSQL  │      │    Redis     │      │  Stripe API      │        │
│  │  (Primary)   │      │  (Cache/WS)  │      │  (Payments)      │        │
│  └──────────────┘      └──────────────┘      └──────────────────┘        │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
                              │
                              ▼
                    ┌─────────────────────┐
                    │  MedFlow Next.js    │
                    │     Frontend        │
                    └─────────────────────┘
```

---

## 🎯 Role-Based Access Control (RBAC)

| Role | Access Level | Key Endpoints |
|------|--------------|---------------|
| **Administrator** | Super Admin — Multi-clinic management | `/api/clinique/*`, `/api/accounts/*` |
| **Clinic Manager** | Full clinic control | `/api/appointments/*`, `/api/invoices/*`, `/api/medical/*` |
| **Doctor** | Medical workspace | Agenda, consultations, prescriptions, patient records |
| **Receptionist** | Front desk operations | Appointments, billing, patient registration |
| **Patient** | Self-service portal | Book appointments, view history, download prescriptions |

---

## 🛠️ Tech Stack

### Core Framework
| Technology | Version | Purpose |
|------------|---------|---------|
| **Django** | 5.2.7 | Web framework & ORM |
| **Django REST Framework** | 3.16 | REST API construction |
| **Python** | 3.11+ | Programming language |
| **Gunicorn** | 23.0 | WSGI HTTP Server |
| **Uvicorn** | - | ASGI server for async |

### Authentication & Security
| Technology | Purpose |
|------------|---------|
| **django-rest-framework-simplejwt** | JWT token authentication |
| **django-cors-headers** | Cross-Origin Resource Sharing |
| **Token Blacklist** | Secure logout with token revocation |

### Database & Storage
| Technology | Purpose |
|------------|---------|
| **PostgreSQL** | Primary relational database |
| **psycopg2-binary** | PostgreSQL adapter |
| **django-prometheus** | Database query metrics |
| **django-filter** | Advanced query filtering |

### Real-Time & Async
| Technology | Purpose |
|------------|---------|
| **Django Channels** | WebSocket support |
| **channels_redis** | Redis channel layer |
| **Daphne** | ASGI server |
| **Autobahn** | WebSocket protocol implementation |
| **Redis** | Pub/sub messaging & caching |

### AI & PDF
| Technology | Purpose |
|------------|---------|
| **BioMistral-7B** | AI medical diagnostic model |
| **aiohttp** | Async HTTP for AI API calls |
| **ReportLab** | PDF generation (invoices, prescriptions) |
| **Pillow** | Image processing |

### Payments & External
| Technology | Purpose |
|------------|---------|
| **Stripe** | Payment processing |
| **python-dotenv** | Environment management |

---

## 📁 Project Structure

```
med-flow-server/
├── medflow_backend/              # Django project configuration
│   ├── settings.py               # Main settings (JWT, DB, Channels)
│   ├── urls.py                   # Root URL routing
│   ├── asgi.py                   # ASGI config for WebSockets
│   └── wsgi.py                   # WSGI config
│
├── accounts/                     # User management & authentication
│   ├── models.py                 # User, Admin, Manager, Medecin, Receptionniste, Patient
│   ├── views.py                  # JWT login, register, profile
│   ├── serializers.py            # User serializers with role handling
│   ├── urls.py                   # /api/accounts/* routes
│   └── permissions.py          # Custom permission classes
│
├── clinique/                     # Multi-tenant clinic management
│   ├── models.py                 # Clinique with tenant_id
│   ├── views.py                  # CRUD for clinics
│   └── urls.py                   # /api/clinique/* routes
│
├── appointment/                  # Appointment scheduling
│   ├── models.py                 # Appointment, DoctorAvailability
│   ├── views.py                  # Booking API with availability checks
│   ├── serializers.py            # Appointment serializers
│   └── urls.py                   # /api/appointments/* routes
│
├── medical/                      # Medical records & prescriptions
│   ├── models.py                 # MedicalRecord, MedicalFile
│   ├── views.py                  # CRUD for medical data
│   └── urls.py                   # /api/medical/* routes
│
├── billing/                      # Invoicing & payments
│   ├── models.py                 # Invoice, InvoiceItem with auto-numbering
│   ├── views.py                  # Invoice CRUD + Stripe integration
│   ├── serializers.py            # Invoice serializers
│   ├── middleware.py             # Patient invoice redirect
│   └── urls.py                   # /api/invoices/* routes
│
├── patient/                      # Patient-specific endpoints
│   ├── views.py                  # Patient dashboard, doctors list
│   └── urls.py                   # /api/patient/* routes
│
├── AiAssistant/                  # AI medical assistant
│   ├── models.py                 # Chat history, AI suggestions
│   ├── views.py                  # Chat endpoint using BioMistral-7B
│   ├── services.py               # AI service layer
│   └── urls.py                   # /ai-assistant/* routes
│
├── tests/                        # Comprehensive test suite
│   ├── test_models/              # Model unit tests
│   └── test_views/               # API endpoint tests
│
├── templates/                    # PDF templates, email templates
├── manage.py                     # Django CLI
├── requirements.txt              # Python dependencies
├── Dockerfile                    # Container image
└── docker-compose.yml            # Local development stack
```

---

## 🗄️ Data Model Architecture

### User Hierarchy (Multi-Table Inheritance)

```
┌─────────────────────────────────────────────────────────────┐
│                      User (Abstract)                       │
│  ├─ email (PK)                                             │
│  ├─ firstname, lastname                                   │
│  ├─ user_type → ADMIN | MANAGER | DOCTOR | RECEPTIONIST | PATIENT │
│  ├─ clinique (FK)                                         │
│  └─ permissions (ArrayField)                             │
└─────────────────────────────────────────────────────────────┘
         │           │           │           │           │
         ▼           ▼           ▼           ▼           ▼
    ┌────────┐  ┌────────┐  ┌────────┐  ┌────────┐  ┌────────┐
    │ Admin  │  │Manager │  │ Medecin│  │Recept. │  │ Patient│
    │(proxy) │  │(proxy) │  │+special│  │+shift  │  │+blood  │
    │        │  │        │  │+fee    │  │+desk   │  │+insur. │
    └────────┘  └────────┘  └────────┘  └────────┘  └────────┘
```

### Core Entity Relationships

```
┌──────────────┐       ┌──────────────┐       ┌──────────────┐
│   Clinique   │◄──────│   Manager    │◄──────│    Admin     │
│  (tenant)    │   M2M │              │       │              │
└──────┬───────┘       └──────────────┘       └──────────────┘
       │
       │ 1:N
       ▼
┌──────────────┐       ┌──────────────┐       ┌──────────────┐
│   Medecin    │◄──────│  Appointment │──────►│   Patient    │
│              │   1:N │              │  N:1  │              │
└──────┬───────┘       └──────┬───────┘       └──────┬───────┘
       │                      │ 1:1                  │ 1:1
       ▼                      ▼                      ▼
┌──────────────┐       ┌──────────────┐       ┌──────────────┐
│ DoctorAvail. │       │   Invoice    │       │ MedicalFile  │
│  (schedule)  │       │   + Items    │       │  (dossier)   │
└──────────────┘       └──────┬───────┘       └──────────────┘
                            │ 0:1
                            ▼
                    ┌──────────────┐
                    │ MedicalRecord│
                    │(consultation)│
                    └──────────────┘
```

---

## 🚀 Getting Started

### Prerequisites
- **Python** 3.11+
- **PostgreSQL** 14+
- **Redis** 7+

### Installation

1. **Create virtual environment:**
   ```bash
   cd med-flow-server
   python -m venv venv
   venv\Scripts\activate  # Windows
   # source venv/bin/activate  # Linux/Mac
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Environment variables:**
   
   Create a `.env` file:
   ```env
   # Database
   DATABASE_NAME=medflow_db
   DATABASE_USER=medflow_user
   DATABASE_PASSWORD=your_password
   DATABASE_HOST=localhost
   DATABASE_PORT=5432
   
   # Redis (for Channels)
   REDIS_URL=redis://localhost:6380
   
   # Stripe
   STRIPE_SECRET_KEY=sk_test_...
   STRIPE_PUBLISHABLE_KEY=pk_test_...
   STRIPE_WEBHOOK_SECRET=whsec_...
   FRONTEND_URL=http://localhost:3000
   
   # Django
   SECRET_KEY=your_django_secret
   DEBUG=True
   ```

4. **Database setup:**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

5. **Create superuser:**
   ```bash
   python manage.py createsuperuser
   ```

6. **Run development server:**
   ```bash
   # HTTP + WebSocket (Daphne)
   python manage.py runserver
   
   # Or for production-like ASGI:
   daphne -b 0.0.0.0 -p 8000 medflow_backend.asgi:application
   ```

The API will be available at `http://localhost:8000/api/`.

---

## 🔐 Authentication Flow

### JWT Token Authentication

```
┌─────────────┐      ┌──────────────────┐      ┌─────────────┐
│   Client    │─────►│  /api/accounts/  │─────►│   Django    │
│  (Next.js)  │      │     login/       │      │   Verify    │
└─────────────┘      └──────────────────┘      └──────┬──────┘
                                                    │
                       ┌────────────────────────────┘
                       ▼
              ┌─────────────────┐
              │  JWT Response   │
              │ ├─ access_token │
              │ ├─ refresh_token│
              │ └─ user (role)  │
              └─────────────────┘
                       │
                       ▼
              ┌─────────────────┐
              │  All API calls  │
              │  Authorization  │
              │  Bearer <token> │
              └─────────────────┘
```

### Token Configuration (`settings.py`)

```python
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=60),   # Short-lived
    'REFRESH_TOKEN_LIFETIME': timedelta(days=1),    # Long-lived
    'ROTATE_REFRESH_TOKENS': True,                   # New token on refresh
    'BLACKLIST_AFTER_ROTATION': True,                # Security
}
```

---

## 🔌 API Endpoints

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/accounts/login/` | JWT login (email/password) |
| POST | `/api/accounts/register/` | User registration |
| GET | `/api/accounts/profile/` | Get current user |
| PUT | `/api/accounts/profile/` | Update profile |
| POST | `/api/accounts/logout/` | Blacklist token |

### Clinics (Multi-Tenant)
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET/POST | `/api/clinique/` | List/Create clinics |
| GET/PUT/DELETE | `/api/clinique/{id}/` | Clinic detail |

### Appointments
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET/POST | `/api/appointments/` | List/Create appointments |
| GET/PUT/DELETE | `/api/appointments/{id}/` | Appointment detail |
| POST | `/api/appointments/{id}/pay/` | Process payment |

### Medical Records
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET/POST | `/api/medical/records/` | Medical records |
| GET/PUT/DELETE | `/api/medical/records/{id}/` | Record detail |
| GET | `/api/medical/files/{patient_id}/` | Patient medical file |

### Billing & Invoices
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET/POST | `/api/invoices/` | List/Create invoices |
| GET | `/api/invoices/dashboard/` | Financial stats |
| GET | `/api/invoices/stats/monthly/` | Monthly trends |
| GET | `/api/invoices/overdue/` | Overdue invoices |
| GET | `/api/invoices/patient/{id}/` | Patient billing history |
| POST | `/api/invoices/appointments/{id}/pay/` | Pay for appointment |

### AI Assistant
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/ai-assistant/chat/` | AI medical chat |
| GET | `/ai-assistant/suggestions/` | Diagnostic suggestions |

### Webhooks
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/webhooks/stripe/` | Stripe payment webhooks |

---

## ⚡ Real-Time Features (WebSockets)

### Architecture

```
┌──────────┐      ┌──────────────┐      ┌──────────────┐      ┌──────────┐
│ Client 1 │◄────►│              │◄────►│              │◄────►│ Client 2 │
│(Doctor)  │  WS  │   Daphne     │      │    Redis     │      │(Patient) │
└──────────┘      │   (ASGI)     │      │  (Channel)   │      └──────────┘
                  └──────┬───────┘      └──────────────┘
                         │
                  ┌──────┴───────┐
                  │ Django       │
                  │ Consumers    │
                  └──────────────┘
```

### Use Cases
- **Live appointment updates** — When a patient books, doctor's calendar updates instantly
- **Notification system** — Payment confirmations, appointment reminders
- **Patient flow tracking** — Receptionist sees patient arrivals in real-time

### Channel Layer Configuration

```python
# settings.py
CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {
            "hosts": [("127.0.0.1", 6380)],
        },
    },
}
```

---

## 🤖 AI Medical Assistant

### BioMistral-7B Integration

The AI assistant provides medical diagnostic suggestions using the BioMistral-7B model:

```
Doctor Input → AI Service (aiohttp) → BioMistral API → Structured Response
                    │
                    ▼
            Medical Suggestions
            (symptoms, possible diagnoses, 
             recommended tests)
```

### Configuration
```python
# settings.py
BIOMISTRAL_MODEL = 'BioMistral/BioMistral-7B'
```

---

## 💳 Stripe Payment Integration

### Test Cards

| Card Number | Scenario |
|-------------|----------|
| `4242 4242 4242 4242` | Success |
| `4000 0025 0000 3155` | Requires Authentication |
| `4000 0000 0000 9995` | Insufficient Funds |
| `4000 0000 0000 0002` | Generic Decline |
| `4000 0000 0000 0069` | Expired Card |

### Local Webhook Testing

```bash
# Install Stripe CLI
winget install stripe.stripe-cli

# Login
stripe login

# Forward webhooks to local server
stripe listen --forward-to localhost:8000/api/webhooks/stripe/
```

### Payment Flow

```
Patient → Select Appointment → Stripe Checkout → Webhook → Update Invoice Status
                                    │
                                    ▼
                           Payment Intent Created
                           (pending_payment)
```

---

## 📄 PDF Generation

### Invoice PDF
- Auto-generated invoice numbers: `INV-2025-000001`
- TVA calculations (20% default)
- Clinic branding
- QR code for payment verification

### Prescription PDF
- Doctor signature & stamp
- Medication details
- Patient information
- Printable format

**Library:** ReportLab (`reportlab==4.4.4`)

---

## 🧪 Testing

### Run Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific module
pytest tests/test_models/
pytest tests/test_views/

# Run with verbose output
pytest -v
```

### Test Structure
```
tests/
├── test_models/
│   ├── test_appointment_models.py
│   ├── test_billing_models.py
│   ├── test_clinique_models.py
│   └── test_user_models.py
└── test_views/
    ├── test_auth.py
    └── test_invoices.py
```

---

## 🐳 Docker

### Development (docker-compose)

```bash
# Start all services (Django, PostgreSQL, Redis)
docker-compose up --build

# Run migrations
docker-compose exec web python manage.py migrate

# Create superuser
docker-compose exec web python manage.py createsuperuser
```

### Production (Dockerfile)

```bash
# Build image
docker build -t medflow-backend .

# Run container
docker run -p 8000:8000 \
  -e DATABASE_URL=postgres://... \
  -e REDIS_URL=redis://... \
  -e SECRET_KEY=... \
  medflow-backend
```

### docker-compose.yml Services
- **web**: Django + Daphne (ASGI)
- **db**: PostgreSQL 14
- **redis**: Redis 7 (caching + Channels)

---

## 📊 Monitoring & Metrics

### Prometheus Integration

```python
# Middleware (settings.py)
'django_prometheus.middleware.PrometheusBeforeMiddleware',
'django_prometheus.middleware.PrometheusAfterMiddleware',
```

### Available Metrics
- Request latency
- Database query count
- Active connections
- Model instance counts

### Endpoint
```
GET /metrics — Prometheus scrape endpoint
```

---

## 🚀 Production Deployment

### Environment Variables
```env
DEBUG=False
ALLOWED_HOSTS=api.medflow.tn,localhost
SECRET_KEY=<random-50-char-string>
DATABASE_URL=postgres://user:pass@host:5432/medflow
REDIS_URL=redis://redis:6379/0
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...
```

### ASGI Server (Daphne)
```bash
daphne -b 0.0.0.0 -p 8000 medflow_backend.asgi:application
```

### Or with Gunicorn + Uvicorn Workers
```bash
gunicorn medflow_backend.asgi:application \
  -k uvicorn.workers.UvicornWorker \
  -w 4 \
  -b 0.0.0.0:8000
```

---

## 🔗 Related Projects

| Project | Description | Tech |
|---------|-------------|------|
| [MedFlow Frontend](../frontend-medflow/) | Next.js web application | Next.js 15, React 19, Tailwind |
| Infrastructure | Terraform + EKS | AWS, Kubernetes, Terraform |

---

## 📚 Documentation

- [Django Docs](https://docs.djangoproject.com/)
- [Django REST Framework](https://www.django-rest-framework.org/)
- [Django Channels](https://channels.readthedocs.io/)
- [SimpleJWT](https://django-rest-framework-simplejwt.readthedocs.io/)
- [Stripe API](https://stripe.com/docs/api)

---

<p align="center">
  <strong>Built with ❤️ in Tunisia</strong>
</p>
