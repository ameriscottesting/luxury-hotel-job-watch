"""Workable public jobs widget API (used by Belmond)."""
from ..common import Job


def fetch(cfg, http, matcher, cache):
    acct = cfg["account"]
    api = f"https://apply.workable.com/api/v3/accounts/{acct}/jobs"
    jobs, token, pages = [], None, 0
    while True:
        body = {"query": "", "location": [], "department": [], "worktype": [], "remote": []}
        if token:
            body["token"] = token
        r = http.post(api, json=body, headers={"Accept": "application/json"})
        r.raise_for_status()
        data = r.json()
        for p in data.get("results") or []:
            loc = p.get("location") or {}
            where = ", ".join(x for x in [loc.get("city"), loc.get("country")] if x)
            jobs.append(Job(
                source=cfg["name"], id=p["shortcode"], title=p.get("title", ""),
                url=f"https://apply.workable.com/{acct}/j/{p['shortcode']}/",
                location=where, posted=(p.get("published") or "")[:10],
            ))
        token = data.get("nextPage")
        pages += 1
        if not token or pages >= 50:
            break
    return jobs
