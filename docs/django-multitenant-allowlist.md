# django-multitenant on vanilla Postgres (Risk 5)

We use **django-multitenant 4.1.1** for region `tenant_id` scoping inside django-tenants client schemas. The library is Citus-oriented; this project runs **vanilla PostgreSQL 15** and does **not** depend on Citus.

Pin version in `requirements.txt` (`django-multitenant==4.1.1`). Re-run the full pytest suite before bumping.

## Allowlist (supported)

| Feature | Usage in this repo |
|---|---|
| `TenantModel` / `TenantMeta.tenant_field_name` | `Region`, `Member`, `MemberNote` |
| `set_current_tenant` / `unset_current_tenant` | `RegionSubfolderMiddleware`, `client_region_context` |
| `TenantForeignKey` | `MemberNote.member` |
| Hybrid SchemaEditor composite FK DDL | Via `starterapp.db.backends.hybrid_postgresql` |
| `TENANT_STRICT_MODE` | Enabled in settings |
| `UniqueConstraint(id, region)` on parent models | Required so composite FKs validate on vanilla Postgres |

## Denylist (do not use)

| Feature | Reason |
|---|---|
| `create_distributed_table` / Citus distribute migrations | Requires Citus; not installed |
| Citus-only migration recipes from upstream docs | Assumes shard metadata |
| Undocumented distribute / reference-table flows | Not validated on vanilla Postgres |
| Relying on Citus `colocate` / shard helpers | N/A without Citus |

## CI expectations

On every PR (local `pytest` until CI is wired):

1. Migrate at least two client schemas with region sub-tenancy.
2. Assert composite FK `(member_id, region_id)` exists on `tenant_app_membernote`.
3. Assert same-client cross-region isolation and cross-client isolation.
4. Assert `Member.objects` raises without `set_current_tenant`.

If a needed pattern only works under Citus assumptions, prefer an explicit app-level workaround or architecture revisit — do not silently depend on Citus behavior.
