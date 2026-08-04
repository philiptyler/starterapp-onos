"""
Risk 5 guards: vanilla Postgres behavior we rely on from django-multitenant.
"""

import pytest
from django.conf import settings
from django.db import connection

from tenant_app.context import client_region_context
from tenant_app.models import Member, MemberNote, Region

pytestmark = pytest.mark.django_db(transaction=True)


def test_engine_is_hybrid_backend():
    assert settings.DATABASES["default"]["ENGINE"] == (
        "starterapp.db.backends.hybrid_postgresql"
    )


def test_tenant_strict_mode_enabled():
    assert settings.TENANT_STRICT_MODE is True


def test_tenant_foreign_key_join_filters_by_region(
    test_tenant, region_wa, region_or
):
    with client_region_context(test_tenant, region_wa):
        wa_member = Member.objects.create(
            region=region_wa, name="WA", email="wa@example.com"
        )
        MemberNote.objects.create(
            region=region_wa, member=wa_member, body="wa note"
        )

    with client_region_context(test_tenant, region_or):
        or_member = Member.objects.create(
            region=region_or, name="OR", email="or@example.com"
        )
        MemberNote.objects.create(
            region=region_or, member=or_member, body="or note"
        )
        notes = list(MemberNote.objects.select_related("member").all())
        assert len(notes) == 1
        assert notes[0].body == "or note"
        assert notes[0].member_id == or_member.id


def test_no_citus_distribute_sql_in_migrations():
    """Denylist: never ship create_distributed_table migrations."""
    from pathlib import Path

    migrations = Path("tenant_app/migrations").glob("*.py")
    banned = ("create_distributed_table", "create_reference_table")
    for path in migrations:
        text = path.read_text().lower()
        for token in banned:
            assert token not in text, f"{path} contains banned Citus SQL: {token}"
