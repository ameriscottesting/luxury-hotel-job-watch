"""Teamtailor career sites (Oetker Collection) via their public RSS feed."""
import re
import xml.etree.ElementTree as ET

from ..common import Job

TT = "{https://teamtailor.com/locations}"


def fetch(cfg, http, matcher, cache):
    base = cfg["base_url"].rstrip("/")
    r = http.get(f"{base}/jobs.rss")
    r.raise_for_status()
    root = ET.fromstring(r.content)
    jobs = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        m = re.search(r"/jobs/(\d+)", link)
        loc_el = next((c for c in it if c.tag.endswith("locations")), None)
        loc = ""
        if loc_el is not None:
            parts = [p.strip() for p in "".join(loc_el.itertext()).split("\n") if p.strip()]
            loc = ", ".join(dict.fromkeys(parts))  # de-duplicate, keep order
        jobs.append(Job(source=cfg["name"], id=m.group(1) if m else link, title=title, url=link,
                        location=loc, posted=(it.findtext("pubDate") or "")[:16]))
    return jobs
