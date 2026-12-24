from django.conf import settings
from django.core.management import call_command
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from consultants.models import ConsultantProfile
from tickets.models import Rating, RatingReply, Ticket


@override_settings(HISN_FLAGS_ON={"marketplace"}, HISN_FLAGS_OFF=set(), HISN_ENV="local", DEMO_MODE_ENABLED=True)
class ExpertPageTests(TestCase):
    def test_seed_is_repeatable_and_profile_is_visible(self):
        call_command("seed_expert", name="Naif Al-Rashidi", verbosity=0)
        call_command("seed_expert", name="Naif Al-Rashidi", verbosity=0)
        profile = ConsultantProfile.objects.get(user__username="sample-expert-naif")
        url = reverse("consultants:expert", args=[profile.pk])
        self.assertContains(self.client.get(url), "Naif Al-Rashidi")
        self.assertContains(self.client.get(reverse("consultants:directory")), url)
        profile.status = ConsultantProfile.Status.PENDING
        profile.save(update_fields=["status"])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_only_public_reviews_and_replies_are_shown_and_counted(self):
        self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = "en"
        call_command("seed_expert", verbosity=0)
        profile = ConsultantProfile.objects.get(user__username="sample-expert-naif")
        scores = {"stars": 5, "expertise": 5, "communication": 5, "timeliness": 5}
        for comment, visibility in (("Clear and quick.", Rating.Visibility.PUBLIC), ("Not checked yet.", Rating.Visibility.PENDING)):
            ticket = Ticket.objects.create(consultant=profile, title="Private title", status=Ticket.Status.CLOSED)
            rating = Rating.objects.create(ticket=ticket, comment=comment, visibility=visibility, **scores)
            RatingReply.objects.create(rating=rating, body=f"Reply to: {comment}", visibility=visibility)
        page = self.client.get(reverse("consultants:expert", args=[profile.pk]))
        self.assertContains(page, "Clear and quick.", count=2)
        self.assertContains(page, "Consultant reply")
        self.assertContains(page, "1 review<")
        self.assertNotContains(page, "Not checked yet.")
        self.assertNotContains(page, "Private title")

    @override_settings(HISN_ENV="production")
    def test_seed_refuses_production(self):
        from django.core.management.base import CommandError

        with self.assertRaises(CommandError):
            call_command("seed_expert", verbosity=0)


class ConsultantAdminTests(TestCase):
    def test_superuser_can_find_marketplace_profile_in_django_admin(self):
        user = get_user_model().objects.create_superuser(
            username="platform-admin", email="platform-admin@example.com", password="test-password",
        )
        expert_user = get_user_model().objects.create_user(
            username="saad-sample", email="saad@example.com", password="unused-password",
            account_type="consultant",
        )
        ConsultantProfile.objects.create(
            user=expert_user, display_name="Saad Al-Harbi", bio="Sample profile", specialties="Web security",
            languages="Arabic, English", years_experience=12, availability="Weekdays",
            status=ConsultantProfile.Status.VERIFIED,
        )
        self.client.force_login(user)
        response = self.client.get(reverse("admin:consultants_consultantprofile_changelist"))
        self.assertContains(response, "Saad Al-Harbi")
