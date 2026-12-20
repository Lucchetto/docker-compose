from __future__ import annotations

from django.apps import AppConfig
from django.db.models.signals import post_save


class CustomizeConfig(AppConfig):
    name = "customize"

    def ready(self) -> None:
        from weblate.lang.models import Language

        from .models import apply_android_plural_rules_for_language

        post_save.connect(
            apply_android_plural_rules_for_language,
            sender=Language,
            dispatch_uid="customize.android_plural_rules_post_save",
        )
