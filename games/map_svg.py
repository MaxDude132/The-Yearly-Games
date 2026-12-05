"""The arena map as an SVG picture: hexagons coloured by terrain, each living tribute's face in their
zone, a skull where each tribute fell, and the zones the Gamemakers sealed off darkened."""

import math

from django.utils.html import escape
from django.utils.safestring import mark_safe
from django.utils.translation import gettext as _

from games.arena_themes import TERRAINS

HEX = 56  # radius of a hexagon, in SVG units
FACE = 9  # radius of a face
FACES_PER_ROW = 5
FACE_ROWS = 3  # more than 15 in a zone (the Bloodbath): the rest is shown as "+n"
SQRT3 = math.sqrt(3)


def centre(zone):
    """Pointy-top hexagons: the pixel centre of a zone."""
    return HEX * SQRT3 * (zone.q + zone.r / 2), HEX * 1.5 * zone.r


def corners(x, y, radius=HEX - 1.5):
    angles = [math.radians(60 * i - 30) for i in range(6)]
    return " ".join(f"{x + radius * math.cos(a):.1f},{y + radius * math.sin(a):.1f}" for a in angles)


def map_svg(arena_map, people, closed=(), highlight=None, faces=True):
    """people: [{"position", "zone", "alive", "name", "letters", "photo"}]. highlight: a position to ring.
    faces False: initials only (smaller pages, for the replay)."""
    width, height = HEX * SQRT3 * 5 + 8, HEX * 8 + 8
    parts = [
        f'<svg viewBox="{-width / 2:.0f} {-height / 2:.0f} {width:.0f} {height:.0f}" role="img" '
        f'aria-label="{escape(_("Map of the arena"))}" class="h-auto w-full">',
        '<defs><clipPath id="face" clipPathUnits="objectBoundingBox"><circle cx=".5" cy=".5" r=".5"/>'
        "</clipPath></defs>",
    ]
    for zone in arena_map.zones:
        parts.append(_zone(zone, people, zone.id in closed, highlight, faces))
    parts.append("</svg>")
    return mark_safe("".join(parts))


def _zone(zone, people, is_closed, highlight, faces):
    terrain = TERRAINS.get(zone.terrain)
    x, y = centre(zone)
    name = str(terrain.name) if terrain else zone.terrain
    parts = [
        f'<g data-zone="{zone.id}"><title>{escape(name)}</title>',
        f'<polygon points="{corners(x, y)}" fill="{terrain.colour if terrain else "#333"}" '
        'stroke="#101913" stroke-width="3"/>',
        f'<text x="{x:.1f}" y="{y - HEX * 0.52:.1f}" font-size="17" text-anchor="middle" '
        f'dominant-baseline="middle">{terrain.emoji if terrain else ""}</text>',
    ]
    living = [person for person in people if person["zone"] == zone.id and person["alive"]]
    fallen = [person for person in people if person["zone"] == zone.id and not person["alive"]]
    shown = living[: FACES_PER_ROW * FACE_ROWS]
    for index, person in enumerate(shown):
        row, column = divmod(index, FACES_PER_ROW)
        in_row = min(FACES_PER_ROW, len(shown) - row * FACES_PER_ROW)
        fx = x + (column - (in_row - 1) / 2) * (FACE * 2 + 2)
        fy = y - HEX * 0.18 + row * (FACE * 2 + 2)
        parts.append(_face(person, fx, fy, person["position"] == highlight, faces))
    if len(living) > len(shown):
        parts.append(
            f'<text x="{x:.1f}" y="{y + HEX * 0.62:.1f}" font-size="11" fill="#ece6d3" '
            f'text-anchor="middle">+{len(living) - len(shown)}</text>'
        )
    elif fallen:
        names = ", ".join(person["name"] for person in fallen)
        count = f"×{len(fallen)}" if len(fallen) > 1 else ""
        parts.append(
            f'<text x="{x:.1f}" y="{y + HEX * 0.66:.1f}" font-size="11" fill="#ece6d3" text-anchor="middle">'
            f"<title>{escape(names)}</title>💀{count}</text>"
        )
    if is_closed:
        parts.append(f'<polygon points="{corners(x, y)}" fill="#0c130e" fill-opacity=".72"/>')
        parts.append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-size="26" fill="#e0524a" text-anchor="middle" '
            f'dominant-baseline="middle"><title>{escape(_("Sealed off"))}</title>✕</text>'
        )
    parts.append("</g>")
    return "".join(parts)


def _face(person, x, y, highlighted, faces):
    title = f"<title>{escape(person['name'])}</title>"
    ring = (
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{FACE + 2.5}" fill="none" stroke="#f26a2e" '
        'stroke-width="2.5"/>'
        if highlighted
        else ""
    )
    if faces and person.get("photo"):
        return (
            f'<g>{title}<image href="{escape(person["photo"])}" x="{x - FACE:.1f}" y="{y - FACE:.1f}" '
            f'width="{FACE * 2}" height="{FACE * 2}" clip-path="url(#face)" '
            'preserveAspectRatio="xMidYMid slice"/>'
            f"{ring}</g>"
        )
    return (
        f'<g>{title}<circle cx="{x:.1f}" cy="{y:.1f}" r="{FACE}" fill="#ece6d3" stroke="#101913"/>'
        f'<text x="{x:.1f}" y="{y + 0.5:.1f}" font-size="7.5" font-weight="700" fill="#101913" '
        f'text-anchor="middle" dominant-baseline="middle">{escape(person["letters"][:2])}</text>{ring}</g>'
    )
