import json

import pytest
from django.db import connection
from django_multitenant.exceptions import EmptyTenant
from django_multitenant.utils import unset_current_tenant

from tenant_app.context import client_region_context
from tenant_app.models import Member, MemberNote, Region
from tenant_app.tests.conftest import region_api_url

pytestmark = pytest.mark.django_db(transaction=True)


def test_api_requires_region(tenant_client, test_tenant, region_wa):
    """Paths without a region segment hard-fail (risk 2 mitigation)."""
    # Trailing client path with no region segment
    response = tenant_client.get(f"/client/{test_tenant.test_domain}/")
    assert response.status_code == 400
    assert "region" in response.json()["detail"].lower()


def test_api_path_without_region_treated_as_invalid_region(
    tenant_client, test_tenant, region_wa
):
    """
    /client/{domain}/api/... interprets 'api' as region_code → 404.
    Callers must use /client/{domain}/{region}/api/...
    """
    response = tenant_client.get(f"/client/{test_tenant.test_domain}/api/members")
    assert response.status_code == 404


def test_api_unknown_region_404(tenant_client, test_tenant, region_wa):
    response = tenant_client.get(
        region_api_url(test_tenant.test_domain, "nope", "members")
    )
    assert response.status_code == 404


def test_api_endpoint_isolation(
    tenant_client,
    another_tenant_client,
    test_tenant,
    another_tenant,
    region_wa,
    another_region_wa,
):
    with client_region_context(test_tenant, region_wa):
        Member.objects.all().delete()
        Member.objects.create(
            region=region_wa,
            name="Direct DB Tenant A Member",
            email="direct_a@example.com",
            phone="111-111-1111",
        )
        assert Member.objects.count() == 1

    with client_region_context(another_tenant, another_region_wa):
        Member.objects.all().delete()
        Member.objects.create(
            region=another_region_wa,
            name="Direct DB Tenant B Member",
            email="direct_b@example.com",
            phone="222-222-2222",
        )
        assert Member.objects.count() == 1

    list_url_a = region_api_url(test_tenant.test_domain, region_wa.code)
    list_url_b = region_api_url(another_tenant.test_domain, another_region_wa.code)

    response_create_a = tenant_client.post(
        list_url_a,
        data=json.dumps(
            {
                "name": "Tenant A API Member",
                "email": "api_member_a@example.com",
                "phone": "333-333-3333",
            }
        ),
        content_type="application/json",
    )
    assert response_create_a.status_code == 200
    member_a_id = response_create_a.json()["id"]

    response_create_b = another_tenant_client.post(
        list_url_b,
        data=json.dumps(
            {
                "name": "Tenant B API Member",
                "email": "api_member_b@example.com",
                "phone": "444-444-4444",
            }
        ),
        content_type="application/json",
    )
    assert response_create_b.status_code == 200
    member_b_id = response_create_b.json()["id"]

    with client_region_context(test_tenant, region_wa):
        assert Member.objects.count() == 2

    with client_region_context(another_tenant, another_region_wa):
        assert Member.objects.count() == 2

    response_a = tenant_client.get(
        region_api_url(test_tenant.test_domain, region_wa.code, f"members/{member_a_id}")
    )
    assert response_a.status_code == 200
    assert response_a.json()["name"] == "Tenant A API Member"

    response_a_to_b = tenant_client.get(
        region_api_url(test_tenant.test_domain, region_wa.code, f"members/{member_b_id}")
    )
    assert response_a_to_b.status_code == 404

    response_b = another_tenant_client.get(
        region_api_url(
            another_tenant.test_domain,
            another_region_wa.code,
            f"members/{member_b_id}",
        )
    )
    assert response_b.status_code == 200

    response_b_to_a = another_tenant_client.get(
        region_api_url(
            another_tenant.test_domain,
            another_region_wa.code,
            f"members/{member_a_id}",
        )
    )
    assert response_b_to_a.status_code == 404

    unset_current_tenant()
    connection.set_schema_to_public()


def test_cross_region_isolation_same_client(
    tenant_client, test_tenant, region_wa, region_or
):
    """Same client, different regions must not see each other's members."""
    with client_region_context(test_tenant, region_wa):
        Member.objects.all().delete()
    with client_region_context(test_tenant, region_or):
        Member.objects.all().delete()

    wa_url = region_api_url(test_tenant.test_domain, region_wa.code)
    or_url = region_api_url(test_tenant.test_domain, region_or.code)

    wa_create = tenant_client.post(
        wa_url,
        data=json.dumps(
            {"name": "WA Member", "email": "wa@example.com", "phone": "1"}
        ),
        content_type="application/json",
    )
    assert wa_create.status_code == 200
    wa_id = wa_create.json()["id"]

    or_create = tenant_client.post(
        or_url,
        data=json.dumps(
            {"name": "OR Member", "email": "or@example.com", "phone": "2"}
        ),
        content_type="application/json",
    )
    assert or_create.status_code == 200
    or_id = or_create.json()["id"]

    wa_list = tenant_client.get(wa_url)
    assert wa_list.status_code == 200
    wa_names = [m["name"] for m in wa_list.json()]
    assert wa_names == ["WA Member"]

    or_list = tenant_client.get(or_url)
    assert or_list.status_code == 200
    or_names = [m["name"] for m in or_list.json()]
    assert or_names == ["OR Member"]

    assert (
        tenant_client.get(
            region_api_url(
                test_tenant.test_domain, region_wa.code, f"members/{or_id}"
            )
        ).status_code
        == 404
    )
    assert (
        tenant_client.get(
            region_api_url(
                test_tenant.test_domain, region_or.code, f"members/{wa_id}"
            )
        ).status_code
        == 404
    )


def test_list_endpoint_isolation(
    tenant_client,
    another_tenant_client,
    test_tenant,
    another_tenant,
    region_wa,
    another_region_wa,
):
    with client_region_context(test_tenant, region_wa):
        Member.objects.all().delete()
    with client_region_context(another_tenant, another_region_wa):
        Member.objects.all().delete()

    list_url_a = region_api_url(test_tenant.test_domain, region_wa.code)
    list_url_b = region_api_url(another_tenant.test_domain, another_region_wa.code)

    for member_data in [
        {"name": "Tenant A List Member 1", "email": "list_a1@example.com", "phone": "1"},
        {"name": "Tenant A List Member 2", "email": "list_a2@example.com", "phone": "2"},
    ]:
        assert (
            tenant_client.post(
                list_url_a,
                data=json.dumps(member_data),
                content_type="application/json",
            ).status_code
            == 200
        )

    for member_data in [
        {"name": "Tenant B List Member 1", "email": "list_b1@example.com", "phone": "1"},
        {"name": "Tenant B List Member 2", "email": "list_b2@example.com", "phone": "2"},
        {"name": "Tenant B List Member 3", "email": "list_b3@example.com", "phone": "3"},
    ]:
        assert (
            another_tenant_client.post(
                list_url_b,
                data=json.dumps(member_data),
                content_type="application/json",
            ).status_code
            == 200
        )

    response_a = tenant_client.get(list_url_a)
    assert response_a.status_code == 200
    data_a = response_a.json()
    assert len(data_a) == 2
    assert all(name.startswith("Tenant A") for name in [m["name"] for m in data_a])

    response_b = another_tenant_client.get(list_url_b)
    assert response_b.status_code == 200
    data_b = response_b.json()
    assert len(data_b) == 3
    assert all(name.startswith("Tenant B") for name in [m["name"] for m in data_b])


def test_strict_manager_requires_region(test_tenant, region_wa):
    connection.set_tenant(test_tenant)
    unset_current_tenant()
    with pytest.raises(EmptyTenant):
        list(Member.objects.all())


def test_composite_fk_member_note(test_tenant, region_wa):
    """Hybrid engine creates composite FK (member_id, region_id)."""
    with client_region_context(test_tenant, region_wa):
        member = Member.objects.create(
            region=region_wa, name="Noted", email="n@example.com"
        )
        note = MemberNote.objects.create(
            region=region_wa, member=member, body="hello"
        )
        assert note.member_id == member.id
        assert note.region_id == region_wa.id

    with connection.cursor() as cur:
        cur.execute(
            """
            SELECT pg_get_constraintdef(c.oid)
            FROM pg_constraint c
            JOIN pg_class t ON c.conrelid = t.oid
            JOIN pg_namespace n ON t.relnamespace = n.oid
            WHERE n.nspname = %s
              AND t.relname = 'tenant_app_membernote'
              AND c.contype = 'f'
              AND pg_get_constraintdef(c.oid) LIKE '%%member_id, region_id%%'
            """,
            [test_tenant.schema_name],
        )
        rows = cur.fetchall()
        assert rows, "Expected composite FOREIGN KEY (member_id, region_id)"
