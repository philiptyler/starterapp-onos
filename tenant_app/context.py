from contextlib import contextmanager

from django.db import connection
from django_multitenant.utils import set_current_tenant, unset_current_tenant
from django_tenants.utils import get_public_schema_name


@contextmanager
def client_region_context(client, region):
    """
    Set both tenancy layers for non-HTTP work (shell, jobs, tests).

    1. django-tenants schema via connection.set_tenant(client)
    2. django-multitenant region via set_current_tenant(region)
    """
    previous_tenant = getattr(connection, "tenant", None)
    try:
        connection.set_tenant(client)
        set_current_tenant(region)
        yield
    finally:
        unset_current_tenant()
        if previous_tenant is not None:
            connection.set_tenant(previous_tenant)
        else:
            connection.set_schema_to_public()


@contextmanager
def region_context(region):
    """Set only the region tenant_id context (schema already active)."""
    try:
        set_current_tenant(region)
        yield
    finally:
        unset_current_tenant()


def is_public_schema():
    return connection.schema_name == get_public_schema_name()
