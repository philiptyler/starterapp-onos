from django.db import models
from django_multitenant.fields import TenantForeignKey
from django_multitenant.models import TenantModel

from .managers import StrictRegionTenantManager


class Region(TenantModel):
    """
    Region sub-tenant within a client schema.

    The region's primary key is the django-multitenant tenant key for all
    region-scoped rows in this schema.
    """

    name = models.CharField(max_length=100)
    code = models.SlugField(max_length=50, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class TenantMeta:
        tenant_field_name = "id"

    def __str__(self):
        return f"{self.name} ({self.code})"


class Member(TenantModel):
    region = models.ForeignKey(Region, on_delete=models.CASCADE, related_name="members")
    name = models.CharField(max_length=100)
    email = models.TextField(blank=True)
    phone = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = StrictRegionTenantManager()

    class TenantMeta:
        tenant_field_name = "region_id"

    class Meta:
        # Required for TenantForeignKey composite FKs on vanilla Postgres
        constraints = [
            models.UniqueConstraint(
                fields=["id", "region"],
                name="uniq_member_id_region",
            ),
        ]

    def __str__(self):
        return self.name


class MemberNote(TenantModel):
    """
    Example child of Member using TenantForeignKey so the hybrid backend
    creates a composite FK (member_id, region_id) at the database layer.
    """

    region = models.ForeignKey(Region, on_delete=models.CASCADE, related_name="notes")
    member = TenantForeignKey(Member, on_delete=models.CASCADE, related_name="notes")
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    objects = StrictRegionTenantManager()

    class TenantMeta:
        tenant_field_name = "region_id"

    def __str__(self):
        return f"Note for {self.member_id}"
