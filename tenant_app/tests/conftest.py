import pytest
from django.db import connection
from django_tenants.test.client import TenantClient
from django_multitenant.utils import unset_current_tenant

from shared_app.models import Client as Tenant, Domain
from tenant_app.models import Member, Region
from tenant_app.context import client_region_context


@pytest.fixture(scope="function")
def test_tenant(db, django_db_blocker):
    connection.set_schema_to_public()
    tenant_domain = "test"
    with django_db_blocker.unblock():
        tenant = Tenant.objects.create(schema_name="test", name="Test Tenant")
        Domain.objects.create(
            tenant=tenant,
            domain=tenant_domain,
            is_primary=True,
        )
    tenant.test_domain = tenant_domain
    yield tenant
    unset_current_tenant()
    connection.set_schema_to_public()


@pytest.fixture(scope="function")
def another_tenant(db, django_db_blocker):
    connection.set_schema_to_public()
    tenant_domain = "another"
    with django_db_blocker.unblock():
        tenant = Tenant.objects.create(schema_name="another", name="Another Test Tenant")
        Domain.objects.create(
            tenant=tenant,
            domain=tenant_domain,
            is_primary=True,
        )
    tenant.test_domain = tenant_domain
    yield tenant
    unset_current_tenant()
    connection.set_schema_to_public()


@pytest.fixture
def region_wa(test_tenant):
    connection.set_tenant(test_tenant)
    unset_current_tenant()
    region, _ = Region.objects.get_or_create(
        code="washington",
        defaults={"name": "Washington"},
    )
    connection.set_schema_to_public()
    return region


@pytest.fixture
def region_or(test_tenant):
    connection.set_tenant(test_tenant)
    unset_current_tenant()
    region, _ = Region.objects.get_or_create(
        code="oregon",
        defaults={"name": "Oregon"},
    )
    connection.set_schema_to_public()
    return region


@pytest.fixture
def another_region_wa(another_tenant):
    connection.set_tenant(another_tenant)
    unset_current_tenant()
    region, _ = Region.objects.get_or_create(
        code="washington",
        defaults={"name": "Washington"},
    )
    connection.set_schema_to_public()
    return region


@pytest.fixture
def tenant_client(test_tenant):
    client = TenantClient(test_tenant)
    client.defaults["SERVER_NAME"] = test_tenant.test_domain
    yield client
    unset_current_tenant()
    connection.set_schema_to_public()


@pytest.fixture
def another_tenant_client(another_tenant):
    client = TenantClient(another_tenant)
    client.defaults["SERVER_NAME"] = another_tenant.test_domain
    yield client
    unset_current_tenant()
    connection.set_schema_to_public()


def region_api_url(tenant_domain, region_code, path="members"):
    """Build /client/{domain}/{region}/api/{path}."""
    return f"/client/{tenant_domain}/{region_code}/api/{path}"


@pytest.fixture
def member1(test_tenant, region_wa):
    with client_region_context(test_tenant, region_wa):
        member = Member.objects.create(
            region=region_wa,
            name="Test User 1",
            email="test1@example.com",
            phone="123-456-7890",
        )
    return member


@pytest.fixture
def member2(test_tenant, region_wa):
    with client_region_context(test_tenant, region_wa):
        member = Member.objects.create(
            region=region_wa,
            name="Test User 2",
            email="test2@example.com",
            phone="098-765-4321",
        )
    return member


@pytest.fixture
def member1_unit_data():
    return Member(
        id=1,
        name="Test User 1",
        email="test1@example.com",
        phone="123-456-7890",
        region_id=1,
    )


@pytest.fixture
def member2_unit_data():
    return Member(
        id=2,
        name="Test User 2",
        email="test2@example.com",
        phone="098-765-4321",
        region_id=1,
    )
