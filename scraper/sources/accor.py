"""Accor careers (Attrax). Accor's robots.txt disallows crawling search result
pages, so we read the public vacancies sitemap, pre-filter slugs by role, then
read each candidate's job page (JSON-LD JobPosting). Details are cached."""
import logging
import json
import re

from bs4 import BeautifulSoup

from ..common import Job

log = logging.getLogger(__name__)

LOC_RE = re.compile(r"<url>\s*<loc>(.*?)</loc>(?:\s*<lastmod>(.*?)</lastmod>)?", re.S)
JID_RE = re.compile(r"-jid-(\d+)/?$")


def _detail(http, url):
    r = http.get(url)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "lxml")
    for s in soup.select('script[type="application/ld+json"]'):
        try:
            d = json.loads(s.string or "")
        except ValueError:
            continue
        if isinstance(d, dict) and d.get("@type") == "JobPosting":
            locs = d.get("jobLocation") or []
            where = "; ".join((l.get("address") or {}).get("addressLocality", "") for l in locs if isinstance(l, dict))
            return {"title": (d.get("title") or "").strip(), "location": where,
                    "posted": (d.get("datePosted") or "")[:10]}
    return None


def fetch(cfg, http, matcher, cache):
    r = http.get(cfg["sitemap"])
    r.raise_for_status()
    brand_kw = [b.lower() for b in cfg.get("brand_keywords", [])]
    details = cache.setdefault("details", {})
    live = set()
    jobs = []
    for url, _lastmod in LOC_RE.findall(r.text):
        m = JID_RE.search(url)
        if not m:
            continue
        jid = m.group(1)
        slug = url.rsplit("/", 1)[-1]
        title_part = slug.split("-in-")[0]
        if not matcher.loose(title_part):
            continue
        live.add(jid)
        if jid not in details:
            try:
                got = _detail(http, url)
            except Exception as e:  # one slow page must not sink the whole source
                log.warning("skipping %s this run: %s", url, e)
                continue
            details[jid] = got or {"title": "", "location": "", "posted": ""}
        d = details[jid]
        if not d.get("title"):
            continue
        text = f"{d['title']} {d['location']} {slug.replace('-', ' ')}".lower()
        brand = next((b for b in brand_kw if b in text), "")
        if brand_kw and not brand:
            continue
        jobs.append(Job(source=cfg["name"], id=jid, title=d["title"], url=url,
                        location=d["location"], brand=brand.title(), posted=d.get("posted", "")))
    # Forget cached details for jobs that are no longer published.
    for k in list(details):
        if k not in live:
            del details[k]
    return jobs
