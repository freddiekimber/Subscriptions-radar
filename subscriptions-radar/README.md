# Subscriptions radar

A weekly check of every software subscription a small company pays for: what renews when, who actually uses it, what it costs, and which ones need a decision before they renew without anyone looking.

Built for the Specter Founder's Associate challenge, Part 2, using the pack's `Part 2 - Tools.csv` and `Part 2 - Inbox.csv` (in `data/`).

## What it does

1. **Plain code works out the facts.** For each tool: notice deadline (renewal date minus notice period), seats used against paid, the yearly cost of unused seats, and risks such as an owner who has left, a single login, or a payment card about to expire. Each tool gets one status:

   | Status | Means |
   |---|---|
   | Notice missed | The notice date has passed, so it renews without a review |
   | Act now | Notice is due within 7 days |
   | At risk | Access or payment could fail (orphaned login, expiring card) |
   | Review due | Notice is due within 45 days |
   | Overlap | Another tool does the same job |
   | Underused | £300 a year or more goes on unused seats |
   | OK | Nothing to do |

2. **Inbox messages that name a tool are linked to it.** It matches exact names only, so "please make sure" is not the tool Make.
3. **One Claude call writes the weekly summary** and, for every tool that needs a decision, a recommendation (Cancel, Cut seats, Consolidate, Fix access, Check first or Keep) plus a short note to the tool's owner.
4. **The AI's answer is checked before it is shown.** Unknown tools, impossible seat counts, missing recommendations and any £ figure that isn't in the data are flagged on the page, not trusted.

Nothing is ever cancelled, bought or sent. Every action needs a person.

## Use it

**On the web:** open the Vercel link. "Write a fresh summary" runs the AI step; "Download the raw output" saves exactly what came back. Add `?today=2027-02-01` to the address to see the radar on another date.

**On your own computer** (Python 3.9 or later, nothing to install):

```
export ANTHROPIC_API_KEY=your-key        # optional; without it you get everything except the AI summary
python radar_cli.py --today 2027-01-18   # writes weekly_brief.md and data/latest.json
python dev_server.py                     # the web page at http://localhost:8000
python test_radar.py                     # 12 tests, no key needed
```

## Put it online (GitHub and Vercel, about 5 minutes)

1. Put this folder in a GitHub repository.
2. In Vercel, choose Add New, then Project, and import that repository. Leave every setting as it is.
3. Under Environment Variables add `ANTHROPIC_API_KEY` with your key, then Deploy.

The key stays on Vercel's server. The page never sees it.

## How we know it works

`test_radar.py` checks it against the calls made by hand on Monday 18 January: Apollo's notice due that day, Typeform renewing on the Wednesday with nobody using it, the AWS card expiring, Zapier's only login belonging to someone who left, the two meeting notes tools, and the totals (£187,124 a year, £18,112 on unused seats). It then runs on a later date and on a made-up sheet it has never seen, and feeds the AI step a deliberately wrong answer from a fake API to prove the checks catch it.

## What it doesn't do (yet)

- Read a live inbox or billing system: it reads the two CSV files.
- Remember decisions between weeks: each run starts from the sheet.
- Run itself every Monday: the next step is a weekly Vercel cron that posts the summary to Slack.
- Track hiring, which slipped in the same pack (Noor, Aisha, Leila). That is the obvious second radar.
