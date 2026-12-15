"""Workday candidate-experience JSON API (POST /wday/cxs/{tenant}/{site}/jobs).

Workday sometimes answers 429 to cloud servers. In that case we fall back to
the site's public siteMap.xml, which lists the 100 most recent postings: enough
to catch new roles day to day, though not the full backlog."""
import re
from urllib.parse import unquote

from ..common import Job

SEARCHES = ["general manager", "hotel manager", "resort manager", "managing director",
            "director of sales", "commercial director", "director of operations"]


def _from_sitemap(cfg, http, public):
    r = http.get(f"{public}/siteMap.xml")
    r.raise_for_status()
    jobs = []
    for url in dict.fromkeys(re.findall(r"<loc>(.*?)</loc>", r.text)):
        m = re.search(r"/job/(?:([^/]+)/)?([^/]+)_([A-Za-z0-9-]+?)(?:-\d+)?$", url)
        if not m:
            continue
        loc, title, req = m.groups()
        title = unquote(title).replace("-", " ").strip()
        jobs.append(Job(source=cfg["name"], id=req, title=title, url=url,
                        location=unquote(loc or "").replace("-", " ")))
    return jobs


def fetch(cfg, http, matcher, cache):
    try:
        return _from_api(cfg, http, matcher)
    except Exception as e:  # noqa: BLE001
        if "429" not in str(e) and "403" not in str(e):
            raise
        public = cfg.get("public_site", f"https://{cfg['host']}/en-US/{cfg['site']}").rstrip("/")
        jobs = _from_sitemap(cfg, http, public)
        cache["mode"] = "sitemap (latest 100 postings)"
        return jobs


def _from_api(cfg, http, matcher):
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
