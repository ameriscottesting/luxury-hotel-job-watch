"""Build and send the daily email."""
from __future__ import annotations

import html as h
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


def _rows_by_role(cfg, jobs):
    order = [r["name"] for r in cfg["roles"]]
    groups = {name: [] for name in order}
    for j in jobs:
        groups.setdefault(j.role, []).append(j)
    for name in groups:
        groups[name].sort(key=lambda j: (j.source, j.title))
    return [(n, g) for n, g in groups.items() if g]


def _html_table(groups):
    out = []
    for role, jobs in groups:
        out.append(f'<h3 style="margin:18px 0 6px;font-size:15px">{h.escape(role)} ({len(jobs)})</h3>')
        out.append('<table style="border-collapse:collapse;width:100%;font-size:13px">')
        for j in jobs:
            meta = " · ".join(x for x in [j.source, j.location] if x)
            out.append(
                '<tr><td style="padding:6px 0;border-bottom:1px solid #eee">'
                f'<a href="{h.escape(j.url)}" style="color:#1a4d8f;font-weight:600;text-decoration:none">{h.escape(j.title)}</a>'
                f'<br><span style="color:#666">{h.escape(meta)}</span></td></tr>'
            )
        out.append("</table>")
    return "\n".join(out)


def _text_list(groups):
    out = []
    for role, jobs in groups:
        out.append(f"\n## {role} ({len(jobs)})")
        for j in jobs:
            meta = " · ".join(x for x in [j.source, j.location] if x)
            out.append(f"- {j.title} — {meta}\n  {j.url}")
    return "\n".join(out)


def build_report(cfg, results, today):
    new = [j for r in results for j in r["new"]]
    baseline = [j for r in results if r["first_run"] for j in r["matched"]]
    all_open = [j for r in results for j in r["matched"]]
    failed = [r for r in results if r["error"]]

    prefix = cfg["report"].get("subject_prefix", "Luxury hotel jobs")
    if baseline and not new:
        subject = f"{prefix}: first check, {len(all_open)} matching roles open ({today})"
    elif new:
        subject = f"{prefix}: {len(new)} new role{'s' if len(new) != 1 else ''} ({today})"
    else:
        subject = f"{prefix}: no new roles today ({today})"

    parts_h = [f'<div style="font-family:Arial,Helvetica,sans-serif;max-width:720px;color:#222">',
               f'<h2 style="font-size:18px;margin:0 0 4px">Luxury hotel roles for Viviana — {today}</h2>',
               '<p style="color:#666;margin:0 0 12px;font-size:13px">General Manager, Hotel Manager, Director of Operations and '
               'Director of Sales &amp; Marketing roles at luxury brands, anywhere in the world.</p>']
    parts_t = [f"Luxury hotel roles for Viviana — {today}"]

    if new:
        g = _rows_by_role(cfg, new)
        parts_h += ['<h2 style="font-size:16px;color:#0a6b2f">New since yesterday</h2>', _html_table(g)]
        parts_t += ["\n# New since yesterday", _text_list(g)]
    else:
        parts_h.append('<p><b>No new matching roles since yesterday.</b></p>')
        parts_t.append("\nNo new matching roles since yesterday.")

    if baseline:
        g = _rows_by_role(cfg, baseline)
        parts_h += ['<h2 style="font-size:16px">Open now at brands checked for the first time</h2>', _html_table(g)]
        parts_t += ["\n# Open now at brands checked for the first time", _text_list(g)]

    others = [j for j in all_open if j not in baseline and j not in new]
    if others:
        g = _rows_by_role(cfg, others)
        parts_h += [f'<h2 style="font-size:16px;color:#555">Still open from earlier ({len(others)})</h2>', _html_table(g)]
        parts_t += [f"\n# Still open from earlier ({len(others)})", _text_list(g)]

    status = []
    for r in results:
        if r["error"]:
            status.append(f"{r['name']}: could not check today ({r['error'][:120]})")
        else:
            status.append(f"{r['name']}: {r['scanned']} listings checked, {len(r['matched'])} matching")
    parts_h.append('<p style="color:#888;font-size:11px;margin-top:24px">' + "<br>".join(h.escape(s) for s in status) + "</p>")
    parts_t.append("\n---\n" + "\n".join(status))
    if failed:
        parts_h.insert(3, f'<p style="color:#a33;font-size:13px">Note: {len(failed)} site(s) could not be checked today; '
                          'see the bottom of this email.</p>')
    parts_h.append("</div>")
    return subject, "\n".join(parts_h), "\n".join(parts_t)


def send_email(cfg, subject, html_body, text_body):
    user = os.environ["SMTP_USER"]
    pwd = os.environ["SMTP_PASSWORD"]
    host = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    port = int(os.environ.get("SMTP_PORT", "465"))
    to = cfg["report"]["recipients"]
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = user
    msg["To"] = ", ".join(to)
    msg.attach(MIMEText(text_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))
    with smtplib.SMTP_SSL(host, port) as s:
        s.login(user, pwd)
        s.sendmail(user, to, msg.as_string())
