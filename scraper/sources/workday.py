"""Workday candidate-experience JSON API (POST /wday/cxs/{tenant}/{site}/jobs)."""
from ..common import Job

SEARCHES = ["general manager", "hotel manager", "resort manager", "managing director",
            "director of sales", "commercial director"]


def fetch(cfg, http, matcher, cache):
    host, tenant, site = cfg["host"], cfg["tenant"], cfg["site"]
    api = f"https://{host}/wday/cxs/{tenant}/{site}/jobs"
    public = cfg.get("public_site", f"https://{host}/en-US/{site}").rstrip("/")
    # Load the public page first so Workday sets its session cookies, and send
    # the same headers the site's own search page sends.
    http.get(public, headers={"Accept": "text/html"})
    headers = {"Accept": "application/json", "Content-Type": "application/json",
               "Origin": f"https://{host}", "Referer": public}
    seen, jobs = set(), []
    for q in cfg.get("searches", SEARCHES):
        offset = 0
        while True:
            r = http.post(api, json={"appliedFacets": {}, "limit": 20, "offset": offset, "searchText": q},
                          headers=headers)
            r.raise_for_status()
            data = r.json()
            posts = data.get("jobPostings") or []
            hits = 0
            for p in posts:
                path = p.get("externalPath", "")
                if not path or path in seen:
                    continue
                seen.add(path)
                if matcher.match(p.get("title", "")):
                    hits += 1
                jobs.append(Job(
                    source=cfg["name"], id=(p.get("bulletFields") or [path])[0], title=p.get("title", ""),
                    url=public + path, location=p.get("locationsText", ""), posted=p.get("postedOn", ""),
                ))
            offset += 20
            # Results are relevance-ordered; stop once a page has nothing relevant.
            if not posts or offset >= data.get("total", 0) or offset >= 200 or (hits == 0 and offset >= 60):
                break
    return jobs
