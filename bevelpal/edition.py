"""BevelPal Free vs Pro edition gating."""

EDITION = "FREE"  # "PRO" or "FREE"
PRO_STORE_URL = "https://pkrisppy.gumroad.com/"


def is_pro() -> bool:
    """Return True when running the Pro edition."""
    return EDITION.upper() == "PRO"


def is_profile_unlocked(prof) -> bool:
    """Return True if the given ProfileDef is usable in the current edition."""
    if prof is None:
        return True
    if is_pro():
        return True
    return not bool(getattr(prof, "pro", False))


def format_profile_label(prof) -> str:
    """Format profile display name, appending ' (Pro)' when locked in Free edition."""
    if is_profile_unlocked(prof):
        return prof.name
    return f"{prof.name} (Pro)"
