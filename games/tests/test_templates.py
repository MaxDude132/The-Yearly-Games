"""Template mistakes that tests of the pages would not catch."""

from pathlib import Path

from django.test import SimpleTestCase

TEMPLATES = Path(__file__).resolve().parent.parent / "templates"


class TemplateTests(SimpleTestCase):
    def test_comments_stay_on_one_line(self):
        # Django's {# #} comments only work on one line: a longer one is shown on the page.
        for template in TEMPLATES.rglob("*.html"):
            for number, line in enumerate(template.read_text().splitlines(), start=1):
                if "{#" in line:
                    self.assertIn("#}", line, f"{template.name}:{number}: use {{% comment %}} or one line")
