from dataclasses import dataclass, field
from html.parser import HTMLParser


@dataclass
class SEOSignals:
    title: str = ""
    meta_description: str = ""
    meta_robots: str = ""
    canonical: str = ""
    h1_list: list[str] = field(default_factory=list)
    total_images: int = 0
    images_without_alt: int = 0
    og_tags: dict[str, str] = field(default_factory=dict)
    is_wordpress: bool = False
    generator: str = ""


class SEOHTMLParser(HTMLParser):
    """Parses key on-page and technical SEO signals from an HTML document."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.signals = SEOSignals()
        self._in_title = False
        self._in_h1 = False
        self._title_parts: list[str] = []
        self._h1_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}

        if tag == "title":
            self._in_title = True
            self._title_parts = []
        elif tag == "h1":
            self._in_h1 = True
            self._h1_parts = []
        elif tag == "meta":
            name = attr_map.get("name", "").strip().lower()
            prop = attr_map.get("property", "").strip().lower()
            content = attr_map.get("content", "").strip()

            if name == "description":
                self.signals.meta_description = content
            elif name == "robots":
                self.signals.meta_robots = content
            elif name == "generator":
                self.signals.generator = content
                if "wordpress" in content.lower():
                    self.signals.is_wordpress = True
            elif prop.startswith("og:"):
                self.signals.og_tags[prop] = content
        elif tag == "link":
            rel = attr_map.get("rel", "").strip().lower()
            href = attr_map.get("href", "").strip()
            if "canonical" in rel.split() and href:
                self.signals.canonical = href
            if "/wp-content/" in href or "/wp-includes/" in href:
                self.signals.is_wordpress = True
        elif tag == "script":
            src = attr_map.get("src", "")
            if "/wp-content/" in src or "/wp-includes/" in src:
                self.signals.is_wordpress = True
        elif tag == "img":
            self.signals.total_images += 1
            alt = attr_map.get("alt")
            if alt is None or not alt.strip():
                self.signals.images_without_alt += 1

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag == "title" and self._in_title:
            self._in_title = False
            self.signals.title = " ".join("".join(self._title_parts).split())
        elif tag == "h1" and self._in_h1:
            self._in_h1 = False
            text = " ".join("".join(self._h1_parts).split())
            if text:
                self.signals.h1_list.append(text)

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self._title_parts.append(data)
        if self._in_h1:
            self._h1_parts.append(data)


def parse_seo_html(html: str) -> SEOSignals:
    parser = SEOHTMLParser()
    parser.feed(html)
    parser.close()
    return parser.signals
