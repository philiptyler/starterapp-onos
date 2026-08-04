"""
Hybrid PostgreSQL backend: django-tenants schema switching + django-multitenant
composite foreign-key SchemaEditor.

django-tenants requires ENGINE=django_tenants.postgresql_backend.
django-multitenant requires ENGINE=django_multitenant.backends.postgresql for
automatic composite FKs on TenantForeignKey.

This wrapper subclasses the tenants backend and installs multitenant's
SchemaEditor / features so both behaviors coexist on one ENGINE.
"""

from django_tenants.postgresql_backend.base import (
    DatabaseWrapper as TenantsDatabaseWrapper,
)
from django_multitenant.backends.postgresql.base import (
    DatabaseSchemaEditor,
    TenantDatabaseFeatures,
)


class DatabaseWrapper(TenantsDatabaseWrapper):
    SchemaEditorClass = DatabaseSchemaEditor
    features_class = TenantDatabaseFeatures
