"""
Ensure Region rows exist for a client after its schema is created.

Usage (management / shell):

    from shared_app.models import Client
    from tenant_app.bootstrap import ensure_default_regions
    ensure_default_regions(Client.objects.get(schema_name='tenant1'))
"""

from django.db import connection

from tenant_app.models import Region

DEFAULT_REGIONS = (
    ("washington", "Washington"),
    ("oregon", "Oregon"),
)


def ensure_default_regions(client, regions=DEFAULT_REGIONS):
    """Idempotently create region rows in the given client's schema."""
    connection.set_tenant(client)
    created = []
    for code, name in regions:
        obj, was_created = Region.objects.get_or_create(
            code=code,
            defaults={"name": name},
        )
        if was_created:
            created.append(obj)
    connection.set_schema_to_public()
    return created
