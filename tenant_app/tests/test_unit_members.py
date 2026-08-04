from types import SimpleNamespace

import pytest

from tenant_app.api import (
    MemberUpdateSchema,
    list_members,
    create_member,
    get_member,
    update_member,
    delete_member,
)
from tenant_app.models import Member

NONEXISTENT_ID = 9999


def _request_with_region(region_id=1):
    return SimpleNamespace(region=SimpleNamespace(id=region_id))


def test_unit_list_members(mocker, member1_unit_data, member2_unit_data):
    mock_all = mocker.patch("tenant_app.api.Member.objects.all")
    mock_all.return_value = [member1_unit_data, member2_unit_data]

    result = list_members(_request_with_region())

    assert len(result) == 2
    assert result[0].id == 1
    assert result[0].name == "Test User 1"
    assert result[1].id == 2
    assert result[1].name == "Test User 2"
    mock_all.assert_called_once()


def test_unit_create_member(mocker):
    mock_create = mocker.patch("tenant_app.api.Member.objects.create")
    region = SimpleNamespace(id=7)
    created_instance = Member(
        id=3,
        name="New Test User",
        email="new@example.com",
        phone="555-555-5555",
        region_id=7,
    )
    mock_create.return_value = created_instance

    payload = MemberUpdateSchema(
        name="New Test User",
        email="new@example.com",
        phone="555-555-5555",
    )

    result = create_member(SimpleNamespace(region=region), payload)

    assert result.id == 3
    assert result.name == "New Test User"
    mock_create.assert_called_once_with(
        region=region,
        name="New Test User",
        email="new@example.com",
        phone="555-555-5555",
    )


def test_unit_get_member(mocker, member1_unit_data):
    mock_get = mocker.patch("tenant_app.api.Member.objects.get")
    mock_get.return_value = member1_unit_data

    result = get_member(_request_with_region(), 1)

    assert result.id == 1
    assert result.name == "Test User 1"
    mock_get.assert_called_once_with(id=1)


def test_unit_get_nonexistent_member(mocker):
    mock_get = mocker.patch("tenant_app.api.Member.objects.get")
    mock_get.side_effect = Member.DoesNotExist

    with pytest.raises(Member.DoesNotExist):
        get_member(_request_with_region(), NONEXISTENT_ID)

    mock_get.assert_called_once_with(id=NONEXISTENT_ID)


def test_unit_update_member(mocker):
    mock_get = mocker.patch("tenant_app.api.Member.objects.get")
    mock_member_instance = mocker.MagicMock(spec=Member)
    mock_member_instance.id = 1
    mock_member_instance.name = "Original Name"
    mock_member_instance.email = "original@example.com"
    mock_member_instance.phone = "111-111-1111"
    mock_get.return_value = mock_member_instance

    payload = MemberUpdateSchema(
        name="Updated Test User",
        email="updated@example.com",
        phone="999-999-9999",
    )

    result = update_member(_request_with_region(), 1, payload)

    mock_get.assert_called_once_with(id=1)
    assert mock_member_instance.name == "Updated Test User"
    assert mock_member_instance.email == "updated@example.com"
    assert mock_member_instance.phone == "999-999-9999"
    mock_member_instance.save.assert_called_once()
    assert result == mock_member_instance


def test_unit_update_nonexistent_member(mocker):
    mock_get = mocker.patch("tenant_app.api.Member.objects.get")
    mock_get.side_effect = Member.DoesNotExist

    payload = MemberUpdateSchema(
        name="This Won't Work",
        email="wont@example.com",
        phone="000-000-0000",
    )

    with pytest.raises(Member.DoesNotExist):
        update_member(_request_with_region(), NONEXISTENT_ID, payload)

    mock_get.assert_called_once_with(id=NONEXISTENT_ID)


def test_unit_partial_update_member(mocker):
    mock_get = mocker.patch("tenant_app.api.Member.objects.get")
    mock_member_instance = mocker.MagicMock(spec=Member)
    mock_member_instance.id = 1
    mock_member_instance.name = "Original Name"
    mock_member_instance.email = "original@example.com"
    mock_member_instance.phone = "111-111-1111"
    mock_get.return_value = mock_member_instance

    payload = MemberUpdateSchema(
        name="Partially Updated User",
        email=None,
        phone=None,
    )

    result = update_member(_request_with_region(), 1, payload)

    mock_get.assert_called_once_with(id=1)
    assert mock_member_instance.name == "Partially Updated User"
    assert mock_member_instance.email == "original@example.com"
    assert mock_member_instance.phone == "111-111-1111"
    mock_member_instance.save.assert_called_once()
    assert result == mock_member_instance


def test_unit_delete_member(mocker):
    mock_get = mocker.patch("tenant_app.api.Member.objects.get")
    mock_member_instance = mocker.MagicMock(spec=Member)
    mock_member_instance.id = 1
    mock_get.return_value = mock_member_instance

    result = delete_member(_request_with_region(), 1)

    mock_get.assert_called_once_with(id=1)
    mock_member_instance.delete.assert_called_once()
    assert result == 200


def test_unit_delete_nonexistent_member(mocker):
    mock_get = mocker.patch("tenant_app.api.Member.objects.get")
    mock_get.side_effect = Member.DoesNotExist

    with pytest.raises(Member.DoesNotExist):
        delete_member(_request_with_region(), NONEXISTENT_ID)

    mock_get.assert_called_once_with(id=NONEXISTENT_ID)
