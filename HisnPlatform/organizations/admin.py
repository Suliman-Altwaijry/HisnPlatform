from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils.translation import gettext as _

from tickets.services import unsettled_tickets

from . import services
from .models import AuditEvent, Invitation, Membership, Organization


class MembershipInline(admin.TabularInline):
    model = Membership
    extra = 0
    raw_id_fields = ("user",)


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name", "plan_code", "is_demo", "ai_opt_in", "created_at")
    list_filter = ("plan_code", "is_demo")
    search_fields = ("name",)
    inlines = [MembershipInline]

    def get_deleted_objects(self, objs, request):
        """Refuse for the same reasons as the owner's page. Settled money records are kept, so they do not block."""
        to_delete, model_count, perms_needed, _protected = super().get_deleted_objects(objs, request)
        blockers = [f"{organization}: {reason}" for organization in objs for reason in _deletion_blockers(organization)]
        return to_delete, model_count, perms_needed, blockers

    def delete_model(self, request, obj):
        if services.delete_workspace(obj, request.user):
            raise PermissionDenied  # A payment started after the check above. The admin rolls everything back.

    @transaction.atomic
    def delete_queryset(self, request, queryset):
        for organization in queryset:
            self.delete_model(request, organization)


def _deletion_blockers(organization):
    if organization.is_demo:
        return [_("The demo workspace is reset with the demo command instead.")]
    reasons = []
    if services.has_running_plan(organization):
        reasons.append(_("Cancel the paid subscription before deleting the workspace."))
    for ticket in unsettled_tickets(organization):
        payout = getattr(ticket, "payout", None)
        text = _("Ticket #%(id)s “%(title)s”, consultant payout: %(status)s") if payout else _(
            "Ticket #%(id)s “%(title)s”: %(status)s")
        reasons.append(text % {"id": ticket.pk, "title": ticket.title,
                               "status": (payout or ticket).get_status_display()})
    return reasons


@admin.register(Invitation)
class InvitationAdmin(admin.ModelAdmin):
    list_display = ("email", "organization", "role", "created_at", "accepted_at", "revoked_at")
    exclude = ("token",)


@admin.register(AuditEvent)
class AuditEventAdmin(admin.ModelAdmin):
    list_display = ("created_at", "organization", "actor", "action", "target")
    list_filter = ("action",)
    readonly_fields = [field.name for field in AuditEvent._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
