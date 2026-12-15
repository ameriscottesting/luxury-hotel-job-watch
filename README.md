# Luxury hotel job watch

Every morning at about 6:00 AM Bogotá time, a GitHub Action checks the careers
sites below for **General Manager**, **Hotel Manager / Resort Manager** and
**Director of Operations** and **Director of Sales & Marketing** roles, and emails the new ones to Eric, Viviana and
maldonadoccs@gmail.com. The email also lists every matching role still open.

| Brand | How it is read |
|---|---|
| Marriott (Ritz-Carlton, St. Regis, JW Marriott, EDITION, Bulgari, Luxury Collection, W) | careers.marriott.com search pages, filtered to those brands and to Property Leadership / Sales & Marketing |
| Four Seasons | careers.fourseasons.com sitemap + job pages |
| Aman | Workday job search JSON. **Currently off:** Workday refuses requests from GitHub's servers |
| Rosewood | Rosewood careers (Avature) search pages |
| Sofitel, Raffles, Fairmont, Orient Express, Emblems, Faena, Banyan Tree (Accor) | Accor vacancies sitemap + job pages (Accor's robots.txt rules out search pages) |
| Relais & Châteaux, Auberge | SmartRecruiters public postings API |
| Belmond | Workable public jobs API |
| Six Senses, Regent (IHG) | IHG's Oracle Recruiting job search JSON |
| Mandarin Oriental | sitemap + job pages, 5 s between requests (per robots.txt) |
| The Peninsula | careers.hshgroup.com (SuccessFactors) search pages |
| Dorchester Collection | Talentsoft job list |
| Oetker Collection | Teamtailor jobs RSS feed |
| Kempinski | Pinpoint postings JSON |
| Cheval Blanc (LVMH) | lvmh.com job offers search |
| Waldorf Astoria, Conrad, LXR (Hilton) | Hilton's Oracle Recruiting job search JSON |
| Capella | Not covered: no central careers site |

## Changing things

* **Recipients, role titles, brands:** edit `config.yaml`.
* **Add a brand:** add an entry under `sources:` with one of the existing
  `type`s (most hotel groups use Workday, SmartRecruiters, Workable,
  SuccessFactors, Oracle, Avature, Teamtailor or Talentsoft). A new platform needs a small adapter
  in `scraper/sources/`.
* **Run it now:** Actions tab → *Daily luxury hotel job check* → *Run workflow*.

## Email setup (one time)

The email is sent through a Gmail account using an *app password*:

1. On the Gmail account that should send the report, turn on 2-Step
   Verification, then create an app password at
   https://myaccount.google.com/apppasswords.
2. In this repo: Settings → Secrets and variables → Actions → New repository secret:
   * `SMTP_USER` = that Gmail address
   * `SMTP_PASSWORD` = the 16-character app password

## How "new" works

`state/seen.json` remembers every matching role seen so far (committed back to
the repo after each run). A role is "new" the first day it appears. The first
time a brand is checked, everything open there is listed under "Open now at
brands checked for the first time" instead. If a site can't be reached, the
email says so and that brand's history is left untouched.

## Run locally

```
pip install -r requirements.txt
python -m scraper.run --dry-run            # everything, no email
python -m scraper.run --dry-run --only Aman
```
