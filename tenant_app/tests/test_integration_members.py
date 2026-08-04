import json

import pytest
from django.db import connection

from tenant_app.context import client_region_context
from tenant_app.models import Member
from tenant_app.tests.conftest import region_api_url

pytestmark = pytest.mark.django_db(transaction=True)

NONEXISTENT_ID = 9999


def detail_url(tenant_domain, region_code, member):
    return region_api_url(tenant_domain, region_code, f"members/{member.id}")


def test_list_members(tenant_client, test_tenant, region_wa, member1, member2):
    list_url = region_api_url(test_tenant.test_domain, region_wa.code)

    response = tenant_client.get(list_url)
    data = response.json()

    assert response.status_code == 200
    assert len(data) == 2

    members_data = sorted(data, key=lambda x: x["id"])
    assert members_data[0]["id"] == member1.id
    assert members_data[0]["name"] == member1.name
    assert members_data[0]["email"] == member1.email
    assert members_data[0]["phone"] == member1.phone
    assert members_data[0]["region_id"] == region_wa.id
    assert members_data[1]["id"] == member2.id
    assert members_data[1]["name"] == member2.name


def test_create_member(tenant_client, test_tenant, region_wa):
    list_url = region_api_url(test_tenant.test_domain, region_wa.code)

    new_member_data = {
        "name": "New Test User",
        "email": "new@example.com",
        "phone": "555-555-5555",
    }

    response = tenant_client.post(
        list_url,
        data=json.dumps(new_member_data),
        content_type="application/json",
    )
    data = response.json()

    assert response.status_code == 200
    assert "id" in data
    assert data["name"] == new_member_data["name"]
    assert data["email"] == new_member_data["email"]
    assert data["phone"] == new_member_data["phone"]
    assert data["region_id"] == region_wa.id

    with client_region_context(test_tenant, region_wa):
        created_member = Member.objects.get(id=data["id"])
        assert created_member.name == new_member_data["name"]


def test_create_member_invalid_data(tenant_client, test_tenant, region_wa):
    list_url = region_api_url(test_tenant.test_domain, region_wa.code)

    invalid_data = {
        "email": "invalid@example.com",
        "phone": "555-555-5555",
    }

    response = tenant_client.post(
        list_url,
        data=json.dumps(invalid_data),
        content_type="application/json",
    )
    assert response.status_code == 422


def test_get_member(tenant_client, test_tenant, region_wa, member1):
    url = detail_url(test_tenant.test_domain, region_wa.code, member1)

    response = tenant_client.get(url)
    data = response.json()

    assert response.status_code == 200
    assert data["id"] == member1.id
    assert data["name"] == member1.name
    assert data["email"] == member1.email
    assert data["phone"] == member1.phone


def test_get_nonexistent_member(tenant_client, test_tenant, region_wa):
    nonexistent_url = region_api_url(
        test_tenant.test_domain, region_wa.code, f"members/{NONEXISTENT_ID}"
    )
    response = tenant_client.get(nonexistent_url)
    assert response.status_code == 404


def test_update_member(tenant_client, test_tenant, region_wa, member1):
    url = detail_url(test_tenant.test_domain, region_wa.code, member1)

    update_data = {
        "name": "Updated Test User",
        "email": "updated@example.com",
        "phone": "999-999-9999",
    }

    response = tenant_client.put(
        url,
        data=json.dumps(update_data),
        content_type="application/json",
    )
    data = response.json()

    assert response.status_code == 200
    assert data["name"] == update_data["name"]
    assert data["email"] == update_data["email"]
    assert data["phone"] == update_data["phone"]

    with client_region_context(test_tenant, region_wa):
        updated_member = Member.objects.get(id=member1.id)
        assert updated_member.name == update_data["name"]
        assert updated_member.email == update_data["email"]
        assert updated_member.phone == update_data["phone"]


def test_update_nonexistent_member(tenant_client, test_tenant, region_wa):
    nonexistent_url = region_api_url(
        test_tenant.test_domain, region_wa.code, f"members/{NONEXISTENT_ID}"
    )
    update_data = {
        "name": "This Won't Work",
        "email": "wont@example.com",
        "phone": "000-000-0000",
    }
    response = tenant_client.put(
        nonexistent_url,
        data=json.dumps(update_data),
        content_type="application/json",
    )
    assert response.status_code == 404


def test_update_member_invalid_data(tenant_client, test_tenant, region_wa, member1):
    url = detail_url(test_tenant.test_domain, region_wa.code, member1)
    invalid_data = {
        "email": "stillneeded@example.com",
        "phone": "123-123-1234",
    }
    response = tenant_client.put(
        url,
        data=json.dumps(invalid_data),
        content_type="application/json",
    )
    assert response.status_code == 422


def test_partial_update_member(tenant_client, test_tenant, region_wa, member1):
    url = detail_url(test_tenant.test_domain, region_wa.code, member1)
    update_data = {"name": "Partially Updated User"}

    response = tenant_client.put(
        url,
        data=json.dumps(update_data),
        content_type="application/json",
    )
    assert response.status_code == 200

    with client_region_context(test_tenant, region_wa):
        updated_member = Member.objects.get(id=member1.id)
        assert updated_member.name == update_data["name"]
        assert updated_member.email == member1.email
        assert updated_member.phone == member1.phone


def test_delete_member(tenant_client, test_tenant, region_wa, member1):
    url = detail_url(test_tenant.test_domain, region_wa.code, member1)

    response = tenant_client.delete(url)
    assert response.status_code == 200

    with client_region_context(test_tenant, region_wa):
        with pytest.raises(Member.DoesNotExist):
            Member.objects.get(id=member1.id)


def test_delete_nonexistent_member(tenant_client, test_tenant, region_wa):
    nonexistent_url = region_api_url(
        test_tenant.test_domain, region_wa.code, f"members/{NONEXISTENT_ID}"
    )
    response = tenant_client.delete(nonexistent_url)
    assert response.status_code == 404


def test_current_region(tenant_client, test_tenant, region_wa):
    response = tenant_client.get(
        region_api_url(test_tenant.test_domain, region_wa.code, "regions/current")
    )
    assert response.status_code == 200
    data = response.json()
    assert data["code"] == region_wa.code
    assert data["name"] == region_wa.name
