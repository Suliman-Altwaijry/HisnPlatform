from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from billing import moyasar, services
from billing.models import CheckoutOrder, Subscription
from core.testing import make_workspace, use_workspace

from .tests import LIVE_SETTINGS

LIVE_MODE = {**LIVE_SETTINGS, "MOYASAR_ENVIRONMENT": "live", "MOYASAR_SECRET_KEY": "sk_live_placeholder"}
CONSENT = {"agree_renewal": "on", "agree_terms": "on"}


class KeyModeTests(SimpleTestCase):
    def test_the_key_must_match_the_mode(self):
        for mode, key, ready in (("live", "sk_live_x", True), ("live", "sk_test_x", False),
                                 ("test", "sk_test_x", True), ("test", "sk_live_x", False)):
            with self.subTest(mode=mode, key=key), override_settings(
                    **{**LIVE_SETTINGS, "MOYASAR_ENVIRONMENT": mode, "MOYASAR_SECRET_KEY": key}):
                self.assertEqual(moyasar.is_configured("business"), ready)


class WorkspaceCase(TestCase):
    def setUp(self):
        self.organization, self.owner = make_workspace("Acme")
        use_workspace(self.client, self.owner, self.organization)
        self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = "en"

    def pay(self, plan):
        return self.client.post(reverse("billing:checkout", args=[plan]), CONSENT)

    def created(self, provider_id):
        return mock.patch("billing.moyasar.create_subscription",
                          return_value={"id": provider_id, "status": "initiated"})


@override_settings(**LIVE_MODE)
class SwitchToLiveTests(WorkspaceCase):
    def setUp(self):
        super().setUp()
        self.test_sub = Subscription.objects.create(
            organization=self.organization, plan_code="business", provider_id="sub_test", status="active")
        self.organization.plan_code = "business"
        self.organization.save()

    def test_a_test_card_subscription_ends_and_a_real_payment_can_start(self):
        with self.created("sub_live"):
            response = self.pay("business")
        self.assertRedirects(response, "https://checkout.moyasar.com/subscriptions/sub_live", fetch_redirect_response=False)
        self.test_sub.refresh_from_db()
        self.organization.refresh_from_db()
        self.assertEqual((self.test_sub.status, self.organization.plan_code), ("expired", "free"))
        self.assertTrue(Subscription.objects.get(provider_id="sub_live").live)

    def test_live_subscriptions_are_kept(self):
        Subscription.objects.filter(pk=self.test_sub.pk).update(live=True)
        self.assertEqual(services.retire_test_subscriptions(), 0)

    @override_settings(MOYASAR_ENVIRONMENT="test")
    def test_nothing_ends_in_test_mode(self):
        self.assertEqual(services.retire_test_subscriptions(), 0)


@override_settings(**LIVE_SETTINGS)
class UnpaidCheckoutTests(WorkspaceCase):
    url = "https://checkout.moyasar.com/subscriptions/sub_1"
    next_url = "https://checkout.moyasar.com/subscriptions/sub_2"

    def setUp(self):
        super().setUp()
        with self.created("sub_1"):
            self.pay("business")

    def fetch(self, status):
        return mock.patch("billing.moyasar.fetch_subscription", return_value={"id": "sub_1", "status": status})

    def test_billing_offers_the_payment_page_again(self):
        response = self.client.get(reverse("billing:index"))
        self.assertContains(response, f'href="{self.url}"')
        self.assertContains(response, reverse("billing:checkout", args=["essential"]))
        self.assertNotContains(response, reverse("billing:cancel"))

    def test_same_plan_resumes_without_a_second_subscription(self):
        with self.fetch("initiated"), self.created("sub_2") as create:
            self.assertRedirects(self.pay("business"), self.url, fetch_redirect_response=False)
        create.assert_not_called()

    def test_another_plan_ends_the_unpaid_one_first(self):
        with self.fetch("initiated"), self.created("sub_2"), \
                mock.patch("billing.moyasar.abandon_subscription", return_value={"status": "canceled"}) as abandon:
            self.assertRedirects(self.pay("essential"), self.next_url, fetch_redirect_response=False)
        abandon.assert_called_once_with("sub_1")
        self.assertEqual(Subscription.objects.get(provider_id="sub_1").status, "canceled")

    def test_an_expired_sign_up_starts_again(self):
        with self.fetch("expired"), self.created("sub_2"):
            self.assertRedirects(self.pay("business"), self.next_url, fetch_redirect_response=False)

    def test_a_payment_that_already_arrived_is_never_taken_twice(self):
        with self.fetch("active"), self.created("sub_2") as create:
            self.assertRedirects(self.pay("essential"), reverse("billing:index"))
        create.assert_not_called()
        self.organization.refresh_from_db()
        self.assertEqual(self.organization.plan_code, "business")
        self.assertEqual(CheckoutOrder.objects.count(), 1)

    def test_moyasar_down_changes_nothing(self):
        with mock.patch("billing.moyasar.fetch_subscription", side_effect=moyasar.MoyasarError("unreachable")), \
                self.created("sub_2") as create:
            self.assertRedirects(self.pay("business"), reverse("billing:index"))
        create.assert_not_called()
