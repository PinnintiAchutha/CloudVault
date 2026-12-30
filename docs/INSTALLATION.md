# CloudVault Installation Guide

## Prerequisites
- Python 3.11 or 3.12
- `pip`
- Optional for production: PostgreSQL 16, Redis 7, Docker & Docker Compose

## Local Development Setup (Zero External API Keys)

1. **Clone the repository**
   ```bash
   git clone https://github.com/PinnintiAchutha/CloudVault.git
   cd CloudVault
   ```

2. **Create and activate a virtual environment**
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # Linux/macOS:
   source .venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Apply database migrations**
   ```bash
   python manage.py migrate
   ```

5. **Seed demo data (optional)**
   ```bash
   python manage.py seed_demo_data
   ```
   Creates `admin`, `auditor`, and `demo` accounts with sample folders and files.

6. **Run the development server**
   ```bash
   python manage.py runserver
   ```
   Open `http://127.0.0.1:8000/` in your browser.
