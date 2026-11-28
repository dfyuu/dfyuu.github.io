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
