"""The 12 arenas, inspired by the arenas of the books and movies. Each Games is played in the next
theme of the rotation (the least recently played one), with a new seed, so even a theme that comes
back has a different layout. The engine only sees terrain keys (engine/arena_map.py); names,
colours and emoji are here.
"""

import secrets
from dataclasses import dataclass

from django.utils.translation import gettext_lazy as _

from games.engine.arena_map import generate_map


@dataclass(frozen=True)
class Terrain:
    emoji: str
    colour: str  # the hexagon's fill on the map
    name: str


TERRAINS = {
    "cornucopia": Terrain("📯", "#8a6a1f", _("Cornucopia")),
    "forest": Terrain("🌲", "#2f5a32", _("Forest")),
    "grove": Terrain("🌳", "#3e6a34", _("Grove")),
    "lake": Terrain("🌊", "#2c5e7a", _("Lake")),
    "river": Terrain("💧", "#3a6f8f", _("River")),
    "stream": Terrain("💧", "#3d7186", _("Poisoned stream")),
    "meadow": Terrain("🌼", "#5f7f35", _("Meadow")),
    "field": Terrain("🌾", "#7d7432", _("Wheat field")),
    "orchard": Terrain("🍎", "#557a33", _("Orchard")),
    "cliff": Terrain("🪨", "#6d655c", _("Cliffs")),
    "hills": Terrain("🏞️", "#5f6f3c", _("Hills")),
    "mountain": Terrain("⛰️", "#5f5a54", _("Mountain")),
    "volcano": Terrain("🌋", "#6b3a2a", _("Volcano")),
    "lava": Terrain("🔥", "#7f2d1c", _("Lava fields")),
    "ash": Terrain("🌫️", "#4d4642", _("Ash plain")),
    "jungle": Terrain("🌴", "#2c6b3c", _("Jungle")),
    "lightning": Terrain("⚡", "#36553a", _("Lightning tree")),
    "rain": Terrain("🩸", "#5e2a2a", _("Blood rain")),
    "fog": Terrain("🌫️", "#55625e", _("Poison fog")),
    "monkeys": Terrain("🐒", "#4a5e2c", _("Monkey trees")),
    "jabberjays": Terrain("🐦", "#3f5f4a", _("Jabberjay grove")),
    "wave": Terrain("🌊", "#2a5878", _("Giant wave")),
    "sea": Terrain("🌊", "#1f4d6b", _("Salt water")),
    "beach": Terrain("🏖️", "#8a7a4f", _("Beach")),
    "island": Terrain("🏝️", "#5f7a45", _("Island")),
    "reef": Terrain("🪸", "#3f7a7a", _("Reef")),
    "dam": Terrain("🧱", "#5c5f63", _("Dam")),
    "ruins": Terrain("🏚️", "#5e5650", _("Ruins")),
    "ice": Terrain("🧊", "#5d7f8c", _("Frozen lake")),
    "snow": Terrain("❄️", "#6f8189", _("Snowfield")),
    "glacier": Terrain("🏔️", "#647f8d", _("Glacier")),
    "peak": Terrain("🏔️", "#6a6e73", _("Peak")),
    "cave": Terrain("🕳️", "#3a3633", _("Caves")),
    "streets": Terrain("🏙️", "#4f4f55", _("Streets")),
    "plaza": Terrain("🏛️", "#625d58", _("Plaza")),
    "tower": Terrain("🏢", "#46464e", _("Towers")),
    "tunnel": Terrain("🚇", "#33333a", _("Tunnels")),
    "park": Terrain("🌳", "#3f6338", _("Park")),
    "dunes": Terrain("🏜️", "#8a6a3a", _("Dunes")),
    "oasis": Terrain("🌴", "#4f7a55", _("Oasis")),
    "canyon": Terrain("🏜️", "#8a4a2c", _("Canyon")),
    "mesa": Terrain("🪨", "#8f5a36", _("Mesa")),
    "salt": Terrain("🧂", "#7f7868", _("Salt flats")),
    "stands": Terrain("🏟️", "#544b5e", _("Stands")),
    "swamp": Terrain("🐊", "#3f5a3a", _("Swamp")),
    "marsh": Terrain("🌿", "#4f6a42", _("Marsh")),
}


@dataclass(frozen=True)
class Theme:
    key: str
    name: str
    inner: tuple  # 6 terrains around the Cornucopia, in turning order
    outer: tuple  # 12 terrains on the edge, in turning order (neighbours stay neighbours)


THEMES = [
    Theme("lakeside-woods", _("The Lakeside Woods"),
          ("meadow", "lake", "forest", "forest", "field", "river"),
          ("forest", "forest", "forest", "lake", "lake", "river", "field", "field", "meadow", "cliff",
           "cliff", "forest")),
    Theme("clockwork-jungle", _("The Clockwork Jungle"),
          ("sea",) * 6,
          ("lightning", "jungle", "rain", "jungle", "fog", "jungle", "monkeys", "jungle", "wave", "beach",
           "jabberjays", "jungle")),
    Theme("poisoned-paradise", _("The Poisoned Paradise"),
          ("meadow", "meadow", "stream", "orchard", "meadow", "grove"),
          ("meadow", "orchard", "orchard", "grove", "grove", "stream", "mountain", "mountain", "cliff",
           "cliff", "meadow", "meadow")),
    Theme("drowned-valley", _("The Drowned Valley"),
          ("field", "river", "river", "ruins", "field", "dam"),
          ("hills", "hills", "lake", "lake", "dam", "river", "field", "forest", "forest", "cliff", "hills",
           "field")),
    Theme("frozen-wastes", _("The Frozen Wastes"),
          ("ice", "snow", "snow", "cave", "ice", "snow"),
          ("glacier", "glacier", "snow", "snow", "peak", "peak", "cave", "ice", "snow", "forest", "forest",
           "glacier")),
    Theme("fallen-capital", _("The Fallen Capital"),
          ("streets", "plaza", "streets", "ruins", "streets", "tunnel"),
          ("ruins", "ruins", "streets", "tower", "tower", "park", "streets", "ruins", "tunnel", "river",
           "streets", "park")),
    Theme("scorched-desert", _("The Scorched Desert"),
          ("dunes", "oasis", "ruins", "dunes", "canyon", "dunes"),
          ("dunes", "dunes", "mesa", "mesa", "canyon", "canyon", "oasis", "dunes", "salt", "salt", "ruins",
           "dunes")),
    Theme("volcano-isle", _("The Volcano Isle"),
          ("jungle", "ash", "lava", "jungle", "beach", "cliff"),
          ("sea", "sea", "beach", "beach", "jungle", "jungle", "volcano", "lava", "ash", "cliff", "cave",
           "sea")),
    Theme("old-stadium", _("The Old Stadium"),
          ("field", "field", "field", "field", "ruins", "tunnel"),
          ("stands", "stands", "tunnel", "stands", "stands", "ruins", "stands", "stands", "tunnel", "ruins",
           "stands", "tunnel")),
    Theme("misty-marsh", _("The Misty Marsh"),
          ("swamp", "marsh", "swamp", "island", "forest", "marsh"),
          ("swamp", "swamp", "marsh", "marsh", "fog", "forest", "forest", "river", "swamp", "ruins", "marsh",
           "fog")),
    Theme("red-canyons", _("The Red Canyons"),
          ("canyon", "mesa", "river", "canyon", "cave", "mesa"),
          ("canyon", "canyon", "mesa", "mesa", "cave", "river", "river", "canyon", "cliff", "mesa", "cave",
           "canyon")),
    Theme("archipelago", _("The Archipelago"),
          ("beach", "sea", "island", "sea", "beach", "sea"),
          ("island", "sea", "island", "reef", "sea", "island", "sea", "beach", "island", "sea", "reef",
           "island")),
]  # fmt: skip
THEMES_BY_KEY = {theme.key: theme for theme in THEMES}


def theme_of(game):
    return THEMES_BY_KEY.get(game.arena_theme, THEMES[0])


def build_map(game):
    """The map of the game's arena (always the same for the same theme and seed)."""
    theme = theme_of(game)
    return generate_map(theme.inner, theme.outer, game.arena_seed)


def next_theme(game):
    """The theme played least recently in this game's past Games (never played first, in list order)."""
    last_played = {}
    for order, key in enumerate(game.past_games.order_by("pk").values_list("arena_theme", flat=True)):
        last_played[key] = order
    return min(THEMES, key=lambda theme: (last_played.get(theme.key, -1), THEMES.index(theme)))


def choose_arena(game, theme=None):
    """Sets the arena of the next Games: the next theme of the rotation (or the one given), new layout."""
    game.arena_theme = (theme or next_theme(game)).key
    game.arena_seed = secrets.randbits(62)
    game.save(update_fields=["arena_theme", "arena_seed", "updated_at"])


def another_arena(game):
    """The host does not like this arena: a different theme from the rotation, with a new layout."""
    played = game.past_games.order_by("pk").values_list("arena_theme", flat=True)
    last_played = {key: order for order, key in enumerate(played)}
    options = [theme for theme in THEMES if theme.key != game.arena_theme]
    # The least recently played; among those never played, any.
    choice = min(options, key=lambda theme: (last_played.get(theme.key, -1), secrets.randbelow(1000)))
    choose_arena(game, choice)


def legend(arena_map):
    """Each terrain of a map once, as "emoji name", Cornucopia first."""
    seen = []
    for zone in arena_map.zones:
        if zone.terrain not in seen:
            seen.append(zone.terrain)
    return [zone_label(terrain) for terrain in seen]


def zone_label(terrain_key):
    terrain = TERRAINS.get(terrain_key)
    return f"{terrain.emoji} {terrain.name}" if terrain else ""
