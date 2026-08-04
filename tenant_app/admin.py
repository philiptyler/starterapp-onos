from django.contrib import admin
from .models import Region, Member, MemberNote


@admin.register(Region)
class RegionAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "created_at")
    prepopulated_fields = {"code": ("name",)}
    search_fields = ("name", "code")


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "region", "created_at")
    list_filter = ("region",)
    search_fields = ("name", "email")


@admin.register(MemberNote)
class MemberNoteAdmin(admin.ModelAdmin):
    list_display = ("id", "member", "region", "created_at")
    list_filter = ("region",)
