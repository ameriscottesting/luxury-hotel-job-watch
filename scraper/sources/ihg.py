"""IHG careers brand pages (Six Senses, Regent). Server-rendered list with ?page=N."""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ..common import Job

BASE = "https://careers.ihg.com"
REF_RE = re.compile(r"%7c(\d+)(?:#|$)", re.I)


def fetch(cfg, http, matcher, cache):
    path = cfg["brand_path"].strip("/")
    jobs, seen = [], set()
    for page in range(1, 41):
        url = f"{BASE}/en/our-brands/{path}/" + (f"?page={page}" if page > 1 else "")
        r = http.get(url)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "lxml")
        items = soup.select(".latest-jobs-section-jobs .item")
        new = 0
        for it in items:
            a = it.select_one(".latest-jobs-section-jobs_department a")
            if not a:
                continue
            href = urljoin(BASE, a["href"])
            jid = it.get("data-anchor") or href
            if jid in seen:
                continue
            seen.add(jid)
            new += 1
            title = (a.select_one("h3") or a).get_text(" ", strip=True)
            brand = a.select_one("h4").get_text(strip=True) if a.select_one("h4") else ""
            loc_el = it.select_one(".latest-jobs-section-jobs_location h4")
            jobs.append(Job(source=cfg["name"], id=str(jid), title=title, url=href, brand=brand,
                            location=loc_el.get_text(" ", strip=True) if loc_el else ""))
        if new == 0:
            break
    if not jobs:
        raise RuntimeError("IHG page returned no jobs (layout change or blocked)")
    return jobs
