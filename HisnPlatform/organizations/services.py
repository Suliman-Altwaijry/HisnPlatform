"""Deleting a workspace: the same rules for its owner and for HISN in the Django admin."""
from django.db import transaction
from django.shortcuts import get_object_or_404

from tickets.models import Ticket
from tickets.services import detach_settled_tickets, unsettled_tickets

from .models import Organization
from .tenancy import audit


def has_running_plan(organization):
    """A paid plan that Moyasar would keep charging after the workspace is gone."""
    return organization.subscriptions.filter(synthetic=False, status__in=["active", "trialing", "past_due"],
                                             cancel_at_period_end=False).exists()


def delete_workspace(organization, actor):
    """Delete the workspace and return an empty list, or change nothing and return its unsettled tickets."""
    name = organization.name
    with transaction.atomic():
        # Lock tickets first, as every ticket action does, then the workspace so no new ticket can be opened.
        list(Ticket.objects.select_for_update().filter(organization=organization).order_by("pk"))
        get_object_or_404(Organization.objects.select_for_update(), pk=organization.pk)
        unsettled = list(unsettled_tickets(organization))
        if not unsettled:
            detach_settled_tickets(organization, actor)
            organization.delete()
            audit(None, actor, "workspace.deleted", name)
    return unsettled
