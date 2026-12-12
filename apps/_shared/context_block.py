"""Fitting a planner prompt block under its cap (AGENT_DOMAIN_ACCESS_SPEC decision 1).

Each domain's block has a character cap, so the prompt grows by a known amount. A block is a list of lines in
order of importance after its required head: the head is always kept, then lines are added while they fit, and
a final line says how many were left out, so the planner knows the view is partial.
"""
from __future__ import annotations


def fit_lines(lines: list[str], cap: int, *, keep: int = 1) -> str:
    """The first ``keep`` lines always, then each line that fits within ``cap`` characters, in order.

    Lines that do not fit are skipped, not cut mid-sentence; a later shorter line may still fit. Returns the block
    with a trailing newline, or "" when there are no lines.
    """
    if not lines:
        return ""
    out = list(lines[:keep])
    used = sum(len(line) + 1 for line in out)
    left_out = 0
    note_room = 40  # room for the "(N more not shown)" line
    for line in lines[keep:]:
        if used + len(line) + 1 <= cap - note_room:
            out.append(line)
            used += len(line) + 1
        else:
            left_out += 1
    if left_out:
        out.append(f"({left_out} more not shown)")
    return "\n".join(out) + "\n"


def clip(text: str, limit: int) -> str:
    """One line of at most ``limit`` characters, whitespace collapsed, ending in an ellipsis when cut."""
    flat = " ".join(str(text or "").split())
    return flat if len(flat) <= limit else flat[: max(0, limit - 1)].rstrip() + "…"
