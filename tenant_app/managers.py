from django_multitenant.exceptions import EmptyTenant
from django_multitenant.models import TenantManager
from django_multitenant.utils import get_current_tenant


class StrictRegionTenantManager(TenantManager):
    """
    TenantManager that refuse unscoped queries.

    django-multitenant's default manager returns all rows when no current
    tenant is set. For region-scoped models that is a data-leak risk; require
    set_current_tenant(region) first.
    """

    def get_queryset(self):
        if get_current_tenant() is None:
            raise EmptyTenant(
                f"{self.model.__name__} queries require a current region. "
                "Call set_current_tenant(region) or use client_region_context()."
            )
        return super().get_queryset()
