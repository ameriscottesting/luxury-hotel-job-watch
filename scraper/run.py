"""Daily run: scrape every source, find matching roles, report the new ones.

    python -m scraper.run                 # full run, sends email if SMTP is set
    python -m scraper.run --dry-run       # no email, no state written
    python -m scraper.run --only Aman     # sources by name substring, comma-separated
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

from .common import PoliteSession, RoleMatcher
from .report import build_report, send_email
from .sources import ADAPTERS

ROOT = Path(__file__).resolve().parent.parent
STATE_FILE = ROOT / "state" / "seen.json"
PRUNE_AFTER_DAYS = 45

log = logging.getLogger("jobs")


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text())
    return {"sources": {}}


def save_state(state: dict) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=1, ensure_ascii=False, sort_keys=True))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--skip-if-sent", action="store_true",
                    help="exit quietly if today's email already went out (backup schedules)")
    ap.add_argument("--config", default=str(ROOT / "config.yaml"))
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    cfg = yaml.safe_load(Path(args.config).read_text())
    tz = ZoneInfo(cfg["report"].get("timezone", "America/Bogota"))
    today = datetime.now(tz).date().isoformat()
    matcher = RoleMatcher(cfg["roles"], cfg.get("exclude", []))
    http = PoliteSession()
    state = load_state()
    if args.skip_if_sent and state.get("last_sent") == today:
        log.info("today's report was already sent; nothing to do")
        return 0

    results = []  # per-source summary for the report
    for src in cfg["sources"]:
        name = src["name"]
        if src.get("enabled", True) is False:
            continue
        wanted = [w.strip().lower() for w in args.only.split(",") if w.strip()]
        if wanted and not any(w in name.lower() for w in wanted):
            continue
        adapter = ADAPTERS.get(src["type"])
        st = state["sources"].setdefault(name, {"jobs": {}, "cache": {}})
        first_run = not st.get("last_ok")
        t0 = time.monotonic()
        try:
            jobs = adapter(src, http, matcher, st.setdefault("cache", {}))
            err = None
        except Exception as e:  # keep going; report the failure
            log.exception("source %s failed", name)
            jobs, err = [], f"{type(e).__name__}: {e}"[:300]
        secs = time.monotonic() - t0

        matched, new = [], []
        if err is None:
            for j in jobs:
                role = matcher.match(j.title)
                if not role:
                    continue
                j.role = role
                matched.append(j)
                rec = st["jobs"].get(j.id)
                if rec is None:
                    st["jobs"][j.id] = {**j.to_dict(), "first_seen": today, "last_seen": today}
                    if not first_run:
                        new.append(j)
                else:
                    rec.update({**j.to_dict(), "first_seen": rec.get("first_seen", today), "last_seen": today})
            st["last_ok"] = today
            cutoff = (datetime.fromisoformat(today) - timedelta(days=PRUNE_AFTER_DAYS)).date().isoformat()
            st["jobs"] = {k: v for k, v in st["jobs"].items() if v.get("last_seen", today) >= cutoff}
        log.info("%-45s scanned=%4d matched=%3d new=%3d %5.0fs %s",
                 name, len(jobs), len(matched), len(new), secs, err or "")
        results.append({"name": name, "scanned": len(jobs), "matched": matched, "new": new,
                        "first_run": first_run and err is None, "error": err})

    subject, html, text = build_report(cfg, results, today)
    out = ROOT / "reports"
    out.mkdir(exist_ok=True)
    (out / "latest.html").write_text(html)
    (out / "latest.md").write_text(text)
    print(text)

    if args.dry_run:
        return 0
    if not (os.environ.get("SMTP_USER") and os.environ.get("SMTP_PASSWORD")):
        # Don't record anything as "seen" until someone can actually be told about it.
        log.warning("SMTP_USER / SMTP_PASSWORD not set; no email sent and state not saved")
        return 0
    send_email(cfg, subject, html, text)
    log.info("email sent to %s", ", ".join(cfg["report"]["recipients"]))
    state["last_sent"] = today
    save_state(state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
