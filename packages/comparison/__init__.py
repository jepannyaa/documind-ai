"""Document comparison: line-set diff between two normalized documents."""

from __future__ import annotations

from difflib import SequenceMatcher


def _norm_lines(text: str) -> list[str]:
    return [ln.strip().lower() for ln in text.splitlines() if ln.strip()]


def compare_documents(text_a: str, text_b: str, summarize_fn=None) -> dict:
    lines_a = [ln for ln in text_a.splitlines() if ln.strip()]
    lines_b = [ln for ln in text_b.splitlines() if ln.strip()]

    set_a = {ln.strip().lower() for ln in lines_a}
    set_b = {ln.strip().lower() for ln in lines_b}

    added = [ln for ln in lines_b if ln.strip().lower() not in set_a]
    removed = [ln for ln in lines_a if ln.strip().lower() not in set_b]

    modified: list[dict] = []
    used_removed: set[int] = set()
    for r in removed:
        best = None
        best_ratio = 0.0
        for i, a in enumerate(added):
            if i in used_removed:
                continue
            ratio = SequenceMatcher(None, r.lower(), a.lower()).ratio()
            if ratio > best_ratio:
                best_ratio = ratio
                best = i
        if best is not None and best_ratio >= 0.6:
            modified.append({"before": r, "after": added[best]})
            used_removed.add(best)
    added_final = [a for i, a in enumerate(added) if i not in used_removed]

    summary = None
    if summarize_fn is not None:
        summary = summarize_fn(added_final, removed, modified)
    else:
        summary = (
            f"{len(added_final)} line(s) added, {len(removed)} removed, "
            f"{len(modified)} modified."
        )
    return {"added": added_final, "removed": removed, "modified": modified, "summary": summary}
