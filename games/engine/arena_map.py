"""The arena: 19 hexagon zones. The Cornucopia in the middle, 6 zones around it, 12 on the edge.

A zone is a terrain key ("forest", "lake"...). What a terrain is called and how it looks lives in
games/arena_themes.py; the engine only needs the shape, who is next to whom, and which disasters
a terrain draws. The same terrains and seed always give the same map, so a game can be replayed.
"""

import random
from dataclasses import dataclass

CORNUCOPIA = "cornucopia"
CENTRE = 0  # the Cornucopia's zone id

# Axial hex directions, in turning order: walking a ring along them visits neighbours one after another.
DIRECTIONS = [(1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1)]

# The outer ring closes from this day on, a few zones each day, which drives the survivors together.
CLOSING_FROM_DAY = 4
ZONES_CLOSED_PER_DAY = 2


@dataclass(frozen=True)
class Zone:
    id: int
    q: int  # axial hex coordinates
    r: int
    ring: int  # 0 the Cornucopia, 1 around it, 2 the edge
    terrain: str


def ring_coordinates(radius):
    """The cells of one ring, in turning order (each next to the one before)."""
    if radius == 0:
        return [(0, 0)]
    q, r = DIRECTIONS[4][0] * radius, DIRECTIONS[4][1] * radius
    cells = []
    for dq, dr in DIRECTIONS:
        for _ in range(radius):
            cells.append((q, r))
            q, r = q + dq, r + dr
    return cells


COORDINATES = ring_coordinates(0) + ring_coordinates(1) + ring_coordinates(2)  # zone id = index


def hex_distance(a, b):
    dq, dr = a[0] - b[0], a[1] - b[1]
    return (abs(dq) + abs(dr) + abs(dq + dr)) // 2


class ArenaMap:
    def __init__(self, terrains, closing_order):
        """terrains: one terrain key per zone id. closing_order: the edge zones, in the order they close."""
        self.zones = [
            Zone(i, q, r, hex_distance((q, r), (0, 0)), terrain)
            for i, ((q, r), terrain) in enumerate(zip(COORDINATES, terrains, strict=True))
        ]
        self.closing_order = list(closing_order)
        id_of = {(zone.q, zone.r): zone.id for zone in self.zones}
        self._neighbours = {
            zone.id: [
                id_of[cell] for cell in ((zone.q + dq, zone.r + dr) for dq, dr in DIRECTIONS) if cell in id_of
            ]
            for zone in self.zones
        }

    def neighbours(self, zone_id):
        return self._neighbours[zone_id]

    def distance(self, a, b):
        za, zb = self.zones[a], self.zones[b]
        return hex_distance((za.q, za.r), (zb.q, zb.r))

    def closed(self, day):
        """The zones the Gamemakers have sealed off by this day."""
        count = max(0, day - CLOSING_FROM_DAY + 1) * ZONES_CLOSED_PER_DAY
        return set(self.closing_order[:count])

    def terrains(self):
        return [zone.terrain for zone in self.zones]


def generate_map(inner, outer, seed):
    """A map from a theme's terrains: inner (6, around the Cornucopia) and outer (12, the edge), each
    in turning order so neighbours in the list are neighbours on the map. The seed turns and mirrors
    the layout and swaps a few edge zones, so the same theme never looks quite the same."""
    dice = random.Random(seed)
    inner, outer = list(inner), list(outer)
    turn = dice.randrange(6)
    inner = inner[turn:] + inner[:turn]
    outer = outer[2 * turn :] + outer[: 2 * turn]  # one turn = 1 inner zone = 2 edge zones
    if dice.random() < 0.5:  # mirror: walk both rings the other way round
        inner = inner[:1] + inner[1:][::-1]
        outer = outer[:1] + outer[1:][::-1]
    for _ in range(2):  # swap two pairs of neighbours on the edge
        i = dice.randrange(12)
        outer[i], outer[(i + 1) % 12] = outer[(i + 1) % 12], outer[i]
    edge_ids = list(range(7, 19))
    dice.shuffle(edge_ids)
    return ArenaMap([CORNUCOPIA, *inner, *outer], edge_ids)


def plain_map():
    """A map with no particular terrain (the engine tests use it)."""
    return generate_map(["meadow"] * 6, ["forest"] * 12, 0)
