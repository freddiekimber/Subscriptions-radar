#!/usr/bin/env python3
"""Run the subscriptions radar from the command line and write the weekly brief.

    python radar_cli.py --today 2027-01-18            # with the AI summary (needs ANTHROPIC_API_KEY)
    python radar_cli.py --today 2027-01-18 --no-ai    # dates, costs and statuses only

Writes weekly_brief.md (for people) and data/latest.json (the raw output, which the
web page shows as the latest summary). No installs beyond Python 3.9+.
"""
import argparse, json, os, sys
from datetime import date
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "api"))
import radar as R

HERE = os.path.dirname(os.path.abspath(__file__))

def brief(res):
    today = date.fromisoformat(res["today"])
    tot, tools = res["totals"], res["tools"]
    L = [f"# Subscriptions radar, week of {today:%a} {today.day} {today:%b %Y}", "",
         f"{len(tools)} tools cost {R.money(tot['spend'])} a year. About {R.money(tot['unused'])} of that is seats "
         f"nobody used in the last 30 days.", ""]
    if res["ai"] and res["ai"]["summary"]:
        L += ["## This week", ""] + [f"- {s}" for s in res["ai"]["summary"]] + [""]
    L += ["## Status of every tool", "", "| Tool | Status | Why | Notice by | Cost a year | Seats used | Owner |",
          "|---|---|---|---|---|---|---|"]
    for t in tools:
        nb = date.fromisoformat(t["notice_deadline"]) if t["notice_deadline"] else None
        seats = f"{t['seats_used_last_30_days']} of {t['seats_paid']}" if t["seats_paid"] else "usage based"
        L.append(f"| {t['tool']} | {t['status']} | {t['why']} | {R.day(nb, True) if nb else 'monthly'} | "
                 f"{R.money(t['cost_per_year_gbp'])} | {seats} | {t['owner']} |")
    flagged = [t for t in tools if t["flags"]]
    if flagged:
        L += ["", "## Flags", ""] + [f"- **{t['tool']}:** {'; '.join(t['flags'])}" for t in flagged]
    mentions = [(t["tool"], m) for t in tools for m in t["mentions"]] + [("Tools in general", m) for m in res["inbox_general"]]
    if mentions:
        L += ["", "## In the inbox", ""] + [f"- **{name}:** item {m['id']}, {m['from']}, {m['time']}: {m['text']}" for name, m in mentions]
    L += ["", "## Recommendations", ""]
    if res["ai"]:
        for a in res["ai"]["actions"]:
            keep = f" to {a['seats_to_keep']}" if a["action"] == "Cut seats" and a.get("seats_to_keep") is not None else ""
            L += [f"### {a['tool']}: {a['action']}{keep}", f"{a['reason']} Approval: {a['needs_approval']}.", "",
                  f"> {a['message_to_owner']}", ""]
    else:
        L += [f"_AI step not run: {res['ai_error'] or 'switched off with --no-ai'}._", ""]
    if res["ai_problems"]:
        L += ["## Checks on the AI's answer", ""] + [f"- {p}" for p in res["ai_problems"]] + [""]
    if res.get("usage"):
        u = res["usage"]
        L += [f"_AI step: {res['model']}, {u.get('input_tokens', 0):,} tokens in, {u.get('output_tokens', 0):,} out._", ""]
    L += ["_Nothing has been cancelled, bought or sent. Every action above needs a person._"]
    return "\n".join(L)

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--tools", default=os.path.join(HERE, "data", "tools.csv"))
    p.add_argument("--inbox", default=os.path.join(HERE, "data", "inbox.csv"))
    p.add_argument("--today", help="YYYY-MM-DD, default is the real date")
    p.add_argument("--no-ai", action="store_true")
    p.add_argument("--out", default=os.path.join(HERE, "weekly_brief.md"))
    a = p.parse_args()
    read = lambda f: open(f, encoding="utf-8-sig").read() if f and os.path.exists(f) else ""
    res = R.radar(read(a.tools), read(a.inbox), date.fromisoformat(a.today) if a.today else None, not a.no_ai)
    text = brief(res)
    open(a.out, "w", encoding="utf-8").write(text + "\n")
    if res["ai"]:
        json.dump(res, open(os.path.join(HERE, "data", "latest.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(text)

if __name__ == "__main__":
    main()
