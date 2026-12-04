"""The crowd (crowd.py): predictions, cheers and emoji reactions from phones, and the recap's titles."""

from django.core.management import call_command
from django.test import Client, TestCase

from games import crowd, services, undo, views
from games.engine.dice import Dice
from games.models import Cheer, Game, PastGame, Prediction
from games.tests.test_flow import setup_form
from games.titles import titles


class CrowdTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("load_content", verbosity=0)

    def setUp(self):
        self.client.get("/")  # the host's screen: makes the game and its join code
        self.game = Game.objects.get()
        self.code = self.game.join_code

    def phone(self, kind="tribute", position=0, name="Gaël"):
        phone = Client()
        phone.post(f"/play/{self.code}/join/", {"kind": kind, "position": position, "name": name})
        return phone

    def start(self):
        self.client.post("/roster/", setup_form(self.game, lambda position: position < 2, action="start"))
        self.game.refresh_from_db()

    def finish(self):
        services.skip_to_the_end(self.game)
        self.game.refresh_from_db()

    # ---------- predictions ----------

    def test_predictions_are_locked_at_the_gong_and_scored_at_the_end(self):
        phone = self.phone(name="Gaël")
        self.assertIn("data-prediction", phone.get(f"/play/{self.code}/").content.decode())  # during setup
        phone.post(f"/play/{self.code}/predict/", {"winner": "5", "first_to_fall": "7"})
        self.start()
        services.start_round(self.game)  # the gong
        self.game.refresh_from_db()
        self.assertNotIn("data-prediction", phone.get(f"/play/{self.code}/").content.decode())
        phone.post(f"/play/{self.code}/predict/", {"winner": "1"})  # too late: ignored
        prediction = Prediction.objects.get()
        self.assertEqual((prediction.winner.position, prediction.first_to_fall.position), (5, 7))

        self.finish()
        prediction.refresh_from_db()
        expected = (5 if self.game.winner.position == 5 else 0) + (
            3 if prediction.first_to_fall_id == self.first_to_fall_pk() else 0
        )
        self.assertEqual(prediction.points, expected)
        recap = self.client.get("/").content.decode()
        self.assertIn("data-predictions", recap)
        self.assertIn(f"Gaël: {expected} points", recap)  # counted with the bets

    def first_to_fall_pk(self):
        arena = services.load_arena(self.game, services.load_catalogue(), Dice(), views._no_answers)
        first = crowd.first_to_fall(arena)
        return self.game.tributes.get(position=first).pk if first is not None else None

    # ---------- cheers ----------

    def test_cheers_make_a_crowd_favourite_and_a_title(self):
        gael = self.phone(name="Gaël")
        alex = self.phone(position=1, name="Alex")
        self.start()
        self.assertIn("data-cheer", gael.get(f"/play/{self.code}/").content.decode())
        gael.post(f"/play/{self.code}/cheer/", {"tribute": "3"})
        gael.post(f"/play/{self.code}/cheer/", {"tribute": "4"})  # changes the cheer: one per round
        alex.post(f"/play/{self.code}/cheer/", {"tribute": "4"})
        self.assertEqual(Cheer.objects.count(), 2)
        favourite_name = self.game.tributes.get(position=4).name or "Tribute 5"
        self.assertIn(f"❤️ {favourite_name} (2)", self.client.get("/").content.decode())
        self.assertIn(f"❤️ {favourite_name} (2)", Client().get(f"/tv/{self.code}/").content.decode())

        self.finish()
        recap = self.client.get("/").content.decode()
        self.assertIn("Crowd favourite", recap[recap.index("data-titles") :])
        self.assertEqual(PastGame.objects.get().tributes.get(cheers=2).name, favourite_name)

    def test_undo_takes_back_cheers_after_the_undone_round_and_the_prediction_points(self):
        phone = self.phone(name="Gaël")
        phone.post(f"/play/{self.code}/predict/", {"winner": "5"})
        self.start()
        self.finish()
        self.assertIsNotNone(Prediction.objects.get().points)
        seat = self.game.tributes.get(position=0)
        Cheer.objects.create(
            game=self.game, round=self.game.round, tribute=self.game.winner, bettor=seat
        )  # after it
        undo.undo(self.game)
        self.assertIsNone(Prediction.objects.get().points)
        self.assertFalse(Cheer.objects.exists())

    # ---------- reactions ----------

    def test_reactions_reach_the_tv_without_reloading_anyone(self):
        phone = self.phone(name="Gaël")
        self.start()
        version = Game.objects.get().version
        tv = Client()
        page = tv.get(f"/tv/{self.code}/").content.decode()
        self.assertIn("data-reaction-feed", page)
        phone.post(f"/play/{self.code}/react/", {"emoji": "🔥"})
        phone.post(f"/play/{self.code}/react/", {"emoji": "😂"})  # too soon after the first: dropped
        Client().post(f"/play/{self.code}/react/", {"emoji": "🔥"})  # no seat: dropped
        reactions = tv.get(f"/tv/{self.code}/reactions/?after=0").json()["reactions"]
        self.assertEqual([(r["emoji"], r["name"]) for r in reactions], [("🔥", "Gaël")])
        self.assertEqual(
            tv.get(f"/tv/{self.code}/reactions/?after={reactions[0]['id']}").json()["reactions"], []
        )
        self.assertEqual(Game.objects.get().version, version)

    def test_only_the_offered_emoji_are_sent(self):
        crowd.react(self.game, "Gaël", "🍕")
        self.assertFalse(self.game.reactions.exists())


class TitleTests(TestCase):
    def test_titles(self):
        results = [
            {"name": "Winner", "place": 1, "kills": 4, "cheers": 1},
            {"name": "Second", "place": 2, "kills": 2, "cheers": 0},
            {"name": "Third", "place": 3, "kills": 0, "cheers": 0},
            {"name": "Swinger", "place": 4, "kills": 3, "cheers": 5},
            {"name": "Last", "place": 5, "kills": 0, "cheers": 0},
        ]
        found = {title["title"]: title["name"] for title in titles(results)}
        self.assertEqual(
            found,
            {
                "So close": "Second",
                "First to fall": "Last",
                "Pacifist": "Third",
                "Went down swinging": "Swinger",
                "Crowd favourite": "Swinger",
            },
        )

    def test_no_titles_for_tiny_games(self):
        self.assertEqual(titles([{"name": "A", "place": 1, "kills": 1, "cheers": 0}]), [])
