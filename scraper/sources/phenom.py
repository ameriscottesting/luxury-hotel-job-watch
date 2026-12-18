"""Phenom career sites (Four Seasons: careers.fourseasons.com).

Job URLs in the public sitemaps look like /us/en/job/REQ10401100/Hotel-Manager,
so we pre-filter by the title in the URL and read only matching job pages
(JSON-LD JobPosting + the property name from the page data). Cached."""
import logging
import json
import re

from bs4 import BeautifulSoup

from ..common import Job

log = logging.getLogger(__name__)

LOC_RE = re.compile(r"<loc>(.*?)</loc>")
JOB_RE = re.compile(r"/job/([^/]+)/([^/?#]+)")
PROP_RE = re.compile(r'"locationName"\s*:\s*"([^"]+)"')


def _detail(http, url):
    r = http.get(url)
    if r.status_code != 200:
        return None
    soup = BeautifulSoup(r.text, "lxml")
    out = None
    for s in soup.select('script[type="application/ld+json"]'):
        try:
            d = json.loads(s.string or "")
        except ValueError:
            continue
        if isinstance(d, dict) and d.get("@type") == "JobPosting":
            loc = d.get("jobLocation") or {}
            loc = loc[0] if isinstance(loc, list) and loc else loc
            a = (loc or {}).get("address") or {}
            where = ", ".join(x for x in [a.get("addressLocality"), a.get("addressCountry")] if isinstance(x, str) and x)
            out = {"title": (d.get("title") or "").strip(), "location": where, "posted": (d.get("datePosted") or "")[:10]}
            break
    if out is None:
        return None
    m = PROP_RE.search(r.text)
    if m:
        out["location"] = ", ".join(x for x in [m.group(1), out["location"]] if x)
    return out


def fetch(cfg, http, matcher, cache):
    r = http.get(cfg["sitemap_index"])
    r.raise_for_status()
    subs = LOC_RE.findall(r.text)
    urls = []
    for s in subs:
        rs = http.get(s)
        rs.raise_for_status()
        urls += LOC_RE.findall(rs.text)
    details = cache.setdefault("details", {})
    live, jobs = set(), []
    for url in dict.fromkeys(urls):
        m = JOB_RE.search(url)
        if not m:
            continue
        jid, slug = m.groups()
        if not matcher.loose(slug):
            continue
        live.add(jid)
        if jid not in details:
            try:
                got = _detail(http, url)
            except Exception as e:  # one slow page must not sink the whole source
                log.warning("skipping %s this run: %s", url, e)
                continue
            details[jid] = got or {"title": slug.replace("-", " "), "location": "", "posted": ""}
        d = details[jid]
        jobs.append(Job(source=cfg["name"], id=jid, title=d["title"], url=url,
                        location=d.get("location", ""), posted=d.get("posted", "")))
    for k in list(details):
        if k not in live:
            del details[k]
    if not urls:
        raise RuntimeError("Phenom sitemap returned no job URLs")
    return jobs
