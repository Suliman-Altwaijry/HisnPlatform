from django.contrib import admin

from .models import ConsultantProfile


@admin.register(ConsultantProfile)
class ConsultantProfileAdmin(admin.ModelAdmin):
    """Let platform superusers inspect marketplace profiles in Django admin."""

    list_display = ("display_name", "user", "status", "specialties", "years_experience", "has_photo")
    list_filter = ("status",)
    search_fields = ("display_name", "specialties", "user__email", "user__username")
    readonly_fields = (
        "user", "display_name", "bio", "bio_ar", "specialties", "languages", "years_experience",
        "certifications", "portfolio", "portfolio_url", "website_url", "availability", "status",
        "decision_reason", "rating_average", "rating_count", "photo_updated_at",
    )
    fields = readonly_fields

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
