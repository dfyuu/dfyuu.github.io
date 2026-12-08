import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from generator.builder import Builder
from generator.config import CONFIG


class DraftPublicationTests(unittest.TestCase):
    def test_returning_a_post_to_draft_removes_its_public_outputs(self):
        with tempfile.TemporaryDirectory() as project, patch.dict(CONFIG, posts_per_page=1):
            posts = Path(project) / "blog/posts/2026"
            posts.mkdir(parents=True)
            older = posts / "01-01-older.md"
            older.write_text("# Older post\n", encoding="utf-8")
            newer = posts / "02-03-withdrawn.md"
            content = "# Withdrawn post\n\nBody of the withdrawn post.\n"
            newer.write_text(content, encoding="utf-8")

            builder = Builder(project)
            builder.build()
            output = builder.output_folder
            index = output / "index.html"
            archive = output / "archive/index.html"
            second_page = output / "page/2/index.html"
            article_files = (
                output / "2026/2/3/withdrawn/index.html",
                output / "2026/2/3/withdrawn.md",
                output / "2026/02/03/withdrawn/index.html",
            )
            for path in article_files:
                self.assertTrue(path.is_file(), path)
            for path in (index, archive):
                self.assertIn("Withdrawn post", path.read_text(encoding="utf-8"))
            self.assertIn("Older post", second_page.read_text(encoding="utf-8"))

            newer.write_text("---\ndraft: true\n---\n" + content, encoding="utf-8")
            builder.build()

            for path in (*article_files, second_page):
                self.assertFalse(path.exists(), path)
            for path in (index, archive):
                html = path.read_text(encoding="utf-8")
                self.assertIn("Older post", html)
                self.assertNotIn("Withdrawn post", html)
                self.assertNotIn("/2026/2/3/withdrawn/", html)
            self.assertNotIn("/page/2/", index.read_text(encoding="utf-8"))


class JournalTests(unittest.TestCase):
    def test_journal_navigation_and_calendar_stay_in_english_across_pages(self):
        with tempfile.TemporaryDirectory() as project:
            blog = Path(project) / "blog"
            entries = blog / "journal/2026"
            entries.mkdir(parents=True)
            (entries / "12-09.md").write_text("# 日记\n\n今天的记录。", encoding="utf-8")
            for name in ("about", "projects"):
                (blog / f"{name}.md").write_text(f"# {name.title()}\n", encoding="utf-8")

            builder = Builder(project)
            builder.build()
            for route in ("", "about", "projects", "archive", "journal", "journal/2026-12", "journal/2026/12-09"):
                with self.subTest(route=route):
                    html = (builder.output_folder / route / "index.html").read_text(encoding="utf-8")
                    navigation = html.partition('<nav aria-label="Main navigation">')[2].partition("</nav>")[0]
                    self.assertIn('<a href="/journal/">Journal</a>', navigation)
                    if route in ("journal", "journal/2026-12"):
                        self.assertIn("<h1>Journal</h1>", html)
                        self.assertIn("December 2026", html)
                        self.assertIn('title="Monday">Mon</abbr>', html)
                        self.assertNotIn("圈出的日子里有手记", html)
                    elif route == "journal/2026/12-09":
                        self.assertIn("Back to December 2026", html)
                        self.assertIn("今天的记录。", html)

    def test_calendar_links_to_published_days_without_previewing_entries(self):
        with tempfile.TemporaryDirectory() as project:
            folder = Path(project) / "blog/journal/2024"
            folder.mkdir(parents=True)
            (folder / "01-01.md").write_text("January entry", encoding="utf-8")
            leap_day = folder / "02-29.md"
            leap_day.write_text("# February title\n\nFebruary body", encoding="utf-8")
            builder = Builder(project)
            builder.build()
            output = builder.output_folder
            journal = output / "journal"
            calendar = (journal / "index.html").read_text()
            self.assertIn('href="/journal/2024/02-29/"', calendar)
            self.assertIn('href="/journal/2024-01/"', calendar)
            self.assertIn('href="/journal/2024-02/"', (journal / "2024-01/index.html").read_text())
            day = journal / "2024/02-29/index.html"
            self.assertIn("February body", day.read_text())
            self.assertIn('href="/journal/2024-02/"', day.read_text())
            for page in (calendar, (output / "index.html").read_text(), (output / "archive/index.html").read_text()):
                self.assertNotIn("February title", page)
                self.assertNotIn("February body", page)

            leap_day.write_text("---\ndraft: true\n---\nFebruary body", encoding="utf-8")
            builder.build()
            self.assertFalse(day.exists())
            self.assertFalse((journal / "2024-02").exists())
            self.assertIn('href="/journal/2024/01-01/"', (journal / "index.html").read_text())
