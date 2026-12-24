from unittest.mock import patch
from uuid import uuid4

from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone, translation

from accounts.models import AccountType
from billing.models import Subscription
from consultants.models import ConsultantProfile
from core.testing import add_member, make_user, make_workspace, use_workspace
from findings.models import Finding
from organizations.models import AuditEvent, Organization, Role
from staff.models import QueueItem, StaffAuditEvent
from staff.tests.helpers import make_staff, sign_in
from tickets.models import Payout, Rating, Refund, Ticket, TicketMessage, TicketPayment
from tickets.services import DISPUTE_KIND

S = Ticket.Status


@override_settings(HISN_FLAGS_ON={"marketplace", "staff_console"}, HISN_FLAGS_OFF=set(), LANGUAGE_CODE="en")
class DeleteWorkspaceTests(TestCase):
    def setUp(self):
        self.organization, self.owner = make_workspace("Acme")
        self.consultant = make_user("consultant")
        self.consultant.account_type = AccountType.CONSULTANT
        self.consultant.save(update_fields=["account_type"])
        self.profile = ConsultantProfile.objects.create(
            user=self.consultant, status=ConsultantProfile.Status.VERIFIED, display_name="Expert", years_experience=5)
        self.url = reverse("organizations:delete")
        use_workspace(self.client, self.owner, self.organization)

    def ticket(self, status=S.CLOSED, paid=True, payout=None, organization=None, **fields):
        ticket = Ticket.objects.create(organization=organization or self.organization, consultant=self.profile,
                                       opened_by=self.owner, status=status, quote_halalas=20_000,
                                       **{"title": "Our leaked passwords", **fields})
        TicketMessage.objects.create(ticket=ticket, author=self.owner, by_consultant=False, body="Private details")
        if paid is not None:
            TicketPayment.objects.create(ticket=ticket, checkout_id=uuid4(), paid_at=timezone.now() if paid else None,
                                         provider_payment_id=uuid4() if paid else None)
        if payout:
            Payout.objects.create(ticket=ticket, gross_halalas=20_000, commission_halalas=4_000, net_halalas=16_000,
                                  status=payout)
        return ticket

    def delete(self, **extra):
        return self.client.post(self.url, {"confirm_name": "Acme"}, **extra)

    def assertNotDeleted(self):
        self.assertTrue(Organization.objects.filter(pk=self.organization.pk).exists())
        self.assertFalse(AuditEvent.objects.filter(action="workspace.deleted").exists())
        self.assertEqual(self.client.session["active_organization_id"], self.organization.pk)

    def test_closed_paid_consultation_keeps_its_records_and_loses_its_content(self):
        finding = Finding.objects.create(organization=self.organization, control="email.dmarc", fingerprint="f")
        support = QueueItem.objects.create(queue="customer_service", kind=DISPUTE_KIND, title="Dispute",
                                           organization=self.organization, status=QueueItem.Status.DONE)
        ticket = self.ticket(payout=Payout.Status.PAID, finding=finding, support_item=support,
                             dispute_reason="They saw our network map")
        payment_id = ticket.payment.provider_payment_id
        refund = Refund.objects.create(ticket=ticket, amount_halalas=5_000, reason="Agreed", status="refunded")
        rating = Rating.objects.create(ticket=ticket, author=self.owner, stars=5, expertise=5, communication=5,
                                       timeliness=5, comment="Clear guidance", visibility="public")

        response = self.delete()

        self.assertRedirects(response, reverse("core:overview"), fetch_redirect_response=False)
        self.assertFalse(Organization.objects.filter(pk=self.organization.pk).exists())
        ticket = Ticket.objects.get(pk=ticket.pk)
        self.assertEqual((ticket.organization, ticket.finding, ticket.support_item), (None, None, None))
        self.assertEqual((ticket.title, ticket.dispute_reason, ticket.status), (f"#{ticket.pk}", "", S.CLOSED))
        self.assertFalse(TicketMessage.objects.exists())
        self.assertEqual((ticket.payment.provider_payment_id, ticket.quote_halalas), (payment_id, 20_000))
        self.assertEqual((ticket.payout.net_halalas, ticket.payout.status), (16_000, Payout.Status.PAID))
        self.assertEqual((ticket.refund, ticket.rating), (refund, rating))
        events = AuditEvent.objects.filter(organization=None, actor=self.owner)
        self.assertEqual(events.get(action="workspace.deleted").target, "Acme")
        detached = events.get(action="marketplace.ticket.detached")
        self.assertEqual((detached.target, detached.detail), (str(ticket.pk), {"workspace": "Acme"}))

    def test_only_this_workspace_is_touched(self):
        other, _owner = make_workspace("Other")
        theirs = self.ticket(organization=other, payout=Payout.Status.OWED)
        self.ticket()
        self.assertEqual(self.delete().status_code, 302)
        theirs.refresh_from_db()
        self.assertEqual((theirs.organization, theirs.title, theirs.messages.count()), (other, "Our leaked passwords", 1))

    def test_consultations_that_never_reached_payment_are_deleted_with_the_workspace(self):
        for status in (S.REQUESTED, S.QUOTED, S.DECLINED, S.CANCELLED):
            self.ticket(status, paid=None)
        self.assertEqual(self.delete().status_code, 302)
        self.assertFalse(Ticket.objects.exists())

    def test_cancelled_checkout_and_full_refund_do_not_block(self):
        tickets = [self.ticket(S.CANCELLED, paid=False), self.ticket(S.REFUNDED)]
        self.assertEqual(self.delete().status_code, 302)
        self.assertEqual(TicketPayment.objects.filter(ticket__in=tickets, ticket__organization=None).count(), 2)

    def test_unsettled_consultations_stop_the_deletion_with_an_explanation(self):
        cases = [
            (dict(status=S.QUOTED, paid=False), "A payment was started. Pay the quote or cancel the ticket."),
            (dict(status=S.PAID), "The consultation is still open."),
            (dict(status=S.IN_PROGRESS), "The consultation is still open."),
            (dict(status=S.RESOLVED), "The consultation is still open."),
            (dict(status=S.DISPUTED), "Customer service is reviewing this ticket."),
            (dict(status=S.ESCALATED), "Customer service is reviewing this ticket."),
            (dict(payout=Payout.Status.OWED), "HISN has not finished paying the consultant."),
            (dict(payout=Payout.Status.SENDING), "HISN has not finished paying the consultant."),
        ]
        for fields, reason in cases:
            with self.subTest(**fields):
                self.ticket(title="Settled earlier", payout=Payout.Status.PAID)
                ticket = self.ticket(**fields)
                page = self.client.get(self.url)
                self.assertContains(page, reason)
                self.assertNotContains(page, "confirm_name")
                response = self.delete()
                self.assertContains(response, reason, status_code=409)
                self.assertContains(response, reverse("tickets:detail", args=[ticket.pk]), status_code=409)
                self.assertNotContains(response, "Settled earlier", status_code=409)
                self.assertNotDeleted()
                self.assertFalse(Ticket.objects.filter(organization=None).exists())
                self.assertFalse(AuditEvent.objects.filter(action="marketplace.ticket.detached").exists())
                self.assertEqual(TicketMessage.objects.count(), 2)
                TicketMessage.objects.all().delete()
                for model in (Payout, TicketPayment, Ticket):
                    model.objects.all().delete()

    def test_deletion_works_once_the_payout_is_sent(self):
        ticket = self.ticket(payout=Payout.Status.OWED)
        self.assertEqual(self.delete().status_code, 409)
        Payout.objects.filter(ticket=ticket).update(status=Payout.Status.PAID, paid_at=timezone.now())
        self.assertEqual(self.delete().status_code, 302)
        self.assertTrue(Payout.objects.filter(ticket=ticket, ticket__organization=None).exists())

    def test_failed_deletion_leaves_no_audit_entry_and_no_partial_change(self):
        ticket = self.ticket()
        with patch.object(Organization, "delete", side_effect=RuntimeError("database went away")):
            with self.assertRaises(RuntimeError):
                self.delete()
        self.assertNotDeleted()
        self.assertFalse(AuditEvent.objects.filter(action="marketplace.ticket.detached").exists())
        ticket.refresh_from_db()
        self.assertEqual((ticket.organization, ticket.title, ticket.messages.count()),
                         (self.organization, "Our leaked passwords", 1))

    def test_wrong_name_paid_subscription_and_other_roles_still_stop_it(self):
        self.ticket()
        self.assertContains(self.client.post(self.url, {"confirm_name": "wrong"}), "The name does not match.")
        subscription = Subscription.objects.create(organization=self.organization, plan_code="business",
                                                   provider_id="sub", status="active")
        self.assertRedirects(self.delete(), reverse("billing:index"), fetch_redirect_response=False)
        subscription.delete()
        use_workspace(self.client, add_member(self.organization, "analyst", Role.ANALYST), self.organization)
        self.assertEqual(self.delete().status_code, 403)
        self.assertNotDeleted()

    def test_consultant_and_staff_pages_still_work_afterwards(self):
        ticket = self.ticket(payout=Payout.Status.PAID)
        Rating.objects.create(ticket=ticket, author=self.owner, stars=5, expertise=5, communication=5, timeliness=5,
                              comment="Clear guidance", visibility="public")
        Payout.objects.update(paid_at=timezone.now(), bank_reference="TRX-1")
        self.assertEqual(self.delete().status_code, 302)
        self.assertContains(self.client.get(reverse("consultants:directory")), "Clear guidance")

        self.client.force_login(self.consultant)
        for name, args in (("overview", []), ("consultant_tickets:index", []),
                           ("consultant_tickets:conversation", [ticket.pk])):
            page = self.client.get(reverse(f"consultants:{name}", args=args))
            self.assertContains(page, "Deleted workspace")
            self.assertContains(page, f"#{ticket.pk}")
        for name in ("consultant_tickets:conversation", "consultant_tickets:detail"):
            page = self.client.get(reverse(f"consultants:{name}", args=[ticket.pk]))
            self.assertContains(page, "The company deleted its workspace, and this conversation with it.")
        self.assertContains(self.client.get(reverse("consultants:payouts")), "TRX-1")
        with patch("tickets.ratings.submit_for_moderation"):
            reply = self.client.post(reverse("consultants:consultant_tickets:detail", args=[ticket.pk]),
                                     {"action": "reply", "body": "Thank you"})
        self.assertEqual(reply.status_code, 302)

        sign_in(self.client, make_staff("payout-admin", {"platform_admin": "lead"}, enrol=False))
        self.assertContains(self.client.get(reverse("staff:payouts")), "TRX-1")

    def test_explanation_is_translated(self):
        self.ticket(payout=Payout.Status.OWED)
        self.client.cookies["django_language"] = "ar"
        page = self.client.get(self.url, headers={"accept-language": "ar"})
        with translation.override("ar"):
            text = translation.gettext("You cannot delete this workspace yet. These consultations are not settled:")
        self.assertIn("لا يمكنك", text)
        self.assertContains(page, text)

    # ------------------------------------------------------------ Django admin, for HISN
    def admin_delete(self, *organizations):
        """Confirm the deletion in the admin: one workspace on its own page, several with the bulk action."""
        self.admin = get_user_model().objects.filter(is_superuser=True).first() or (
            get_user_model().objects.create_superuser("root", "root@example.com", "x"))
        self.client.force_login(self.admin)
        if len(organizations) == 1:
            url = reverse("admin:organizations_organization_delete", args=[organizations[0].pk])
            return self.client.post(url, {"post": "yes"})
        return self.client.post(reverse("admin:organizations_organization_changelist"), {
            "action": "delete_selected", "_selected_action": [o.pk for o in organizations], "post": "yes"})

    def test_admin_deletes_a_settled_workspace_and_keeps_its_records(self):
        ticket = self.ticket(payout=Payout.Status.PAID)
        self.ticket(S.REQUESTED, paid=None)
        StaffAuditEvent.objects.create(actor=self.owner, action="test", organization=self.organization)
        response = self.admin_delete(self.organization)
        self.assertRedirects(response, reverse("admin:organizations_organization_changelist"))
        self.assertFalse(Organization.objects.exists())
        self.assertEqual(Ticket.objects.get().title, f"#{ticket.pk}")
        self.assertEqual((TicketPayment.objects.count(), Payout.objects.count()), (1, 1))
        self.assertFalse(TicketMessage.objects.exists())
        event = AuditEvent.objects.get(action="workspace.deleted")
        self.assertEqual((event.target, event.actor, event.organization), ("Acme", self.admin, None))

    def test_admin_confirmation_says_what_is_kept(self):
        self.ticket(payout=Payout.Status.PAID)
        self.client.force_login(get_user_model().objects.create_superuser("root", "root@example.com", "x"))
        page = self.client.get(reverse("admin:organizations_organization_delete", args=[self.organization.pk]))
        self.assertContains(page, "Payment, payout and refund records and ratings are kept.")
        self.assertContains(page, "Yes, I’m sure")

    def test_admin_refuses_for_the_same_reasons_as_the_owner_page(self):
        def running_plan():
            Subscription.objects.create(organization=self.organization, plan_code="business", provider_id="sub",
                                        status="active")

        def demo():
            Organization.objects.filter(pk=self.organization.pk).update(is_demo=True)

        cases = [
            (lambda: self.ticket(S.ESCALATED), "“Our leaked passwords”: Escalated"),
            (lambda: self.ticket(S.QUOTED, paid=False), "“Our leaked passwords”: Quoted"),
            (lambda: self.ticket(payout=Payout.Status.OWED), "“Our leaked passwords”, consultant payout: Owed"),
            (running_plan, "Cancel the paid subscription before deleting the workspace."),
            (demo, "The demo workspace is reset with the demo command instead."),
        ]
        other, _owner = make_workspace("Other")
        for block, reason in cases:
            with self.subTest(reason=reason):
                block()
                for organizations in ([self.organization], [self.organization, other]):
                    response = self.admin_delete(*organizations)
                    self.assertContains(response, "Acme: ")
                    self.assertContains(response, reason)
                    self.assertNotContains(response, "Yes, I’m sure")
                self.assertEqual(Organization.objects.count(), 2)
                self.assertFalse(AuditEvent.objects.filter(action="workspace.deleted").exists())
                self.assertFalse(LogEntry.objects.exists())
                for model in (Payout, TicketPayment, Ticket, Subscription):
                    model.objects.all().delete()

    def test_admin_bulk_action_deletes_each_workspace_by_the_same_rules(self):
        other, _owner = make_workspace("Other")
        self.ticket(payout=Payout.Status.PAID)
        self.ticket(organization=other)
        self.assertEqual(self.admin_delete(self.organization, other).status_code, 302)
        self.assertFalse(Organization.objects.exists())
        self.assertEqual(Ticket.objects.filter(organization=None).count(), 2)
        self.assertEqual(AuditEvent.objects.filter(action="workspace.deleted").count(), 2)

    def test_admin_rolls_back_when_a_payment_starts_during_the_deletion(self):
        ticket = self.ticket()
        with patch("organizations.services.unsettled_tickets", return_value=[ticket]):
            self.assertEqual(self.admin_delete(self.organization).status_code, 403)
        self.assertTrue(Organization.objects.filter(pk=self.organization.pk).exists())
        self.assertFalse(LogEntry.objects.exists())
        self.assertFalse(AuditEvent.objects.filter(action="workspace.deleted").exists())
