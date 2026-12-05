"""Where the tributes go. Everyone starts at the Cornucopia, scatters after the Bloodbath, then
walks one zone at a time (often less at night). Allies travel together, following their leader.
Tributes only meet someone in their own zone or the next one over (encounters.meet_someone),
so the map always makes sense: nobody is at the top and the bottom of the arena on the same day.
"""

from .arena_map import CENTRE
from .state import HIDDEN, alliance_leader, has_tag, holds_grudge, same_alliance

STAYS_PUT = {"day": 0.25, "night": 0.6}  # chance a group does not move this round
GUARD_STAYS_PUT = 0.6  # a tribute guarding their camp moves less by day
GOES_AFTER_ENEMY = 0.35  # chance a tribute with a grudge walks toward the nearest enemy
FLEES_TO_THE_EDGE = 0.6  # after the Bloodbath, those who did not flee: edge or near the Cornucopia


def gather_at_cornucopia(arena):
    for tribute in arena.tributes:
        tribute.zone = CENTRE


def scatter(arena):
    """After the Bloodbath: those who fled reach the edge, the others spread around. Allies stay together."""
    dice, arena_map = arena.dice, arena.map
    inner = [zone.id for zone in arena_map.zones if zone.ring == 1]
    edge = [zone.id for zone in arena_map.zones if zone.ring == 2]
    for group in groups(arena):
        leader = group[0]
        far = has_tag(leader, HIDDEN) or dice.chance(FLEES_TO_THE_EDGE)
        destination = dice.pick(edge if far else inner)
        for tribute in group:
            tribute.zone = destination


def groups(arena):
    """The living tributes, alliance by alliance (leader first), then everyone on their own."""
    alliances = {}
    for tribute in arena.living():
        alliances.setdefault(tribute.alliance or -1 - tribute.id, []).append(tribute)
    found = []
    for key in sorted(alliances):
        members = alliances[key]
        if key > 0:
            leader = alliance_leader(arena, key)
            members = [leader, *[t for t in members if t is not leader]]
        found.append(members)
    return arena.dice.shuffle(found)


def move_everyone(arena, is_night):
    closed = arena.map.closed(arena.day)
    for group in groups(arena):
        destination = next_zone(arena, group[0], closed, is_night)
        for tribute in group:
            tribute.zone = destination


def next_zone(arena, tribute, closed, is_night):
    """One step for a tribute (and their allies): stay, or move to an open neighbouring zone."""
    dice, arena_map = arena.dice, arena.map
    here = tribute.zone
    options = [zone for zone in arena_map.neighbours(here) if zone not in closed]
    if here in closed:  # driven out: always toward the Cornucopia
        inward = min(arena_map.zones[zone].ring for zone in options)
        return dice.pick([zone for zone in options if arena_map.zones[zone].ring == inward])

    stays = STAYS_PUT["night" if is_night else "day"]
    if tribute.goal == "guard" and not is_night:
        stays = GUARD_STAYS_PUT
    if dice.chance(stays):
        return here

    enemies = [other for other in arena.living() if holds_grudge(tribute, other)]
    if enemies and dice.chance(GOES_AFTER_ENEMY):
        target = min(enemies, key=lambda other: arena_map.distance(here, other.zone)).zone
        return min(options, key=lambda zone: (arena_map.distance(zone, target), dice.random()))

    def strangers_in(zone):
        return sum(1 for other in arena.living() if other.zone == zone and not same_alliance(tribute, other))

    if tribute.goal == "hunt":  # where the others are
        return max(options, key=lambda zone: (strangers_in(zone), dice.random()))
    if tribute.goal == "hide":  # away from everyone, toward the edge
        return min(options, key=lambda zone: (strangers_in(zone), -arena_map.zones[zone].ring, dice.random()))
    return dice.pick(options)


def bring_together(arena, mover, other):
    """mover walks over to other (to fight, to talk...)."""
    mover.zone = other.zone


def nearby(arena, tribute, others, look_further):
    """The tributes among others in the same zone, plus those in a neighbouring zone if look_further
    or if nobody is in the same zone."""
    arena_map = arena.map
    found = [other for other in others if other.zone == tribute.zone]
    if look_further or not found:
        around = set(arena_map.neighbours(tribute.zone))
        found += [other for other in others if other.zone in around]
    return found


def closing_story(arena):
    """At dawn, the Gamemakers seal off the zones that close today. Those inside must leave."""
    newly_closed = sorted(arena.map.closed(arena.day) - arena.map.closed(arena.day - 1))
    for zone in newly_closed:
        inside = [tribute for tribute in arena.living() if tribute.zone == zone]
        if inside:
            arena.add_to_story("arena", arena.line("map.closes"), names=inside, zone=zone)
        else:
            arena.add_to_story("arena", arena.line("map.closes_empty"), zone=zone)
