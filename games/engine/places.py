"""Story lines that name a place ("off a cliff", "under the river") only fit some terrains. When a
line does not fit the zone where it happens, another version of the same line is told instead
(Arena.add_to_story), so the story matches the map. No dice: a replay stays the same."""

TREES = {
    "forest",
    "grove",
    "jungle",
    "orchard",
    "park",
    "oasis",
    "monkeys",
    "jabberjays",
    "lightning",
    "island",
}
WATER = {"lake", "river", "stream", "sea", "wave", "reef", "swamp", "marsh", "dam", "beach", "oasis", "ice"}
ROCK = {"cliff", "mountain", "peak", "canyon", "mesa", "hills", "cave", "volcano", "glacier", "ruins"}
HIGH = {"cliff", "mountain", "peak", "canyon", "mesa", "glacier", "volcano", "tower", "stands", "dam"}
HOT_GROUND = {"volcano", "lava", "ash", "glacier", "ice", "snow"}

# (group, variant): the terrains where that version of the line fits
FITS = {
    ("filler.day", 0): TREES,  # climbs a tree
    ("filler.day", 1): WATER,  # follows a stream
    ("filler.day", 8): ROCK | {"tunnel"},  # hides in a cave
    ("filler.night", 2): TREES,  # sleeps high in a tree
    ("combat.kill_bare_handed", 1): HIGH,  # pushes off a cliff
    ("combat.kill_bare_handed", 3): WATER,  # holds under the river
    ("hazard.deadly", 1): TREES,  # falls from a tree
    ("hazard.deadly", 2): WATER,  # drinks from a poisoned pond
    ("hazard.wounding", 1): HOT_GROUND,  # burned by a geyser
    ("hazard.close_call", 0): ROCK,  # outruns a rockslide
}


def fits(line, terrain):
    return terrain in FITS.get((line.group, line.variant), {terrain})


def line_for(line, terrain, variants):
    """line if it fits the terrain, else the first version of the same line that does."""
    if fits(line, terrain):
        return line
    return next((other for other in variants if fits(other, terrain)), line)
