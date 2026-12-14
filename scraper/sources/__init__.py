"""Source adapters. Each takes (cfg, http, matcher, cache) and returns a list of Job.

Adapters may pre-filter with `matcher` to avoid fetching irrelevant pages, but
the final role decision is made in run.py. `cache` is a per-source dict that is
saved between runs (used to avoid re-fetching detail pages).
"""
from . import (accor, avature, ihg, mandarin, marriott, smartrecruiters,
               successfactors, talentsoft, workable, workday)

ADAPTERS = {
    "marriott_paradox": marriott.fetch,
    "workday": workday.fetch,
    "avature": avature.fetch,
    "accor_sitemap": accor.fetch,
    "smartrecruiters": smartrecruiters.fetch,
    "workable": workable.fetch,
    "ihg": ihg.fetch,
    "mandarin_sitemap": mandarin.fetch,
    "successfactors_rmk": successfactors.fetch,
    "talentsoft": talentsoft.fetch,
}
