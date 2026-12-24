"""Terms and Privacy pages, and where people are asked to accept them."""
from django.conf import settings
from django.test import TestCase, override_settings
from django.urls import reverse

from . import legal
from .testing import make_workspace, use_workspace


class LegalPageTests(TestCase):
    def setUp(self):
        self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = "en"

    def test_every_section_is_listed_and_shown_once(self):
        for name, document in (("terms", legal.TERMS), ("privacy", legal.PRIVACY)):
            page = self.client.get(reverse(f"core:{name}"))
            for section in document.sections:
                with self.subTest(page=name, section=section.slug):
                    self.assertContains(page, f'href="#{section.slug}"', count=1)
                    self.assertContains(page, f'<section id="{section.slug}"', count=1)
            self.assertContains(page, f'datetime="{document.updated:%Y-%m-%d}"')
            self.assertNotContains(page, "Draft")

    def test_pages_follow_the_visitor_language(self):
        self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = "ar"
        self.assertContains(self.client.get(reverse("core:terms")), "شروط الاستخدام")
        self.assertContains(self.client.get(reverse("core:privacy")), "سياسة الخصوصية")

    @override_settings(MOYASAR_TERMS_VERSION="2030-01-02")
    def test_terms_show_the_version_that_checkout_records(self):
        self.assertContains(self.client.get(reverse("core:terms")), "2030-01-02")
        self.assertNotContains(self.client.get(reverse("core:privacy")), "2030-01-02")

    def test_sign_up_links_both_pages(self):
        for name in ("signup_company", "signup_consultant"):
            with self.subTest(form=name):
                page = self.client.get(reverse(f"accounts:{name}"))
                self.assertContains(page, "By creating an account, you accept the")
                self.assertContains(page, f'<a href="{reverse("core:terms")}" target="_blank"')
                self.assertContains(page, f'<a href="{reverse("core:privacy")}" target="_blank"')

    def test_settings_say_what_the_ai_receives(self):
        """Scan reports send DNS records and email protection sends the sender's domain, so both must be named."""
        organization, owner = make_workspace("Acme")
        use_workspace(self.client, owner, organization)
        page = self.client.get(reverse("organizations:settings"))
        self.assertContains(page, "public DNS records, which can contain domain names and a contact email address")
        self.assertContains(page, "warning-sign codes, the sender's domain")
        self.assertContains(page, f'{reverse("core:privacy")}#ai')
        self.assertNotContains(page, "personal data are never sent")
