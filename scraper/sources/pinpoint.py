"""Pinpoint career sites (Kempinski: kempinski.pinpointhq.com/postings.json)."""
from ..common import Job


def fetch(cfg, http, matcher, cache):
    base = cfg["base_url"].rstrip("/")
    r = http.get(f"{base}/postings.json", headers={"Accept": "application/json"})
    r.raise_for_status()
    data = r.json()
    posts = data.get("data", data) if isinstance(data, dict) else data
    jobs = []
    for p in posts:
        job = p.get("job") or {}
        hotel = (job.get("structure_custom_group_one") or {}).get("name", "")
        loc = (p.get("location") or {}).get("name", "")
        jobs.append(Job(source=cfg["name"], id=str(p["id"]), title=p.get("title", ""),
                        url=p.get("url") or f"{base}{p.get('path', '')}",
                        location=" · ".join(x for x in [hotel, loc] if x), brand=hotel))
    return jobs
