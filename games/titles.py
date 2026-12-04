"""Titles for the recap: a fun label for some of the tributes, from where they placed, their
kills and the crowd's cheers. Works on any list of results, so the host's recap (live) and the
shared recap (history) give the same titles."""

from django.utils.translation import gettext as _


def titles(results):
    """results: [{"name", "place", "kills", "cheers"}], in any order.
    Returns [{"icon", "title", "name", "detail"}]."""
    if len(results) < 3:
        return []
    by_place = sorted(results, key=lambda result: result["place"])
    found = [
        ("🥈", _("So close"), by_place[1], _("The last to fall")),
        ("💀", _("First to fall"), by_place[-1], _("Gone before anyone else")),
    ]

    peaceful = [result for result in by_place[1:] if result["kills"] == 0]
    if peaceful:
        found.append(("🕊️", _("Pacifist"), peaceful[0], _("Lasted the longest without a kill")))

    swinging = [result for result in by_place[3:] if result["kills"]]
    if swinging:
        best = max(swinging, key=lambda result: result["kills"])
        detail = _("%(kills)s kills, but fell anyway") % {"kills": best["kills"]}
        found.append(("⚔️", _("Went down swinging"), best, detail))

    favourite = max(results, key=lambda result: result["cheers"])
    if favourite["cheers"]:
        detail = _("%(cheers)s cheers from the crowd") % {"cheers": favourite["cheers"]}
        found.append(("❤️", _("Crowd favourite"), favourite, detail))

    return [{"icon": icon, "title": title, "name": result["name"], "detail": detail}
            for icon, title, result, detail in found]  # fmt: skip
