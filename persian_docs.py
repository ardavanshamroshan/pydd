"""MkDocs hooks for localized article text and document direction."""
from html.parser import HTMLParser
import re

LATIN = re.compile(
    r"/?[a-z][a-z0-9_]*(?:(?:[.:/#@+_-]| +[/+&] +| +)[a-z0-9_]+"
    r"|\([a-z0-9_]+\)| *(?:&gt;|&lt;|[<>!=])=? *v?\d+(?:\.\d+)*)*", re.I
)
PROTECTED = {"code", "pre", "kbd", "samp", "bdi", "script", "style", "svg"}


class Article(HTMLParser):
    """Edit text offsets only, keeping raw markup, entities and code intact."""

    def __init__(self, html):
        super().__init__(convert_charrefs=False)
        self.starts = [0] + [m.end() for m in re.finditer("\n", html)]
        self.edits = []
        self.protected = 0
        self.blocks = []

    def source_offset(self):
        line, col = self.getpos()
        return self.starts[line - 1] + col

    def handle_starttag(self, tag, attrs):
        if tag in PROTECTED:
            self.protected += 1
        if not self.protected and tag in {"p", "td", "th", "table"}:
            self.blocks.append((tag, self.source_offset(), self.get_starttag_text(), dict(attrs), []))

    def handle_endtag(self, tag):
        if tag in PROTECTED:
            self.protected -= 1
        if not self.blocks or self.blocks[-1][0] != tag:
            return
        _, start, raw, attrs, texts = self.blocks.pop()
        value = "".join(texts)
        if "dir" in attrs or re.search(r"[\u0600-\u06ff]", value) or not re.search("[a-z]", value, re.I):
            return
        language = '' if "lang" in attrs else ' lang="en"'
        self.edits.append((start, start + len(raw), raw[:-1] + ' dir="ltr"' + language + '>'))

    def handle_data(self, text):
        for block in self.blocks:
            block[-1].append(text)
        if not self.protected and LATIN.search(text):
            start = self.source_offset()
            self.edits.append((start, start + len(text), LATIN.sub(r'<bdi dir="ltr">\g<0></bdi>', text)))


def on_page_content(html, *, config, **kwargs):
    if config.theme["language"] != "fa":
        return html
    parser = Article(html)
    parser.feed(html)
    parser.close()
    parts, offset = [], 0
    for start, end, text in sorted(parser.edits):
        parts.extend((html[offset:start], text))
        offset = end
    return "".join(parts) + html[offset:]


def on_post_page(output, **kwargs):
    for lang, direction in (("fa", "rtl"), ("en", "ltr")):
        tag = f'<html lang="{lang}" class='
        output = output.replace(tag, f'<html lang="{lang}" dir="{direction}" class=', 1)
    return output


def on_post_template(output, *, template_name, **kwargs):
    # Material renders the 404 page outside the regular page pipeline.
    return on_post_page(output) if template_name == "404.html" else output
