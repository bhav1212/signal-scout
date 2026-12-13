import re
from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta
from urllib.parse import urlsplit

from markdown_it import MarkdownIt


@dataclass(frozen=True)
class Item:
    title: str
    url: str
    published: date
    source: str
    doi: str = ""


def tokens(text):
    return re.findall(r"[^\W_]+", text.casefold())


def safe_title(text):
    return re.sub(r"([\\`*_[\]()<>#!|])", r"\\\1", " ".join(text.split()))


def brief(cfg, items, end):
    first = end - timedelta(days=6)
    previous = first - timedelta(days=7)
    buckets = [[], []]
    retrieved = [Counter(), Counter()]
    kept = [Counter(), Counter()]
    titles = set()
    dois = set()
    for item in sorted(items, key=lambda x: (x.published, x.source, x.url)):
        if not previous <= item.published <= end:
            continue
        url = urlsplit(item.url)
        if (
            url.scheme not in {"https", "http"}
            or not url.netloc
            or any(c in item.url for c in "<>()\r\n ")
        ):
            continue
        name = " ".join(tokens(item.title))
        doi = item.doi.lower().removeprefix("https://doi.org/").strip()
        if not name:
            continue
        week = int(item.published >= first)
        retrieved[week][item.source] += 1
        if name in titles or (doi and doi in dois):
            continue
        titles.add(name)
        if doi:
            dois.add(doi)
        kept[week][item.source] += 1
        buckets[week].append(item)
    counts = []
    terms = []
    stop = set(tokens(cfg["query"])) | set(
        "for with from toward using study system analysis based research through between effects using within that this".split()
    )
    for group in buckets:
        groups = Counter()
        words = Counter()
        for item in group:
            title = " " + " ".join(tokens(item.title)) + " "
            scored = [
                (sum((" " + " ".join(tokens(k)) + " ") in title for k in keys), label)
                for label, keys in cfg["clusters"].items()
            ]
            best, label = max(scored)
            groups[label if best else "Other"] += 1
            words.update(
                {t for t in tokens(item.title) if len(t) > 3 and t not in stop}
            )
        counts.append(groups)
        terms.append(words)
    before, now = counts
    old, new = terms
    changes = sorted(
        (
            (now[k] - before[k], k, before[k], now[k])
            for k in before.keys() | now.keys()
        ),
        key=lambda x: (-x[0], x[1]),
    )
    emerging = sorted(
        ((new[k] - old[k], k) for k in new if new[k] > old[k]),
        key=lambda x: (-x[0], x[1]),
    )
    weak = [k for k in sorted(new) if old[k] == 0 and 1 <= new[k] <= 2]
    lines = [
        f"# {safe_title(cfg['topic'])}: weekly field notes",
        f"{first} to {end} (inclusive). Compared with {previous} to {first - timedelta(days=1)}.",
        f"{len(buckets[1])} current and {len(buckets[0])} previous unique records. Counts describe the items retrieved, not the whole field.",
        "## Provider coverage",
        "Valid records before and after deduplication across both weeks. The earliest copy gets credit.",
        "\n".join(
            f"- {safe_title(source)}: previous {retrieved[0][source]} to {kept[0][source]}, "
            f"current {retrieved[1][source]} to {kept[1][source]}"
            for source in sorted(retrieved[0].keys() | retrieved[1].keys())
        )
        or "No valid records retrieved.",
        "## Subtopic changes",
        "\n".join(
            f"- {safe_title(k)}: {b} to {n} ({delta:+d})" for delta, k, b, n in changes
        )
        or "No records in either window.",
        "## Emerging terms",
        ", ".join(f"{safe_title(k)} (+{n})" for n, k in emerging[:8])
        or "No growing terms.",
        "## Weak signals",
        ", ".join(map(safe_title, weak[:8])) or "No new low-frequency terms.",
        "A weak signal here means a title term absent last week and present in one or two records this week. It is a reading lead, not a forecast.",
        "## New developments",
    ]
    lines.append(
        "\n".join(
            f"- {r.published} [{safe_title(r.title)}](<{r.url}>) ({r.source})"
            for r in reversed(buckets[1])
        )
        or "No matching records in this window."
    )
    md = "\n\n".join(lines) + "\n"
    html = (
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Weekly field notes</title><style>body{max-width:52rem;margin:3rem auto;padding:0 1rem;font:18px/1.6 system-ui;color:#183748}h1{line-height:1.15}a{color:#17547a}</style><main>'
        + MarkdownIt("commonmark", {"html": False}).render(md)
        + "</main></html>"
    )
    return md, html
