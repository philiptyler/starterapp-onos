# Hybrid Region Tenancy Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Isolate health-insurance clients with django-tenants schemas and isolate regions within each client using django-multitenant `tenant_id`, with every request requiring both client and region.

**Architecture:** Client = Postgres schema (`TenantMixin`). Region = row in the client schema and django-multitenant current tenant. Hybrid DB ENGINE combines tenants `search_path` with multitenant composite-FK SchemaEditor. URL shape: `/client/{domain}/{region_code}/api/...`.

**Tech Stack:** Django 4.2, django-tenants, django-multitenant 4.1.1, Django Ninja, PostgreSQL 15, pytest

**Status:** Implemented in-repo (spike passed: composite FK `(member_id, region_id)` verified). Use this document for onboarding and follow-up work.

---

### Task 1: Hybrid database ENGINE

**Files:**
- Create: `starterapp/db/backends/hybrid_postgresql/base.py`
- Modify: `starterapp/settings.py` (`DATABASES['default']['ENGINE']`)

**Step 1:** Point ENGINE at `starterapp.db.backends.hybrid_postgresql`.

**Step 2:** Subclass `django_tenants.postgresql_backend.base.DatabaseWrapper` and set `SchemaEditorClass` / `features_class` from `django_multitenant.backends.postgresql.base`.

**Step 3:** Verify with `migrate_schemas --tenant` and inspect `pg_constraint` for composite FKs on `TenantForeignKey` fields.

---

### Task 2: Region + Member models

**Files:**
- Modify: `tenant_app/models.py`
- Create: `tenant_app/managers.py`
- Create: `tenant_app/migrations/0002_region_subtenancy.py`

**Step 1:** Add `Region` (`TenantMeta.tenant_field_name = "id"`).

**Step 2:** Convert `Member` to `TenantModel` with `region` FK, `StrictRegionTenantManager`, and `UniqueConstraint(id, region)` for composite FK targets on vanilla Postgres.

**Step 3:** Add `MemberNote` with `TenantForeignKey(Member)` to exercise composite FK DDL.

**Step 4:** Run `makemigrations` / `migrate_schemas --tenant`. Data migration for existing members must use SQL (not `apps.get_model` + TenantModelMixin).

---

### Task 3: Request resolution middleware

**Files:**
- Create: `tenant_app/middleware.py`
- Create: `tenant_app/context.py`
- Modify: `starterapp/settings.py` (`MIDDLEWARE`, `TENANT_STRICT_MODE = True`)

**Step 1:** After `TenantSubfolderMiddleware`, add `RegionSubfolderMiddleware`.

**Step 2:** Parse `/client/{domain}/{region_code}/...`, `set_current_tenant(region)`, rewrite `path_info` to strip region, hard-fail with 400 if region segment missing, 404 if unknown.

**Step 3:** Provide `client_region_context(client, region)` for shell/jobs/tests; always `unset_current_tenant` on response/exception.

---

### Task 4: APIs and admin

**Files:**
- Modify: `tenant_app/api.py`
- Modify: `tenant_app/admin.py`

**Step 1:** Scope member CRUD under region context; set `region=request.region` on create.

**Step 2:** Expose `GET /regions/current`.

**Step 3:** Register Region / Member / MemberNote in admin with region list filters.

---

### Task 5: Isolation tests

**Files:**
- Modify: `tenant_app/tests/conftest.py`
- Modify: `tenant_app/tests/test_tenant_isolation.py`
- Modify: `tenant_app/tests/test_integration_members.py`
- Modify: `tenant_app/tests/test_unit_members.py`

**Step 1:** Helper `region_api_url(domain, region_code, path)`.

**Step 2:** Assert cross-client and same-client cross-region isolation; assert missing region hard-fail; assert `StrictRegionTenantManager` raises `EmptyTenant`; assert composite FK exists in Postgres.

**Step 3:** Run `pytest` — expect all green.

---

### Task 6: Docs and Risk 5 follow-up

**Files:**
- Modify: `README.md`
- Create: `docs/django-multitenant-allowlist.md`
- Create: `docs/plans/2026-08-04-hybrid-region-tenancy.md` (this file)

Document allowlisted/denylisted django-multitenant features and CI expectations for vanilla Postgres 15.
