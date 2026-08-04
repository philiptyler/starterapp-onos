"""
Require a region subfolder on every client-schema request and set
django-multitenant current tenant.

URL shape: /client/{client_domain}/{region_code}/...

Must run after TenantSubfolderMiddleware (which sets the client schema).
"""

from django.http import Http404, JsonResponse
from django.utils.deprecation import MiddlewareMixin
from django_multitenant.utils import set_current_tenant, unset_current_tenant
from django_tenants.utils import get_public_schema_name, get_subfolder_prefix

from tenant_app.models import Region


class RegionSubfolderMiddleware(MiddlewareMixin):
    """
    Resolve region from the path segment after the client domain and hard-fail
    if it is missing or unknown on a non-public tenant request.
    """

    def process_request(self, request):
        unset_current_tenant()

        tenant = getattr(request, "tenant", None)
        if tenant is None:
            return None

        if tenant.schema_name == get_public_schema_name():
            return None

        subfolder_prefix = get_subfolder_prefix()
        client_domain = getattr(tenant, "domain_subfolder", None)
        if not subfolder_prefix or not client_domain:
            return JsonResponse(
                {"detail": "Client and region are required."},
                status=400,
            )

        client_prefix = f"/{subfolder_prefix}/{client_domain}/"
        path = request.path_info
        if not path.startswith(client_prefix):
            return JsonResponse(
                {"detail": "Client and region are required."},
                status=400,
            )

        remainder = path[len(client_prefix) :]
        if not remainder:
            return JsonResponse(
                {"detail": "Region is required in the URL path."},
                status=400,
            )

        region_code, sep, rest = remainder.partition("/")
        if not region_code:
            return JsonResponse(
                {"detail": "Region is required in the URL path."},
                status=400,
            )

        try:
            region = Region.objects.get(code=region_code)
        except Region.DoesNotExist as exc:
            raise Http404(f'No region for code "{region_code}"') from exc

        set_current_tenant(region)
        request.region = region

        # Strip region so TenantPrefixPattern + ROOT_URLCONF still match /api/...
        new_path = f"{client_prefix}{rest}" if sep else client_prefix
        if not new_path.endswith("/") and rest == "":
            # Keep trailing slash behavior consistent when path was .../region
            pass
        request.path_info = new_path
        return None

    def process_response(self, request, response):
        unset_current_tenant()
        return response

    def process_exception(self, request, exception):
        unset_current_tenant()
        return None
