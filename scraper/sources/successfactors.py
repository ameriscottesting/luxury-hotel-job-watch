"""SAP SuccessFactors Recruiting Marketing (RMK) career sites (The Peninsula).
Server-rendered search at /search/?q=...&startrow=N, 25 rows per page."""
import re
from urllib.parse import urlencode, urljoin

from bs4 import BeautifulSoup

from ..common import Job

SEARCHES = ["manager", "director"]
ID_RE = re.compile(r"/(\d+)/?$")


def fetch(cfg, http, matcher, cache):
    base = cfg["base_url"].rstrip("/")
    origin = re.match(r"https?://[^/]+", base).group(0)
    jobs, seen = [], set()
    for q in cfg.get("searches", SEARCHES):
        start = 0
        while start < 500:
            r = http.get(f"{base}/search/?" + urlencode({"q": q, "startrow": start}))
            r.raise_for_status()
            soup = BeautifulSoup(r.text, "lxml")
            rows = soup.select("tr.data-row")
            for row in rows:
                a = row.select_one("a.jobTitle-link")
                if not a:
                    continue
                href = urljoin(origin, a["href"])
                m = ID_RE.search(href)
                jid = m.group(1) if m else href
                if jid in seen:
                    continue
                seen.add(jid)
                hotel = row.select_one(".colDepartment .jobDepartment")
                city = row.select_one(".colFacility .jobFacility") or row.select_one(".colLocation .jobLocation")
                date = row.select_one(".jobDate")
                where = ", ".join(x.get_text(" ", strip=True) for x in (hotel, city) if x)
                jobs.append(Job(source=cfg["name"], id=jid, title=a.get_text(" ", strip=True), url=href,
                                location=where, posted=date.get_text(strip=True) if date else ""))
            if len(rows) < 25:
                break
            start += 25
    return jobs
