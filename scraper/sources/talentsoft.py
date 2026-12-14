"""Talentsoft career sites (Dorchester Collection, Oetker Collection).
Server-rendered list at /job/list-of-jobs.aspx?page=N, 12 per page."""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ..common import Job

ID_RE = re.compile(r"_(\d+)\.aspx")


def fetch(cfg, http, matcher, cache):
    base = cfg["base_url"].rstrip("/")
    lcid = cfg.get("lcid", 2057)
    jobs, seen = [], set()
    for page in range(1, 60):
        r = http.get(f"{base}/job/list-of-jobs.aspx?page={page}&LCID={lcid}")
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "lxml")
        cards = soup.select(".ts-offer-card")
        new = 0
        for c in cards:
            a = c.select_one("a.ts-offer-card__title-link")
            if not a:
                continue
            href = urljoin(base + "/", a["href"])
            m = ID_RE.search(href)
            jid = m.group(1) if m else href
            if jid in seen:
                continue
            seen.add(jid)
            new += 1
            lis = [li.get_text(" ", strip=True) for li in c.select("li")]
            hotel = lis[-1] if lis else ""
            jobs.append(Job(source=cfg["name"], id=jid, title=a.get_text(" ", strip=True), url=href,
                            location=hotel, brand=hotel))
        if new == 0:
            break
    if not jobs:
        raise RuntimeError("Talentsoft list returned no jobs (layout change or blocked)")
    return jobs
