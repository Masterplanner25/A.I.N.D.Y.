"""Which of the owner's pieces a link points at, including copies RippleTrace never stored.

A link resolves to a piece when its URL is one of the piece's stored copies. That alone missed most of the
owner's own links (2026-12-20): their series footers link each earlier piece's **LinkedIn article**, and
RippleTrace holds one LinkedIn copy out of ~200 pieces, so the 2026 Agents series read as never linking itself
(0 of 12) when 10 of its 12 pieces link the one before. Medium links to copies never stored went the same way.

So a URL that matches no stored copy gets a second chance: when it sits where the owner publishes (the same
host and path as one of their stored copies, e.g. ``www.linkedin.com/pulse``, ``medium.com/<publication>``,
``dev.to/<user>``) and its slug carries one of their titles, it is that piece. A slug is the title with the
platform's additions (an id, the author's name), so the match is by shared words once those are set aside,
and it must be clear: a slug that matches two pieces about equally resolves to neither. A place's additions are
learned from the copies stored there: the words a stored slug carries beyond its own title (LinkedIn's
``knight`` and its id), and a slug's trailing id, which is no word of any title.
"""
from __future__ import annotations

import re
from collections.abc import Iterable
from urllib.parse import urlparse

from apps.rippletrace.services.content_fetch import normalize_url

# A slug and its title must share this fraction of their words (Jaccard)...
MATCH = 0.6
# ...and beat the next-best title by this much, or the link stays unresolved.
MARGIN = 0.15
# A slug with fewer words than this is too thin to name a piece.
MIN_WORDS = 3

_STOP = frozenset("a an the of to and in on for is i my as by it at with was we you your our s t".split())


def _word_list(text: str) -> list[str]:
    """Lowercase words without apostrophes, in order: "Wasn’t" and the slug's "wasnt" are the same word."""
    folded = re.sub(r"['’]", "", (text or "").lower())
    return [w for w in re.findall(r"[a-z0-9]+", folded) if w not in _STOP]


def _words(text: str) -> frozenset[str]:
    return frozenset(_word_list(text))


def _place_and_slug(normalized: str) -> tuple[str, str] | None:
    """``("host/path-to-the-parent", "last-segment")`` of a URL, or None when it has no path to name."""
    parsed = urlparse(normalized)
    segments = [s for s in parsed.path.split("/") if s]
    if not parsed.hostname or not segments:
        return None
    return f"{parsed.hostname}/{'/'.join(segments[:-1])}", segments[-1]


class OwnPieceResolver:
    """Built once per read from the owner's pieces: ``(key, title, copy URLs)`` each."""

    def __init__(self, pieces: Iterable[tuple[str, str, Iterable[str]]]):
        self.by_url: dict[str, str] = {}
        self._titles: dict[str, frozenset[str]] = {}
        # place -> the words its slugs add to a title (learned from the stored copies there)
        self._additions: dict[str, set[str]] = {}
        for key, title, urls in pieces:
            title_words = _words(title)
            self._titles[key] = title_words
            for url in urls:
                if not url:
                    continue
                normalized = normalize_url(url)
                self.by_url[normalized] = key
                split = _place_and_slug(normalized)
                if split:
                    self._additions.setdefault(split[0], set()).update(
                        set(_word_list(split[1].replace("-", " "))) - title_words)
        self._vocabulary = frozenset().union(*self._titles.values()) if self._titles else frozenset()

    def resolve(self, url: str) -> str | None:
        """The key of the owner's piece this URL is a copy of, or None."""
        normalized = normalize_url(url)
        key = self.by_url.get(normalized)
        if key is not None:
            return key
        split = _place_and_slug(normalized)
        if split is None or split[0] not in self._additions:
            return None
        words = _word_list(split[1].replace("-", " "))
        if words and words[-1] not in self._vocabulary:
            words = words[:-1]  # the platform's id (Medium's hash, LinkedIn's suffix, DEV's code)
        slug = frozenset(words) - self._additions[split[0]]
        if len(slug) < MIN_WORDS:
            return None
        scored = sorted(((len(slug & words) / len(slug | words), key)
                         for key, words in self._titles.items() if words), reverse=True)
        if not scored or scored[0][0] < MATCH:
            return None
        if len(scored) > 1 and scored[0][0] - scored[1][0] < MARGIN:
            return None
        return scored[0][1]
