"""Marriott careers site (Paradox). Results are server-rendered with a JSON
state blob (window.__PRELOAD_STATE__), 10 jobs per page."""
import json
import re
from urllib.parse import urlencode

from ..common import Job

STATE_RE = re.compile(r"window\.__PRELOAD_STATE__\s*=\s*(\{.*?\});\s*\n", re.S)


def fetch(cfg, http, matcher, cache):
    base = cfg["base_url"].rstrip("/")
    params = []
    for i, b in enumerate(cfg["brands"]):
        params.append((f"filter[brand][{i}]", b))
    for i, c in enumerate(cfg.get("categories", [])):
        params.append((f"filter[category][{i}]", c))

    jobs, page, total = [], 1, None
    while True:
        url = f"{base}/jobs?" + urlencode(params + [("page_number", page)])
        r = http.get(url)
        r.raise_for_status()
        m = STATE_RE.search(r.text)
        if not m:
            raise RuntimeError("Marriott page layout changed: no __PRELOAD_STATE__")
        js = json.loads(m.group(1))["jobSearch"]
        total = js.get("totalJob", 0)
        batch = js.get("jobs") or []
        for j in batch:
            loc = (j.get("locations") or [{}])[0]
            where = ", ".join(x for x in [loc.get("locationName"), loc.get("cityState"), loc.get("country")] if x)
            jobs.append(Job(
                source=cfg["name"], id=j.get("reference") or j["uniqueID"], title=j["title"],
                url=f"{base}/{j['originalURL'].lstrip('/')}", location=where,
                brand=j.get("brandName", ""),
            ))
        if not batch or page * 10 >= total or page >= 60:
            break
        page += 1
    return jobs
