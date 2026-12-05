"""The arena map: its shape, how it closes, and tributes moving in a way that makes sense."""

from django.core.management import call_command
from django.test import TestCase

from games.engine.arena_map import CENTRE, generate_map, plain_map
from games.engine.dice import Dice
from games.engine.rounds import play_next_round
from games.engine.state import Arena, Tribute
from games.services import load_catalogue
from games.tests.test_flow import setup_form

GAMES = 200
MOST_ZONES_IN_ONE_ROUND = 4  # a step, a march to a raid (2) and a walk to meet someone; the feast: 2


class MapShapeTests(TestCase):
    def test_nineteen_hexagons_around_the_cornucopia(self):
        arena_map = plain_map()
        self.assertEqual(len(arena_map.zones), 19)
        self.assertEqual(arena_map.zones[CENTRE].terrain, "cornucopia")
        self.assertEqual(len(arena_map.neighbours(CENTRE)), 6)
        edge_neighbours = sorted(
            {len(arena_map.neighbours(zone.id)) for zone in arena_map.zones if zone.ring == 2}
        )
        self.assertEqual(edge_neighbours, [3, 4])  # corners and sides of the big hexagon
        for zone in arena_map.zones:
            for other in arena_map.neighbours(zone.id):
                self.assertEqual(arena_map.distance(zone.id, other), 1)

    def test_the_same_seed_gives_the_same_map_and_others_differ(self):
        inner = ["lake", "forest", "forest", "meadow", "cliff", "river"]
        outer = ["forest", "forest", "lake", "lake", "meadow", "field", "field", "cliff", "cliff", "river",
                 "forest", "meadow"]  # fmt: skip
        self.assertEqual(generate_map(inner, outer, 7).terrains(), generate_map(inner, outer, 7).terrains())
        layouts = {tuple(generate_map(inner, outer, seed).terrains()) for seed in range(30)}
        self.assertGreater(len(layouts), 20)
        for seed in range(30):  # a turned or mirrored map keeps its terrains
            self.assertEqual(sorted(generate_map(inner, outer, seed).terrains()[1:7]), sorted(inner))

    def test_the_edge_closes_from_day_four_and_never_the_middle(self):
        arena_map = plain_map()
        self.assertEqual(arena_map.closed(3), set())
        self.assertEqual(len(arena_map.closed(4)), 2)
        self.assertEqual(len(arena_map.closed(6)), 6)
        self.assertEqual(arena_map.closed(30), {zone.id for zone in arena_map.zones if zone.ring == 2})


class MovementTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("load_content", verbosity=0)
        cls.catalogue = load_catalogue()

    def test_tributes_move_step_by_step_and_leave_closed_zones(self):
        for seed in range(GAMES):
            tributes = [Tribute(id=i, present=False) for i in range(24)]
            arena = Arena(self.catalogue, Dice(seed), tributes, lambda decision: 0)
            play_next_round(arena)  # the Bloodbath: everyone starts at the Cornucopia, then scatters
            self.assertTrue(all(arena.map.zones[t.zone].ring > 0 for t in arena.living()))
            while not arena.winner:
                before = {t.id: t.zone for t in arena.living()}
                play_next_round(arena)
                closed = arena.map.closed(arena.day)
                for tribute in arena.living():
                    if len(arena.living()) > 1:
                        self.assertNotIn(tribute.zone, closed, "nobody stays in a sealed-off zone")
                    moved = arena.map.distance(before[tribute.id], tribute.zone)
                    self.assertLessEqual(moved, MOST_ZONES_IN_ONE_ROUND)

    def test_story_lines_say_where_they_happen(self):
        tributes = [Tribute(id=i, present=False) for i in range(24)]
        arena = Arena(self.catalogue, Dice(3), tributes, lambda decision: 0)
        while not arena.winner:
            play_next_round(arena)
        from games.engine.places import fits

        with_a_tribute = [entry for entry in arena.log if entry.a is not None]
        for entry in with_a_tribute:  # nobody is pushed off a cliff in a wheat field
            self.assertTrue(fits(entry.line, arena.map.zones[entry.zone].terrain), entry.line)
        self.assertTrue(all(entry.zone is not None for entry in with_a_tribute))
        self.assertTrue(all(entry.zone is None for entry in arena.log if entry.style.startswith("heading")))


class MapPageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("load_content", verbosity=0)

    def setUp(self):
        from games.models import Game

        self.client.get("/")
        self.game = Game.objects.get()

    def test_setup_shows_this_year_s_arena_and_another_can_be_picked(self):
        from games.arena_themes import THEMES

        page = self.client.get("/").content.decode()
        self.assertEqual(self.game.arena_theme, THEMES[0].key)  # the rotation starts at the first theme
        self.assertIn(str(THEMES[0].name), page)
        self.assertEqual(page.count("<polygon"), 19)
        self.client.post("/roster/", setup_form(self.game, action="another-arena"))
        self.game.refresh_from_db()
        self.assertNotEqual(self.game.arena_theme, THEMES[0].key)

    def test_the_map_follows_the_game_on_every_screen(self):
        from django.test import Client

        phone = Client()
        phone.post(f"/play/{self.game.join_code}/join/", {"kind": "tribute", "position": 0, "name": "Gaël"})
        self.client.post("/roster/", setup_form(self.game, lambda position: False, action="start"))
        self.client.post("/round/next/")  # the Bloodbath, then everyone scatters
        self.game.refresh_from_db()
        host = self.client.get("/").content.decode()
        living = self.game.tributes.filter(alive=True).count()
        faces = host[host.index("data-map") :].count("<title>") - 19  # minus one title per zone
        self.assertGreaterEqual(faces, living)
        self.assertIn("· ", host)  # story lines say where they happen
        self.assertIn("data-map", Client().get(f"/tv/{self.game.join_code}/").content.decode())
        phone_page = phone.get(f"/play/{self.game.join_code}/").content.decode()
        if self.game.tributes.get(position=0).alive:  # Gaël's own tribute is circled while alive
            self.assertIn('stroke="#f26a2e"', phone_page)
        else:
            self.assertIn("💀", phone_page)
        self.assertEqual(self.game.map_positions.filter(round=1).count(), 24)

    def test_the_next_games_moves_on_to_the_next_arena(self):
        from games import services
        from games.arena_themes import THEMES

        self.client.post("/roster/", setup_form(self.game, action="start"))
        self.game.refresh_from_db()
        services.skip_to_the_end(self.game)
        self.client.post("/quit/")
        self.game.refresh_from_db()
        self.assertEqual(self.game.past_games.get().arena_theme, THEMES[0].key)
        self.assertEqual(self.game.arena_theme, THEMES[1].key)
        self.assertIn(str(THEMES[0].name), self.client.get("/hall/").content.decode())

    def test_the_recap_replays_the_map_round_by_round(self):
        from games import services

        self.client.post("/roster/", setup_form(self.game, action="start"))
        self.game.refresh_from_db()
        services.skip_to_the_end(self.game)
        self.game.refresh_from_db()
        page = self.client.get("/").content.decode()
        replay = page[page.index("data-replay") :]
        self.assertEqual(replay.count("data-frame "), self.game.round)  # one map per round

    def test_a_face_without_a_name_or_photo_shows_the_tribute_number(self):
        self.client.post("/roster/", setup_form(self.game, lambda position: False, action="start"))
        self.game.tributes.filter(position=11).update(name="")
        self.client.post("/round/next/")
        page = self.client.get("/").content.decode()
        self.assertIn(">12</span>", page)  # their card
        if self.game.tributes.get(position=11).alive:
            self.assertIn(">12</text>", page[page.index("data-map") :])  # and the map
