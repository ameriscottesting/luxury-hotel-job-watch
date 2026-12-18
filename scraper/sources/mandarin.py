"""Mandarin Oriental careers. robots.txt disallows the search/API endpoints and
asks for a 5s crawl delay, so we read the sitemap, pre-filter slugs by role and
confirm each candidate's job page is live. Details are cached between runs."""
import logging
import json
import re
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from ..common import Job

log = logging.getLogger(__name__)

LOC_RE = re.compile(r"<loc>(.*?)</loc>")


def _detail(http, url):
    r = http.get(url, allow_redirects=False)
    if r.status_code != 200:
        return None
    soup = BeautifulSoup(r.text, "lxml")
    title, where, posted = "", "", ""
    for s in soup.select('script[type="application/ld+json"]'):
        try:
            d = json.loads(s.string or "")
        except ValueError:
            continue
        if isinstance(d, dict) and d.get("@type") == "JobPosting":
            title = d.get("title", "")
            posted = (d.get("datePosted") or "")[:10]
            loc = d.get("jobLocation")
            loc = loc[0] if isinstance(loc, list) and loc else loc
            if isinstance(loc, dict):
                a = loc.get("address") or {}
                where = ", ".join(x for x in [a.get("addressLocality"), a.get("addressCountry")] if isinstance(x, str) and x)
            break
    if not title:
        og = soup.select_one('meta[property="og:title"]')
        h1 = soup.select_one("h1")
        title = (og.get("content") if og else "") or (h1.get_text(" ", strip=True) if h1 else "")
    if not title:
        return None
    return {"title": title.strip(), "location": where, "posted": posted}


def fetch(cfg, http, matcher, cache):
    http.set_delay(urlparse(cfg["sitemap"]).netloc, 5.0)
    r = http.get(cfg["sitemap"])
    r.raise_for_status()
    details = cache.setdefault("details", {})
    live, jobs = set(), []
    for url in LOC_RE.findall(r.text):
        if "/jobs/" not in url:
            continue
        slug = url.rstrip("/").rsplit("/", 1)[-1]
        if not matcher.loose(slug):
            continue
        live.add(slug)
        if slug not in details:
            try:
                got = _detail(http, url)
            except Exception as e:  # one slow page must not sink the whole source
                log.warning("skipping %s this run: %s", url, e)
                continue
            details[slug] = got or {}
        d = details[slug]
        if not d.get("title"):
            continue
        loc = d.get("location") or " ".join(slug.split("-")[2:]).title()
        jobs.append(Job(source=cfg["name"], id=slug, title=d["title"], url=url,
                        location=loc, posted=d.get("posted", "")))
    for k in list(details):
        if k not in live:
            del details[k]
    return jobs
