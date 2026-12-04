"""The crowd: predictions before the gong, cheers for the crowd favourite and emoji reactions,
all from the players' phones. None of it changes the Games: only the recap, the hall of fame
and the TV. A player is a seat, as in players.py: (kind, row)."""

from datetime import timedelta

from django.db.models import Count
from django.utils import timezone

from games.models import Cheer, Game, Prediction, Reaction
from games.players import VICTOR

PREDICTED_WINNER_POINTS = 5
PREDICTED_FIRST_TO_FALL_POINTS = 3
REACTIONS = ["😱", "😂", "🔥", "💀", "❤️", "👏"]
REACTION_LIFETIME = timedelta(minutes=2)  # the TV only shows new ones


def _player(kind, row):
    """The fields that say whose choice it is."""
    return {"victor": row} if kind == VICTOR else {"bettor": row}


# ---------- predictions ----------


def can_predict(game):
    """Until the gong: during setup, and after Start until the first round is played."""
    return game.round == 0 and game.round_seed is None


def my_prediction(game, kind, row):
    return Prediction.objects.filter(game=game, **_player(kind, row)).first()


def predict(game, kind, row, winner_position, first_to_fall_position):
    """Saves (or changes) a player's prediction. Positions may be None: no guess."""
    if not can_predict(game):
        return
    tributes = {tribute.position: tribute for tribute in game.tributes.all()}
    Prediction.objects.update_or_create(
        game=game,
        **_player(kind, row),
        defaults={
            "winner": tributes.get(winner_position),
            "first_to_fall": tributes.get(first_to_fall_position),
        },
    )


def first_to_fall(arena):
    """The id of the first tribute in a cannon line, or None."""
    return next((tribute for entry in arena.log if entry.style == "cannon" for tribute in entry.names), None)


def score_predictions(game, arena, rows):
    """When the Games ends: 5 points for the victor, 3 for the first to fall."""
    first = first_to_fall(arena)
    predictions = list(Prediction.objects.filter(game=game))
    for prediction in predictions:
        prediction.points = 0
        if prediction.winner_id == rows[arena.winner.id].pk:
            prediction.points += PREDICTED_WINNER_POINTS
        if first is not None and prediction.first_to_fall_id == rows[first].pk:
            prediction.points += PREDICTED_FIRST_TO_FALL_POINTS
    Prediction.objects.bulk_update(predictions, ["points"])


def scored_predictions(game):
    """The predictions of a finished Games, best first."""
    return (
        Prediction.objects.filter(game=game)
        .exclude(points=None)
        .select_related("bettor", "victor", "winner", "first_to_fall")
        .order_by("-points", "pk")
    )


# ---------- cheers: the crowd favourite ----------


def can_cheer(game, row):
    return game.status == Game.Status.PLAYING and not game.winner_id and row.present


def my_cheer(game, kind, row):
    """The tribute this player cheers for since the last round, or None."""
    cheer = Cheer.objects.filter(game=game, round=game.round, **_player(kind, row)).first()
    return cheer.tribute if cheer else None


def cheer(game, kind, row, tribute_position):
    """One cheer per player per round, for a living tribute. tribute_position None: take it back."""
    if not can_cheer(game, row):
        return
    tribute = game.tributes.filter(position=tribute_position, alive=True).first()
    Cheer.objects.filter(game=game, round=game.round, **_player(kind, row)).delete()
    if tribute:
        Cheer.objects.create(game=game, round=game.round, tribute=tribute, **_player(kind, row))


def cheer_counts(game):
    """{tribute pk: cheers} over the whole Games."""
    counts = Cheer.objects.filter(game=game).values("tribute").annotate(n=Count("pk"))
    return {count["tribute"]: count["n"] for count in counts}


def favourite(game):
    """(tribute row, cheers) for the living tribute with the most cheers, or None."""
    counts = cheer_counts(game)
    living = [row for row in game.tributes.filter(alive=True) if counts.get(row.pk)]
    if not living:
        return None
    best = max(living, key=lambda row: (counts[row.pk], -row.position))
    return best, counts[best.pk]


# ---------- reactions ----------


def react(game, name, emoji):
    """Sends an emoji to the TV. Old reactions are swept away."""
    if emoji not in REACTIONS:
        return
    game.reactions.filter(created__lt=timezone.now() - REACTION_LIFETIME).delete()
    Reaction.objects.create(game=game, emoji=emoji, name=name)


def reactions_after(game, after):
    """The reactions the TV has not shown yet."""
    return list(game.reactions.filter(pk__gt=after).values("id", "emoji", "name"))


def last_reaction_id(game):
    last = game.reactions.order_by("pk").last()
    return last.pk if last else 0
