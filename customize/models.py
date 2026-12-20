"""Weblate Docker customization for Android plural forms."""

from __future__ import annotations

from django.db.models.signals import post_migrate
from django.dispatch import receiver

# Weblate language code -> (plural count, gettext-style plural formula).
# The extra fourth form on pl/ru/uk/cs is Android's ``other`` quantity;
# the three-form formulas intentionally leave that decimal form unused by
# integer example counts while still allowing four stored/exported forms.
ANDROID_PLURAL_RULES: dict[str, tuple[int, str]] = {
    "pl": (
        4,
        "n==1 ? 0 : n%10>=2 && n%10<=4 && (n%100<10 || n%100>=20) ? 1 : 2",
    ),
    "ru": (
        4,
        "n%10==1 && n%100!=11 ? 0 : n%10>=2 && n%10<=4 && (n%100<10 || n%100>=20) ? 1 : 2",
    ),
    "uk": (
        4,
        "n%10==1 && n%100!=11 ? 0 : n%10>=2 && n%10<=4 && (n%100<10 || n%100>=20) ? 1 : 2",
    ),
    "cs": (
        4,
        "(n==1) ? 0 : (n>=2 && n<=4) ? 1 : 2",
    ),
    "id": (1, "0"),
    "ja": (1, "0"),
    "ko": (1, "0"),
    "zh_Hans": (1, "0"),
    "zh_Hant": (1, "0"),
}

# translate-toolkit splits decimal-only CLDR categories out of the main
# tag list for these languages. Android files still need the full four
# quantities in this order, so expose them to the Android parser/exporter.
ANDROID_PLURAL_TAG_OVERRIDES: dict[str, list[str]] = {
    "pl": ["one", "few", "many", "other"],
    "ru": ["one", "few", "many", "other"],
    "uk": ["one", "few", "many", "other"],
    "cs": ["one", "few", "many", "other"],
}


def _patch_translate_toolkit_plural_tags() -> None:
    try:
        from translate.lang import data as lang_data
    except ImportError:
        return

    for code, tags in ANDROID_PLURAL_TAG_OVERRIDES.items():
        lang_data.plural_tags[code] = list(tags)
        lang_data.DECIMAL_EXTRA_TAGS.pop(code, None)


_patch_translate_toolkit_plural_tags()


def _apply_rule(language) -> None:
    from weblate.lang.models import Plural

    rule = ANDROID_PLURAL_RULES.get(language.code)
    if rule is None:
        return
    number, formula = rule
    Plural.objects.update_or_create(
        language=language,
        source=Plural.SOURCE_ANDROID,
        defaults={"number": number, "formula": formula},
    )


def apply_android_plural_rules() -> None:
    """Ensure configured languages and existing Android translations use the rules."""
    from weblate.lang.models import Language, Plural
    from weblate.trans.models import Translation

    for language in Language.objects.filter(code__in=ANDROID_PLURAL_RULES):
        try:
            _apply_rule(language)
            plural = Plural.objects.filter(
                language=language, source=Plural.SOURCE_ANDROID
            ).first()
            if plural is not None:
                Translation.objects.filter(
                    language=language, component__file_format="aresource"
                ).exclude(plural=plural).update(plural=plural)
        except Exception:
            # Do not prevent startup/migrations if the database is not ready.
            continue


def apply_android_plural_rules_for_language(sender, instance, **kwargs) -> None:
    """Apply the rule automatically when a matching language is created."""
    try:
        _apply_rule(instance)
    except Exception:
        # Ignore failures during early fixture loading/migrations.
        pass


@receiver(post_migrate, dispatch_uid="customize.android_plural_rules_post_migrate")
def _on_post_migrate(sender, **kwargs) -> None:
    if getattr(sender, "label", None) == "lang" or getattr(sender, "name", None) == "weblate.lang":
        apply_android_plural_rules()
