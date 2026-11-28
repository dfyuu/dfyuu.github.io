"""Markdown rendering shared by articles, static pages, and summaries."""

import marko
from marko import block
from marko.ext import footnote
from marko.ext.gfm import GFM
from marko.html_renderer import HTMLRenderer
from markupsafe import Markup
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import TextLexer, get_lexer_by_name
from pygments.util import ClassNotFound

from generator.config import CONFIG


formatter = HtmlFormatter(style=CONFIG["pygments_style"])


class BlogRenderer(HTMLRenderer):
    def render_fenced_code(self, element):
        if not element.lang:
            return super().render_fenced_code(element)
        try:
            lexer = get_lexer_by_name(element.lang)
        except ClassNotFound:
            lexer = TextLexer()
        return highlight(element.children[0].children, lexer, formatter)


markdown = marko.Markdown(renderer=BlogRenderer, extensions=[GFM, footnote.make_extension()])


def render_markdown(content):
    """Keep the first top-level H1 for the page header, outside the body."""
    document = markdown.parse(content)
    title_html = None
    for index, node in enumerate(document.children):
        if isinstance(node, (block.Heading, block.SetextHeading)) and node.level == 1:
            title_html = Markup(markdown.render(node))
            document.children.pop(index)
            break
    return {
        "title": title_html.striptags() if title_html else None,
        "html_title": title_html,
        "fragment": Markup(markdown.render(document)),
    }


def render_summary(summary):
    return Markup(markdown(summary)) if summary else ""


def get_pygments_css():
    return formatter.get_style_defs(".highlight")
