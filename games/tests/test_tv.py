"""The TV screen: big story for the room, nothing to press."""

from django.core.management import call_command
from django.test import Client, TestCase

from games import services
from games.models import Game
from games.tests.test_flow import setup_form


class TvTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("load_content", verbosity=0)

    def setUp(self):
        self.client.get("/")  # the host's setup page makes the join code
        self.game = Game.objects.get()
        self.tv = Client()  # another device: no session
        self.url = f"/tv/{self.game.join_code}/"

    def test_before_the_gong_the_tv_shows_the_qr_code(self):
        self.assertIn("/tv/", self.client.get("/").content.decode())  # the host's link to it
        page = self.tv.get(self.url).content.decode()
        self.assertIn("<svg", page)
        self.assertIn(f"/play/{self.game.join_code}/", page)

    def test_the_tv_follows_the_story_and_shows_whose_turn_it_is(self):
        self.client.post("/roster/", setup_form(self.game, lambda position: position == 0, action="start"))
        self.client.post("/round/next/")  # the Bloodbath asks tribute 1
        self.game.refresh_from_db()
        page = self.tv.get(self.url).content.decode()
        self.assertIn("Name 1 decides", page)
        self.assertNotIn("<form", page)  # nothing to press
        while services.waiting_decision(self.game) is not None:  # answer until the Bloodbath ends
            services.answer_decision(self.game, services.current_answers(self.game).count(), 0)
        page = self.tv.get(self.url + "?new=1").content.decode()
        if self.game.tributes.filter(alive=False).exists():  # a Bloodbath without deaths is rare, but happens
            self.assertIn("data-fallen", page)
        self.assertNotIn("decides", page)

    def test_a_wrong_code_is_not_found(self):
        self.assertEqual(self.tv.get("/tv/nope/").status_code, 404)

    def test_the_final_two_face_off_after_a_countdown(self):
        self.client.post("/roster/", setup_form(self.game, lambda position: False, action="start"))
        self.game.refresh_from_db()
        while self.game.tributes.filter(alive=True).count() > 2 and not self.game.winner_id:
            services.start_round(self.game)
            self.game.refresh_from_db()
        page = self.tv.get(self.url + "?new=1").content.decode()
        if self.game.winner_id:  # rarely, the last three fall to two and one in the same round
            self.assertNotIn("data-duel", page)
            return
        duel = page[page.index("data-duel") : page.index("</section>")]
        for tribute in self.game.tributes.filter(alive=True):
            self.assertIn(tribute.name or f"Tribute {tribute.position + 1}", duel)
        self.assertIn("data-suspense", page)
        self.assertNotIn("data-duel", self.client.get("/").content.decode())  # the TV only

    def test_menu_music_during_setup_and_the_games_music_during_the_games(self):
        self.assertIn("music/menu.mp3", self.client.get("/").content.decode())
        self.assertIn("music/menu.mp3", self.tv.get(self.url).content.decode())
        phone = Client()
        self.assertNotIn(
            "data-music=", phone.get(f"/play/{self.game.join_code}/").content.decode()
        )  # phones stay quiet
        self.client.post("/roster/", setup_form(self.game, action="start"))
        self.assertIn("music/games.mp3", self.client.get("/").content.decode())
        self.assertIn("music/games.mp3", self.tv.get(self.url).content.decode())
