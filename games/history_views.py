"""The hall of fame (the host's) and the shared recap of a finished Games (anyone with the link)."""

from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET

from games import history, titles
from games.models import PastGame
from games.views import with_game


@require_GET
@with_game
def hall_of_fame(request, game):
    return render(request, "games/hall.html", history.hall_of_fame(game))


@require_GET
def shared_recap(request, code):
    past = get_object_or_404(PastGame.objects.prefetch_related("tributes", "bet_scores"), share_code=code)
    results = past.tributes.values("name", "place", "kills", "cheers")
    context = {
        "past": past, "winner": past.winner, "titles": titles.titles(list(results)),
        "arena": history.arena_name(past.arena_theme),
    }  # fmt: skip
    return render(request, "games/shared_recap.html", context)
