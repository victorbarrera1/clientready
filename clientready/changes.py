"""Turn a client's new request into a priced change order."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from clientready.engagement import Engagement
from clientready.i18n import money, t

STOPWORDS = set(
    """
    a an and are also any can could for from have into just more need needs our please should
    that the their them then they this to too want when will with would your you also
    also el la los las un una unos unas y o de del al que para por con sin sus su se es
    también tambien puede pueden quiero queremos podemos puedes favor solo este esta estos estas
    """.split()
)
WORD = re.compile(r"[\wáéíóúñü]+", re.IGNORECASE)


def _words(text: str) -> set[str]:
    out = set()
    for word in WORD.findall(text.lower()):
        if len(word) < 3 or word in STOPWORDS:
            continue
        # crude plural folding so "emails" matches "email"
        if len(word) > 4 and word.endswith("s"):
            word = word[:-1]
        out.add(word)
    return out


def _best_match(request: set[str], items: list[str]) -> tuple[float, str]:
    best = (0.0, "")
    for item in items:
        words = _words(item)
        if not words or not request:
            continue
        score = len(request & words) / min(len(request), len(words))
        if score > best[0]:
            best = (score, item)
    return best


@dataclass
class Classification:
    kind: str  # "out", "in" or "new"
    match: str


def classify(engagement: Engagement, request: str, threshold: float = 0.5, out_threshold: float = 0.3) -> Classification:
    words = _words(request)
    out_score, out_item = _best_match(words, engagement.scope.get("out_of_scope", []))
    in_score, in_item = _best_match(words, engagement.scope.get("in_scope", []))
    if out_score >= out_threshold and out_score >= in_score:
        return Classification("out", out_item)
    if in_score >= threshold:
        return Classification("in", in_item)
    return Classification("new", "")


def next_id(folder: Path) -> str:
    numbers = [0]
    if folder.exists():
        for path in folder.glob("CR-*.md"):
            match = re.match(r"CR-(\d+)", path.stem)
            if match:
                numbers.append(int(match.group(1)))
    return f"CR-{max(numbers) + 1:03d}"


def render(
    engagement: Engagement,
    request: str,
    hours: float,
    change_id: str,
    today: date | None = None,
) -> str:
    lang = engagement.language
    cur = engagement.currency
    rate = float(engagement.section("changes").get("hourly_rate", 0))
    found = classify(engagement, request)
    if found.kind == "out":
        assessment = t(lang, "cls_out", match=found.match)
    elif found.kind == "in":
        assessment = t(lang, "cls_in", match=found.match)
    else:
        assessment = t(lang, "cls_new")
    days = max(1, math.ceil(hours / 6)) if hours else 0
    out = [f"# {t(lang, 'change_title', id=change_id, project=engagement.project['name'])}", ""]
    out.append(f"**{t(lang, 'prepared_for')}:** {engagement.project['client']}  ")
    out.append(f"**{t(lang, 'date')}:** {(today or date.today()).isoformat()}  ")
    out += ["", f"## {t(lang, 'request')}", "", request.strip(), ""]
    out += [f"## {t(lang, 'assessment')}", "", assessment, ""]
    out += [f"## {t(lang, 'estimate')}", ""]
    out += [f"| {t(lang, 'hours')} | {t(lang, 'rate')} | {t(lang, 'price')} |", "|---|---|---|"]
    out.append(f"| {hours:g} | {money(rate, cur)} | **{money(rate * hours, cur)}** |")
    out.append("")
    if days:
        out += [f"## {t(lang, 'impact')}", "", t(lang, "impact_text", days=days), ""]
    out += [f"## {t(lang, 'decision')}", ""]
    out.append(f"- [ ] {t(lang, 'approve')}")
    out.append(f"- [ ] {t(lang, 'decline')}")
    out.append("")
    out.append(f"{t(lang, 'signoff_client')}: ______________________ ({t(lang, 'signature_line')})")
    out.append("")
    return "\n".join(out)
