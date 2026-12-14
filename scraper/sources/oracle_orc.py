"""Oracle Recruiting Cloud candidate-experience REST API (IHG: Six Senses, Regent).

careers.ihg.com blocks non-browser clients, but its jobs live in Oracle
Recruiting and the public search endpoint returns JSON."""
from ..common import Job


def fetch(cfg, http, matcher, cache):
    host, site = cfg["host"], cfg["site"]
    kw = cfg["keyword"]
    must = cfg.get("must_contain", "").lower()
    api = f"https://{host}/hcmRestApi/resources/latest/recruitingCEJobRequisitions"
    jobs, offset = [], 0
    while True:
        finder = f'findReqs;siteNumber={site},keyword="{kw}",limit=25,offset={offset},sortBy=POSTING_DATES_DESC'
        r = http.get(api, params={"onlyData": "true", "expand": "requisitionList.secondaryLocations", "finder": finder},
                     headers={"Accept": "application/json"})
        r.raise_for_status()
        items = r.json().get("items") or [{}]
        block = items[0]
        reqs = block.get("requisitionList") or []
        for q in reqs:
            title = q.get("Title", "")
            loc = q.get("PrimaryLocation", "")
            if must and must not in f"{title} {loc}".lower():
                continue
            jobs.append(Job(
                source=cfg["name"], id=str(q["Id"]), title=title, location=loc,
                url=f"https://{host}/hcmUI/CandidateExperience/en/sites/{site}/job/{q['Id']}",
                posted=(q.get("PostedDate") or "")[:10],
            ))
        offset += 25
        if not reqs or offset >= block.get("TotalJobsCount", 0) or offset >= 1000:
            break
    return jobs
