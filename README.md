# STOCKORA — Product, Inventory & Billing Management System

**Stockora** is a full-stack Product Management, Inventory Control, and Billing Management system built with **Django**, **Django REST Framework**, **Django ORM**, **PostgreSQL**, and **React (Vite)**.

---

## Key Capabilities

- **Dashboard**: Real-time summary cards (Products, Categories, Stock Quantity, Stock Purchase Value, Retail Value, Sales, Invoices, Low Stock), Sales Overview chart, Stock Overview, Category-wise distribution, Low Stock alerts, Recent Invoices, and Recently Added Products with date range presets (`Today`, `This Week`, `This Month`, `This Year`, `Custom Range`).
- **Product Management**: Complete catalog CRUD, search/filter/sort, four independent INR pricing tiers (`Wholesale Rate`, `MRP`, `Retail Price`, `Purchase Price`), stock alert thresholds, stock movement logs, and safe invoice-aware deletion (archives products referenced by existing invoices).
- **Masters**: Category Master, Unit Master (with decimal quantity support for `ML`, `L`, `KG`, `G` and whole-unit enforcement for `PCS`, `BOX`, `BTL`, `PKT`, `DZ`), Brand Master, and Payment Mode Master.
- **Product View & Billing**: Split POS billing interface with **Wholesale Rate ON/OFF** switch, historical price snapshotting on invoices, transactional negative stock protection, invoice editing with safe stock delta adjustments, invoice cancellation with stock restoration, and printer-friendly **A4** and **80mm Thermal Receipt** templates.
- **Reports**: Live database-backed Product, Stock, Sales, and Purchase/Valuation reports with date/category/product/invoice filters, print layout, **PDF export**, and **Excel (`.xlsx`) export**.
- **Settings**: General settings, Business information (reflected on printed invoices), Invoice numbering & default paper/rate settings, Stock alert configuration, and Account profile/password management.

---

## Technology Stack

### Backend
- Python 3.11+ (verified on Python 3.14)
- Django 5.2 + Django REST Framework + Django ORM
- PostgreSQL (`psycopg[binary]`)
- PyJWT (stateless access/refresh JWT auth with PostgreSQL `RevokedToken` revocation)
- `openpyxl` (Excel `.xlsx` export) & `reportlab` (PDF export)
- `python-dotenv`

### Frontend
- React 18 + Vite 6
- React Router v7
- Axios (JWT request/refresh interceptors)
- `lucide-react`
- Modular CSS with custom tokens and `@media print` A4 / 80mm thermal layouts

---

## Project Structure

```text
Stockora/
├── venv/                # Main Python virtual environment
├── backend/
│   ├── config/          # Django settings (PostgreSQL), URLs, health check, exceptions, utils
│   ├── accounts/        # Custom User, JWT authentication, profile, password management, seed command
│   ├── categories/      # Category Master model & API
│   ├── masters/         # Unit, Brand, and Payment Mode models & APIs
│   ├── products/        # Product catalog model, 4-tier pricing, safe archive
│   ├── inventory/       # Inventory & StockMovement models, transactional stock sync
│   ├── billing/         # Customer, Invoice & InvoiceItem models, Wholesale Rate ON/OFF
│   ├── reports/         # Dashboard analytics, 14 report types, PDF & Excel exporters
│   ├── settings_app/    # ApplicationSetting, BusinessSetting & SequenceCounter models
│   ├── tests/           # End-to-end backend ORM & API tests
│   └── requirements.txt
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── layouts/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── styles/
│   │   └── utils/
│   ├── .env.example
│   └── package.json
├── .env
├── .env.example
├── .gitignore
└── README.md
```

---

## Environment Configuration

1. **Backend Environment (`.env` / `backend/.env`)**:
   Copy `.env.example` to `.env` and configure your PostgreSQL database credentials and Django secret key:

   ```env
   DB_ENGINE=django.db.backends.postgresql
   DB_NAME=stockora_db
   DB_USER=postgres
   DB_PASSWORD=YOUR_POSTGRES_PASSWORD
   DB_HOST=localhost
   DB_PORT=5432

   DJANGO_SECRET_KEY=replace-with-a-strong-32-plus-char-secret-key
   DEBUG=True
   ALLOWED_HOSTS=localhost,127.0.0.1

   CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
   JWT_ACCESS_TOKEN_MINUTES=60
   JWT_REFRESH_TOKEN_DAYS=7
   ```

2. **Frontend Environment (`frontend/.env`)** *(optional for dev — Vite proxies `/api` to `http://127.0.0.1:8000` by default)*:
   ```env
   VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1
   ```

---

## PostgreSQL Database Setup (pgAdmin 4 / psql)

1. Ensure PostgreSQL is running (default port `5432`).
2. In **pgAdmin 4** (or `psql`), create the database:
   ```sql
   CREATE DATABASE stockora_db;
   ```
3. Update `DB_PASSWORD` (and `DB_USER` / `DB_NAME` / `DB_HOST` if different) in `.env`.
4. Run Django migrations and optional seed command inside `backend/`:
   ```powershell
   python manage.py makemigrations
   python manage.py migrate
   python manage.py seed_stockora
   ```

---

## Installation & Startup Commands (Windows PowerShell)

### 1. Backend Setup & Run

```powershell
cd Stockora
.\venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
cd backend
python manage.py migrate
python manage.py seed_stockora
python manage.py runserver
```

> **Initial setup note:** On a fresh clone where `venv/` does not exist yet, create the root virtual environment first with `python -m venv venv` and upgrade pip via `python -m pip install --upgrade pip`.

### 2. Frontend Setup & Run

Open another terminal:

```powershell
cd Stockora/frontend
npm install
npm run dev
```

Access Stockora at **http://127.0.0.1:5173**.

---

## Initial Login Credentials

After migrations and seeding (`seed_stockora` or first login), Stockora creates an initial administrator account if the users table is empty:

- **Username:** `admin`
- **Password:** `Stockora@123`

Change this password immediately after signing in via **Settings → Account Settings → Change Password**.

---

## Running Verification Tests

```powershell
# Backend Django ORM & REST API test suite (requires PostgreSQL user permission to create test DB)
cd Stockora
.\venv\Scripts\Activate.ps1
cd backend
python manage.py test tests -v 2

# Frontend production build check
cd ..\frontend
npm run build
```
