"""LVMH group job offers (Cheval Blanc) via the search endpoint that
lvmh.com's own job-offers page calls (POST /api/search)."""
from ..common import Job

API = "https://www.lvmh.com/api/search"
INDEX = "PRD-en-us-timestamp-desc"


def fetch(cfg, http, matcher, cache):
    maison = cfg["maison"]
    jobs, page = [], 0
    while True:
        body = {"queries": [{"indexName": INDEX, "params": {
            "query": "", "hitsPerPage": 100, "page": page,
            "facetFilters": [["category:job"], [f"maison:{maison}"]]}}]}
        r = http.post(API, json=body, headers={
            "Accept": "application/json", "Origin": "https://www.lvmh.com",
            "Referer": "https://www.lvmh.com/en/join-us/our-job-offers"})
        r.raise_for_status()
        res = r.json()["results"][0]
        for h in res.get("hits") or []:
            where = ", ".join(x for x in [h.get("city"), h.get("country")] if x)
            jobs.append(Job(source=cfg["name"], id=h["objectID"], title=h.get("name", ""),
                            url=f"https://www.lvmh.com/en/join-us/our-job-offers/{h['objectID']}",
                            location=where, brand=h.get("maison", "")))
        page += 1
        if page >= res.get("nbPages", 0) or page >= 20:
            break
    return jobs
