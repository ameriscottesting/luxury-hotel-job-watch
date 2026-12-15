"""Avature career portals (Rosewood). Server-rendered search, 10 per page."""
import re
from urllib.parse import urlencode

from bs4 import BeautifulSoup

from ..common import Job

SEARCHES = ["general manager", "hotel manager", "resort manager", "managing director",
            "director of sales", "commercial director", "director of operations"]
ID_RE = re.compile(r"/(\d+)/?$")


def fetch(cfg, http, matcher, cache):
    base = cfg["base_url"].rstrip("/")
    seen, jobs = set(), []
    for q in cfg.get("searches", SEARCHES):
        offset, dry = 0, 0
        while offset < 400:
            url = f"{base}/SearchJobs/?" + urlencode({"search": q, "folderRecordsPerPage": 10, "folderOffset": offset})
            r = http.get(url)
            r.raise_for_status()
            soup = BeautifulSoup(r.text, "lxml")
            arts = soup.select("article.article--result")
            found = 0
            hits = 0
            for a in arts:
                link = a.select_one("h3 a[href*='/FolderDetail/']")
                if not link:
                    continue
                found += 1
                href = link["href"]
                m = ID_RE.search(href)
                jid = m.group(1) if m else href
                if jid in seen:
                    continue
                seen.add(jid)
                title = link.get_text(" ", strip=True)
                sub = a.select_one(".article__header__text__subtitle")
                parts = [p.strip() for p in sub.get_text(" ", strip=True).split("•")] if sub else []
                if matcher.match(title):
                    hits += 1
                jobs.append(Job(
                    source=cfg["name"], id=jid, title=title, url=href,
                    location=" · ".join(parts[:2]),
                ))
            if found < 10:
                break
            dry = dry + 1 if hits == 0 else 0
            if dry >= 3:  # relevance-ordered; three irrelevant pages in a row
                break
            offset += 10
    return jobs
