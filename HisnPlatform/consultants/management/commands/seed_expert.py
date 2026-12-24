"""Create a fictional expert for local marketplace testing."""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.text import slugify
from django.utils import timezone

from accounts.models import AccountType
from consultants import photos
from consultants.models import ConsultantProfile


class Command(BaseCommand):
    help = "Create a fictional local expert profile. Optionally supply --photo PATH."

    def add_arguments(self, parser):
        parser.add_argument("--photo", help="Path to a portrait for this fictional test profile.")
        parser.add_argument("--name", default="Naif Al-Rashidi", help="Fictional expert name.")

    @transaction.atomic
    def handle(self, *args, **options):
        if settings.HISN_ENV != "local" or not settings.DEMO_MODE_ENABLED:
            raise CommandError("Expert sample data requires local demo mode.")
        photo = None
        if options["photo"]:
            try:
                with open(options["photo"], "rb") as stream:
                    photo = photos.process(File(stream))
            except OSError as exc:
                raise CommandError("Could not read the supplied photo.") from exc
        name = " ".join(options["name"].split())
        if not name or len(name) > 120:
            raise CommandError("Provide a name from 1 to 120 characters.")
        slug = slugify(name)
        username = "sample-expert-naif" if slug == "naif-al-rashidi" else f"sample-expert-{slug}"
        first_name, _, last_name = name.partition(" ")
        user, created = get_user_model().objects.get_or_create(
            username=username,
            defaults={"email": f"{username}@example.com", "first_name": first_name, "last_name": last_name,
                      "account_type": AccountType.CONSULTANT, "is_active": True, "email_verified_at": timezone.now()},
        )
        if created:
            user.set_unusable_password()
            user.save(update_fields=["password"])
        elif user.account_type != AccountType.CONSULTANT:
            raise CommandError("The sample username belongs to another account type.")
        profile, _created = ConsultantProfile.objects.get_or_create(user=user, defaults={
            "display_name": name,
            "bio": "Independent cybersecurity consultant based in Riyadh with 12 years of experience helping "
                   "small businesses secure their websites, Microsoft 365 tenants and business email. "
                   "Focuses on practical assessments and clear remediation plans.",
            "bio_ar": "مستشار أمن سيبراني مستقل في الرياض، لديه 12 عاماً من الخبرة في حماية مواقع الشركات الصغيرة "
                      "وبيئات Microsoft 365 والبريد الإلكتروني. يركز على التقييمات العملية وخطط المعالجة الواضحة.",
            "specialties": "Web security, Email security, Microsoft 365, Security assessments",
            "languages": "Arabic, English", "years_experience": 12,
            "certifications": "CISSP (sample), Microsoft SC-200 (sample)",
            "portfolio": "Sample projects include a Microsoft 365 security review for a clinic and a "
                         "web security assessment for a retail business.",
            "availability": "Sunday–Thursday, 9 AM–5 PM (Riyadh)",
            "status": ConsultantProfile.Status.VERIFIED,
        })
        if photo:
            profile.photo = photo
            profile.photo_updated_at = timezone.now()
            profile.save(update_fields=["photo", "photo_updated_at"])
        self.stdout.write(self.style.SUCCESS(f"{profile.display_name}: /consultant/experts/{profile.pk}/"))
