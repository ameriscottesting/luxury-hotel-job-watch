"""Mandarin Oriental careers (careers.mandarinoriental.com).

The site was rebuilt in Dec 2026: the old sitemap is gone and the job list is
now loaded from two public feeds that the careers page itself reads:
  * /data/jobsworkday.json  - a daily export of their Workday postings
  * Workable widget for the few hotels that still recruit through Workable
Only postings marked as open (status true) are kept; Workday lists each
requisition once per posting, so we de-duplicate by requisition reference."""
import logging

from ..common import Job

log = logging.getLogger(__name__)

BASE = "https://careers.mandarinoriental.com"


def fetch(cfg, http, matcher, cache):
    base = cfg.get("base_url", BASE).rstrip("/")
    r = http.get(f"{base}/data/jobsworkday.json")
    r.raise_for_status()
    jobs, seen = [], set()
    for p in r.json().get("jobs") or []:
        if not p.get("status"):
            continue
        ref = p.get("reference") or p.get("id")
        if ref in seen:
            continue
        seen.add(ref)
        where = ", ".join(x for x in [p.get("hotel") or p.get("location"), p.get("country")] if x)
        jobs.append(Job(source=cfg["name"], id=str(ref), title=(p.get("title") or "").strip(),
                        url=p.get("url") or "", location=where, posted=(p.get("published_on") or "")[:10]))
    acct = cfg.get("workable_widget")
    if acct:
        try:
            w = http.get(f"https://apply.workable.com/api/v1/widget/accounts/{acct}")
            w.raise_for_status()
            for p in w.json().get("jobs") or []:
                where = ", ".join(x for x in [p.get("department"), p.get("city"), p.get("country")] if x)
                jobs.append(Job(source=cfg["name"], id="wk-" + p["shortcode"], title=(p.get("title") or "").strip(),
                                url=p.get("url") or "", location=where, posted=(p.get("published_on") or "")[:10]))
        except Exception as e:  # the Workable part is small; don't lose the Workday list over it
            log.warning("Mandarin Oriental Workable widget failed: %s", e)
    return jobs
