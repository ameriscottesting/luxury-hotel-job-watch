"""SmartRecruiters public Posting API (used by Relais & Chateaux, Auberge)."""
from ..common import Job


def fetch(cfg, http, matcher, cache):
    company = cfg["company"]
    api = f"https://api.smartrecruiters.com/v1/companies/{company}/postings"
    jobs, offset = [], 0
    while True:
        r = http.get(api, params={"limit": 100, "offset": offset}, headers={"Accept": "application/json"})
        r.raise_for_status()
        data = r.json()
        content = data.get("content") or []
        for p in content:
            prop = next((c.get("valueLabel") for c in p.get("customField") or []
                         if c.get("fieldLabel") in ("Brands", "Brand", "Hotel", "Property")), "")
            loc = (p.get("location") or {}).get("fullLocation", "")
            jobs.append(Job(
                source=cfg["name"], id=str(p["id"]), title=p.get("name", ""),
                url=f"https://jobs.smartrecruiters.com/{company}/{p['id']}",
                location=" · ".join(x for x in [prop, loc] if x), brand=prop,
                posted=(p.get("releasedDate") or "")[:10],
            ))
        offset += len(content)
        if not content or offset >= data.get("totalFound", 0) or offset >= 3000:
            break
    return jobs
