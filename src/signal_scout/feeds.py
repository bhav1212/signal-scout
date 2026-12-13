import os
import time
from datetime import date, timedelta
from email.utils import parsedate_to_datetime
from urllib.robotparser import RobotFileParser

import httpx
from defusedxml import ElementTree
from filelock import FileLock

from .brief import Item, tokens

UA = "signal-scout/0.1 (+https://github.com/bhav1212/signal-scout)"


def collect(source, query, end, state):
    with httpx.Client(timeout=20, headers={"User-Agent": UA}) as client:

        def get(url, params=None):
            try:
                r = client.get(url, params=params)
                r.raise_for_status()
                return r
            except httpx.HTTPStatusError as exc:
                raise ValueError(
                    f"{source}: HTTP {exc.response.status_code}, no complete brief generated."
                ) from exc
            except httpx.RequestError as exc:
                raise ValueError(
                    f"{source}: network failure, no complete brief generated."
                ) from exc

        if source == "openalex":
            params = {
                "search": query,
                "filter": f"from_publication_date:{end - timedelta(days=13)},to_publication_date:{end}",
                "per_page": 50,
                "select": "id,display_name,doi,publication_date",
            }
            if os.getenv("OPENALEX_API_KEY"):
                params["api_key"] = os.environ["OPENALEX_API_KEY"]
            rows = get("https://api.openalex.org/works", params).json()["results"]
            return [
                Item(
                    r["display_name"],
                    r.get("doi") or r["id"],
                    date.fromisoformat(r["publication_date"]),
                    "OpenAlex",
                    r.get("doi") or "",
                )
                for r in rows
                if r.get("display_name")
            ]
        if source == "arxiv":
            state.mkdir(parents=True, exist_ok=True)
            stamp = state / "last-arxiv"
            with FileLock(str(state / "arxiv.lock"), timeout=60):
                if stamp.exists():
                    time.sleep(
                        max(0, min(3.1, 3.1 + float(stamp.read_text()) - time.time()))
                    )
                try:
                    r = get(
                        "https://export.arxiv.org/api/query",
                        {
                            "search_query": f'all:"{query}"',
                            "sortBy": "submittedDate",
                            "sortOrder": "descending",
                            "max_results": 50,
                        },
                    )
                finally:
                    stamp.write_text(str(time.time()))
            root = ElementTree.fromstring(r.content)
            ns = "{http://www.w3.org/2005/Atom}"
            rows = []
            for entry in root.findall(ns + "entry"):
                uid = entry.findtext(ns + "id", "")
                if "arxiv.org/abs/" not in uid:
                    raise ValueError(
                        "arXiv returned an error entry, not article metadata."
                    )
                rows.append(
                    Item(
                        " ".join(entry.findtext(ns + "title", "").split()),
                        uid.replace("http://", "https://", 1),
                        date.fromisoformat(entry.findtext(ns + "published", "")[:10]),
                        "arXiv",
                        entry.findtext("{http://arxiv.org/schemas/atom}doi", ""),
                    )
                )
            return rows
        if source != "nasa":
            raise ValueError("Unsupported source.")
        feed = "https://www.nasa.gov/news-release/feed/"
        rp = RobotFileParser()
        rp.parse(get("https://www.nasa.gov/robots.txt").text.splitlines())
        if not rp.can_fetch(UA, feed):
            raise ValueError("NASA robots policy disallows this feed request.")
        root = ElementTree.fromstring(get(feed).content)
        words = set(tokens(query))
        return [
            Item(
                n.findtext("title", ""),
                n.findtext("link", ""),
                parsedate_to_datetime(n.findtext("pubDate")).date(),
                "NASA",
            )
            for n in root.findall("./channel/item")
            if words & set(tokens(n.findtext("title", "")))
        ]
