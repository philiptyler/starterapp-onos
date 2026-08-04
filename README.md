# Django Multi-Tenant Application

A Django application with **hybrid tenancy** for health insurance platforms:

1. **Client** (Aetna, Kaiser, …) → isolated PostgreSQL **schema** via django-tenants  
2. **Region** (Washington, Oregon, …) → row-level **`tenant_id`** via django-multitenant inside that schema  

Every tenant API request must include **both** client and region. There is no cross-region access.

## Prerequisites

- Docker
- Python 3.10+

## Quick Start

```bash
# Clone and navigate to the repository
git clone <repository-url>
cd starterapp

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start PostgreSQL with Docker
docker compose up -d

# Apply migrations
python manage.py migrate_schemas --shared

# Create a public tenant
python manage.py create_tenant --schema_name=public --name="Public Tenant" --domain-domain=localhost --domain-is_primary=True

# Create a client (schema tenant)
python manage.py create_tenant --schema_name=tenant1 --name="Tenant 1" --domain-domain=tenant1 --domain-is_primary=True

# Create regions inside the client schema (Django shell example)
python manage.py shell -c "
from django.db import connection
from shared_app.models import Client
from tenant_app.models import Region
client = Client.objects.get(schema_name='tenant1')
connection.set_tenant(client)
Region.objects.get_or_create(code='washington', defaults={'name': 'Washington'})
Region.objects.get_or_create(code='oregon', defaults={'name': 'Oregon'})
"

# Create a superuser for the public schema
python manage.py createsuperuser

# Create a superuser for the tenant1 schema
python manage.py create_tenant_superuser --schema=tenant1

# Run the development server
python manage.py runserver
```

## Admin Endpoints

- `http://localhost:8000/admin/` - Django Admin for public schema
- `http://localhost:8000/client/tenant1/washington/admin/` - Django Admin for tenant1 / Washington

## API Endpoints

URL shape: `/client/{domain}/{region_code}/api/...`

### Shared API (Public Schema)
- `GET /api/clients` - List all clients
- `GET /api/domains` - List all domains

### Client + Region API
- `GET /client/{domain}/{region}/api/regions/current` - Current region
- `GET /client/{domain}/{region}/api/members` - List members
- `POST /client/{domain}/{region}/api/members` - Create member
- `GET /client/{domain}/{region}/api/members/{id}` - Get member detail
- `PUT /client/{domain}/{region}/api/members/{id}` - Update member
- `DELETE /client/{domain}/{region}/api/members/{id}` - Delete member

### API docs
- `http://localhost:8000/api/docs` - Shared API docs
- `http://localhost:8000/client/{domain}/{region}/api/docs` - Client/region API docs

## Structure

- `shared_app` - Public schema models (`Client`, `Domain`)
- `tenant_app` - Per-client schema models (`Region`, `Member`, `MemberNote`) and APIs
- `starterapp/db/backends/hybrid_postgresql` - Hybrid ENGINE (django-tenants search_path + django-multitenant composite FKs)
- `docs/django-multitenant-allowlist.md` - Allowed/denied django-multitenant features on vanilla Postgres
- `docs/plans/2026-08-04-hybrid-region-tenancy.md` - Implementation plan

## Testing

```bash
pytest
```

Tests cover cross-client isolation, same-client cross-region isolation, missing-region hard-fail, and composite FK creation.

## Additional Notes

- Client schemas are created when a `Client` is saved (`auto_create_schema = True`).
- Regions live **inside** each client schema (not in public).
- Non-HTTP code must set both layers via `tenant_app.context.client_region_context(client, region)`.
- After model changes:

```bash
python manage.py makemigrations
python manage.py migrate_schemas --tenant
python manage.py migrate_schemas --shared
```
