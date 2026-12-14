"""Source adapters. Each takes (cfg, http, matcher, cache) and returns a list of Job.

Adapters may pre-filter with `matcher` to avoid fetching irrelevant pages, but
the final role decision is made in run.py. `cache` is a per-source dict that is
saved between runs (used to avoid re-fetching detail pages).
"""
from . import (accor, avature, lvmh, mandarin, marriott, oracle_orc, phenom, pinpoint, smartrecruiters,
               successfactors, talentsoft, teamtailor, workable, workday)

ADAPTERS = {
    "marriott_paradox": marriott.fetch,
    "workday": workday.fetch,
    "avature": avature.fetch,
    "accor_sitemap": accor.fetch,
    "smartrecruiters": smartrecruiters.fetch,
    "workable": workable.fetch,
    "oracle_orc": oracle_orc.fetch,
    "teamtailor": teamtailor.fetch,
    "phenom_sitemap": phenom.fetch,
    "pinpoint": pinpoint.fetch,
    "lvmh": lvmh.fetch,
    "mandarin_sitemap": mandarin.fetch,
    "successfactors_rmk": successfactors.fetch,
    "talentsoft": talentsoft.fetch,
}
