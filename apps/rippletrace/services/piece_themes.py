"""What a piece is about, from what it says — WORK_MODEL_SPEC §11.2, decision 3 (owner, 2026-12-25).

Until this a piece's themes were the tags its feed carried (DEV, Medium) or keywords from a feed summary
(Substack): labels and title words. `influence_graph`, `causal_engine`, `narrative_engine` and the strategy and
playbook engines reason from them, and on the owner's catalogue `ai` and `chatgpt` linked 67% of all pairs of
pieces, which is everything to everything (RIPPLETRACE-NO-CONTENT-1). The text has been stored since phase B.

The method is free and deterministic, like ingest's (no model: the engines cluster on these, and a model's
phrasing drifts). Over one author's stored pieces:

- words and two-word phrases, title counted three times; links, numbers, contractions and stopwords dropped;
- each scored ``count × log(pieces / pieces using it)``: frequent here, rare elsewhere;
- a term in half the author's pieces or more is how they write, not what one piece is about, and a term in one
  piece only links it to nothing; both are left out;
- a term must occur three times (a title word counts three), so a word said once in passing is not a theme;
- a word inside a phrase already chosen adds nothing.

Measured on the owner's 227 stored pieces (2026-12-25): *The Infinite Loop* → `infinite loop, action step, master
hub`; *Educational Psychology* → `educational psychology, traditional education`; pairs sharing a theme 67% → 3.5%.

The publisher's tags are not lost: they are `declared_themes`, apart. A piece without text keeps ingest's themes.
"""
from __future__ import annotations

import logging
import math
import re
from collections import Counter
from typing import Any

from sqlalchemy.orm import Session

from apps.rippletrace.drop import DropPointDB

logger = logging.getLogger(__name__)

MAX_THEMES = 6
#: Below this many stored pieces "rare elsewhere" means nothing, and the pieces keep ingest's themes.
MIN_CORPUS = 12
#: A term in this share of the author's pieces or more describes the author, not the piece.
COMMON_SHARE = 0.5
#: A term must be in at least this many pieces to link one to another.
MIN_PIECES = 2
#: Occurrences a term needs in the piece, a title word counting TITLE_WEIGHT.
MIN_COUNT = 3
TITLE_WEIGHT = 3
FROM_TEXT = "text"

_WORD = re.compile(r"[a-z][a-z0-9'\-]{2,}")
_LINK = re.compile(r"https?://\S+|www\.\S+|\S+@\S+|\S+\.(?:com|org|io|net|to|dev|ai)\b\S*", re.I)
#: Phrases do not cross a sentence, a clause or a bracket.
_BREAK = re.compile(r"[.!?;:\n()\[\]\"“”,—–]+")
_STOP = {
    "a", "able", "about", "after", "again", "all", "already", "also", "always", "an", "and", "another", "any", "are",
    "around", "as", "asked", "at", "back", "be", "because", "become", "becomes", "been", "before", "being",
    "between", "both", "but", "by", "came", "can", "come", "comes", "could", "did", "do", "does", "doing", "done",
    "down", "each", "even", "ever", "every", "few", "for", "from", "get", "gets", "give", "gives", "gave", "going",
    "got", "had", "has", "have", "having", "he", "her", "here", "him", "his", "how", "i", "if", "in", "into", "is",
    "it", "its", "just", "keep", "keeps", "kind", "less", "let", "like", "lot", "lots", "made", "make", "makes",
    "many", "may", "me", "might", "more", "most", "much", "must", "my", "need", "needed", "needs", "never", "new",
    "no", "not", "now", "of", "off", "often", "on", "one", "only", "or", "other", "our", "out", "over", "own",
    "part", "per", "put", "rather", "really", "said", "same", "say", "says", "see", "she", "should", "since", "so",
    "some", "something", "still", "such", "sure", "take", "takes", "than", "that", "the", "their", "them", "then",
    "there", "these", "they", "thing", "things", "this", "those", "though", "thought", "through", "to", "too",
    "took", "two", "under", "up", "us", "use", "used", "using", "very", "want", "wanted", "was", "way", "we",
    "well", "were", "what", "when", "where", "which", "while", "who", "why", "will", "with", "within", "without",
    "would", "yet", "you", "your",
    # what is left of a contraction whose apostrophe was lost on the way in (`wasn t`): seen on the catalogue
    "aren", "couldn", "didn", "doesn", "don", "hadn", "hasn", "haven", "isn", "shouldn", "wasn", "weren", "wouldn",
}


def _word(raw: str) -> str | None:
    word = raw.strip("'-")
    if word.endswith("'s"):
        word = word[:-2]
    if len(word) < 3 or "'" in word or word in _STOP or any(ch.isdigit() for ch in word):
        return None
    return word


def terms(title: str, text: str) -> Counter:
    """The piece's words and two-word phrases, with counts; a title occurrence counts TITLE_WEIGHT."""
    counts: Counter = Counter()
    for source, weight in ((title, TITLE_WEIGHT), (text, 1)):
        plain = _LINK.sub(" ", (source or "").replace("’", "'").lower())
        for clause in _BREAK.split(plain):
            words = [_word(m.group(0)) for m in _WORD.finditer(clause)]
            for i, word in enumerate(words):
                if not word:
                    continue
                counts[word] += weight
                if i + 1 < len(words) and words[i + 1]:
                    counts[f"{word} {words[i + 1]}"] += weight
    return counts


def pick(counts: Counter, pieces_using: Counter, corpus: int) -> list[str]:
    """The piece's themes: its terms scored against the corpus, best first, no word repeated inside a phrase."""
    scored = {
        term: count * math.log(corpus / pieces_using[term])
        for term, count in counts.items()
        if count >= MIN_COUNT and MIN_PIECES <= pieces_using[term] < COMMON_SHARE * corpus
    }
    chosen: list[str] = []
    # On a tie the phrase comes first: a phrase scoring as high as its words is what they are said in.
    for term, _score in sorted(scored.items(), key=lambda item: (-item[1], -item[0].count(" "), item[0])):
        words = term.split()
        if any(set(words) & set(other.split()) for other in chosen):
            continue
        chosen.append(term)
        if len(chosen) == MAX_THEMES:
            break
    return chosen


def themes_due(db: Session, user_id: Any) -> bool:
    """Whether a stored piece's themes did not come from its text: new text, or an ingest rewrote them."""
    return db.query(
        db.query(DropPointDB).filter(
            DropPointDB.user_id == user_id,
            DropPointDB.content_text.isnot(None),
            DropPointDB.themes_source.is_(None) | (DropPointDB.themes_source != FROM_TEXT),
        ).exists()
    ).scalar()


def refresh_themes(db: Session, user_id: Any) -> dict:
    """Derive every stored piece's themes from its text, against all of the owner's stored pieces. Commits.

    All of them, not only the due ones: a new piece changes what is rare. Only changed rows are written."""
    rows = (
        db.query(DropPointDB)
        .filter(DropPointDB.user_id == user_id, DropPointDB.content_text.isnot(None))
        .all()
    )
    if len(rows) < MIN_CORPUS:
        return {"themed": 0, "changed": 0, "reason": "too few stored pieces"}
    counts = {row.id: terms(row.title or "", row.content_text or "") for row in rows}
    pieces_using: Counter = Counter()
    for piece in counts.values():
        pieces_using.update(piece.keys())
    changed = 0
    for row in rows:
        themes = pick(counts[row.id], pieces_using, len(rows))
        if not themes:
            row.themes_source = FROM_TEXT  # nothing distinguishes it; ingest's themes stand, and it is not due again
            continue
        joined = ",".join(themes)
        if row.core_themes != joined or row.themes_source != FROM_TEXT:
            row.core_themes = joined
            row.themes_source = FROM_TEXT
            changed += 1
    db.commit()
    return {"themed": len(rows), "changed": changed}


def refresh_if_due(db: Session, user_id: Any) -> dict:
    """The archive job's hook, after each owner's batch. Never raises: themes must not stop the archive."""
    try:
        if not themes_due(db, user_id):
            return {"themed": 0, "changed": 0}
        return refresh_themes(db, user_id)
    except Exception as exc:  # pragma: no cover - defensive
        db.rollback()
        logger.warning("[piece_themes] themes not refreshed for %s: %s", user_id, exc)
        return {"themed": 0, "changed": 0, "error": str(exc)}
