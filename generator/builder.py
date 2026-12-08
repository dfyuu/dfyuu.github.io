"""Generate the site from the Markdown pages and posts in blog/."""

import calendar
import re
import shutil
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote

import yaml
from jinja2 import Environment, FileSystemLoader

from generator.config import CONFIG
from generator.markup import get_pygments_css, render_markdown, render_summary
from generator.pagination import paginate


@dataclass
class Entry:
    """A published page and its path relative to the site root."""

    path: Path
    markdown: str
    title: str
    body: str
    summary: str
    pub_date: date | None

    @property
    def url(self):
        return f"/{quote(self.path.as_posix())}/"


def split_front_matter(text):
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return {}, text
    for end in range(1, len(lines)):
        if lines[end].strip() == "---":
            metadata = yaml.safe_load("".join(lines[1:end]))
            if metadata is None:
                metadata = {}
            if not isinstance(metadata, dict):
                raise ValueError("Expected a mapping in the YAML front matter")
            return metadata, "".join(lines[end + 1 :])
    raise ValueError("Missing closing --- in the YAML front matter")


def read_entry(source, relative_path):
    metadata, markdown = split_front_matter(source.read_text(encoding="utf-8"))
    draft = metadata.get("draft", False)
    if not isinstance(draft, bool):
        raise ValueError("Use draft: true or draft: false")
    if draft:
        return None

    path = relative_path.with_suffix("")
    pub_date = None
    collection = path.parts[0]
    if collection == "journal":
        match = re.fullmatch(r"journal/(\d{4})/(\d{2})-(\d{2})", path.as_posix())
        if not match:
            raise ValueError("Expected journal/YYYY/MM-DD.md")
        pub_date = date.fromisoformat("-".join(match.groups()))
    elif collection in {"posts", "tils"}:
        match = re.fullmatch(r"(?:posts|tils)/(\d{4})/(\d\d)-(\d\d)-([^/]+)", path.as_posix())
        if not match:
            raise ValueError(f"Expected {collection}/YYYY/MM-DD-slug.md")
        year, month, day, slug = match.groups()
        if slug in {".", ".."}:
            raise ValueError("Expected a non-empty post slug")
        pub_date = date.fromisoformat(f"{year}-{month}-{day}")
        if collection == "posts":
            path = Path(year, str(pub_date.month), str(pub_date.day), slug)

    rendered = render_markdown(markdown)
    return Entry(
        path=path,
        markdown=markdown,
        title=rendered["title"] or (pub_date.isoformat() if collection == "journal" else "Untitled"),
        body=rendered["fragment"],
        summary=render_summary(metadata.get("summary")),
        pub_date=pub_date,
    )


class Builder:
    def __init__(self, project_folder=None):
        self.project_folder = Path(project_folder or Path.cwd()).resolve()
        self.content_folder = self.project_folder / "blog"
        self.output_folder = self.content_folder / "_build"
        self.templates = Environment(
            loader=FileSystemLoader(Path(__file__).parent / "templates"),
            autoescape=True,
            keep_trailing_newline=True,
        )
        self.templates.globals["site_title"] = CONFIG["site_title"]
        self.templates.globals["tils_enabled"] = CONFIG["tils_enabled"]

    def scan_content(self):
        if not self.content_folder.is_dir():
            raise FileNotFoundError(self.content_folder)
        posts, pages, tils, journal = [], [], [], []
        for source in sorted(self.content_folder.rglob("*.md")):
            relative = source.relative_to(self.content_folder)
            if relative.parts[0] == "tils" and not CONFIG["tils_enabled"]:
                continue
            if not source.is_file() or relative.parts[0] == "static" or any(
                part.startswith((".", "_")) for part in relative.parts
            ):
                continue
            try:
                entry = read_entry(source, relative)
            except (ValueError, yaml.YAMLError) as exc:
                raise ValueError(f"{source}: {exc}") from exc
            if entry is None:
                continue
            if relative.parts[0] == "tils":
                tils.append(entry)
            elif relative.parts[0] == "journal":
                journal.append(entry)
            elif entry.pub_date:
                posts.append(entry)
            else:
                pages.append(entry)
        posts.sort(key=lambda post: post.pub_date, reverse=True)
        tils.sort(key=lambda entry: entry.pub_date, reverse=True)
        return posts, pages, tils, journal

    def render(self, template, target, **context):
        target.parent.mkdir(parents=True, exist_ok=True)
        html = self.templates.get_template(template).render(context)
        with target.open("x", encoding="utf-8") as file:
            file.write(html)

    def build_entry(self, entry, destination):
        directory = destination / entry.path
        self.render("content_display.html", directory / "index.html", entry=entry)
        # Article URLs also have a plain Markdown version.
        markdown_path = directory.parent / (directory.name + ".md")
        markdown_path.write_text(entry.markdown, encoding="utf-8")
        if entry.path == Path("404"):
            self.render("content_display.html", destination / "404.html", entry=entry)
        if entry.pub_date:
            padded = entry.pub_date.strftime("%Y/%m/%d")
            redirect = Path(padded, entry.path.name)
            if redirect != entry.path:
                self.render("redirect.html", destination / redirect / "index.html", url=entry.url)

    def build_indexes(self, posts, destination):
        for page in paginate(posts, CONFIG["posts_per_page"]):
            self.render("blog/index.html", destination / page.path / "index.html", page=page)
        self.render("blog/archive.html", destination / "archive/index.html", posts=posts)

    def build_journal(self, entries, destination):
        root = destination / "journal"
        months = {}
        for entry in entries:
            month = entry.pub_date.replace(day=1)
            months.setdefault(month, {})[entry.pub_date.day] = entry
            self.render(
                "journal/day.html", destination / entry.path / "index.html", entry=entry, month=month
            )

        ordered = sorted(months) or [date.today().replace(day=1)]
        for index, month in enumerate(ordered):
            context = dict(
                month=month,
                weeks=calendar.Calendar().monthdayscalendar(month.year, month.month),
                days=months.get(month, {}),
                previous=ordered[index - 1] if index else None,
                following=ordered[index + 1] if index + 1 < len(ordered) else None,
            )
            self.render("journal/month.html", root / month.strftime("%Y-%m") / "index.html", **context)
            if month == ordered[-1]:
                self.render("journal/month.html", root / "index.html", **context)

    def copy_static(self, destination):
        favicon = self.content_folder / "favicon.ico"
        if favicon.is_file():
            shutil.copyfile(favicon, destination / favicon.name)
        static = self.content_folder / "static"
        for source in static.rglob("*"):
            relative = source.relative_to(static)
            if source.is_file() and not any(p.startswith(".") for p in relative.parts):
                target = destination / "static" / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
        css = destination / "static/_pygments.css"
        css.parent.mkdir(parents=True, exist_ok=True)
        css.write_text(get_pygments_css(), encoding="utf-8")

    def build(self):
        posts, pages, tils, journal = self.scan_content()
        # Render into a fresh tree. Unpublishing a post removes its HTML, Markdown
        # and redirects together, even when that post was on a later index page.
        with TemporaryDirectory(dir=self.content_folder, prefix=".build-") as temporary:
            staging = Path(temporary) / "site"
            for entry in posts + pages:
                self.build_entry(entry, staging)
            self.build_indexes(posts, staging)
            if CONFIG["tils_enabled"]:
                self.render("tils.html", staging / "tils/index.html", entries=tils)
            self.build_journal(journal, staging)
            self.copy_static(staging)

            previous = Path(temporary) / "previous"
            if self.output_folder.exists():
                self.output_folder.rename(previous)
            try:
                staging.rename(self.output_folder)
            except OSError:
                if previous.exists() and not self.output_folder.exists():
                    previous.rename(self.output_folder)
                raise


if __name__ == "__main__":
    Builder().build()
