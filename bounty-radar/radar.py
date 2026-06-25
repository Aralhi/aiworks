#!/usr/bin/env python3
"""
Bounty Radar — scan open-source bounties and rank them by "winnability".

Discovery sources (auto-detected by network access):
  1. GitHub public search API  (always works: github.com / api.github.com)
  2. Algora API                (only when network access = Full / Custom incl. algora.io)

Most high-value Algora bounties do NOT put the $ amount in the GitHub issue
title — it lives on algora.io. So in a "Trusted"-network session this script
only sees the subset of bounties that encode "[$amount]" in the title/labels.
Run it from a Full-network session to get the rich Algora data.

Usage:
    python3 radar.py                 # human-readable ranked table
    python3 radar.py --json out.json # also dump raw results as JSON
    GITHUB_TOKEN=ghp_xxx python3 radar.py   # higher API rate limits

No third-party deps — stdlib only.
"""
import json, os, re, sys, time, urllib.request, urllib.parse, urllib.error

GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")

# Repos that farm the "bounty" label for engagement / are honeypots, not real payouts.
SPAM_SUBSTR = ("securebananalabs", "agent-playground", "oss-hunter", "livefire",
               "ctf-", "honeypot", "test-bounty")

AMOUNT_RE = re.compile(r'\$\s?([0-9][0-9,]{1,7})')

# GitHub search markers that real bounty programs use.
GH_QUERIES = [
    'in:title "[$" state:open is:issue archived:false sort:created-desc',
    'in:title bounty "$" state:open is:issue archived:false',
    'label:"💎 Bounty" state:open is:issue archived:false',
    'label:bounty "$" state:open is:issue archived:false sort:created-desc',
]

# Candidate Algora endpoints — verify/adjust in a Full-network session.
ALGORA_URLS = [
    "https://algora.io/api/bounties?status=open&limit=100",
    "https://console.algora.io/api/bounties?status=open",
]


def _get(url, accept="application/vnd.github+json"):
    headers = {"User-Agent": "bounty-radar", "Accept": accept}
    if GITHUB_TOKEN and "github.com" in url:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def parse_amount(text):
    amts = [int(a.replace(",", "")) for a in AMOUNT_RE.findall(text)]
    return max(amts) if amts else 0


def scan_github():
    seen = {}
    for q in GH_QUERIES:
        url = "https://api.github.com/search/issues?" + urllib.parse.urlencode(
            {"q": q, "order": "desc", "per_page": 50})
        try:
            data = _get(url)
        except urllib.error.HTTPError as e:
            print(f"  [github] {e.code} on query: {q[:40]}…", file=sys.stderr)
            time.sleep(3)
            continue
        except Exception as e:
            print(f"  [github] {type(e).__name__}: {e}", file=sys.stderr)
            continue
        for it in data.get("items", []):
            repo = it["repository_url"].split("/repos/")[-1]
            if any(s in repo.lower() for s in SPAM_SUBSTR):
                continue
            url_ = it["html_url"]
            if url_ in seen:
                continue
            labels = " ".join(l["name"] for l in it.get("labels", []))
            seen[url_] = {
                "source": "github",
                "amount": parse_amount(it["title"] + " " + labels),
                "repo": repo,
                "number": it["number"],
                "title": it["title"][:100],
                "comments": it.get("comments", 0),
                "created": it["created_at"][:10],
                "updated": it["updated_at"][:10],
                "url": url_,
                "labels": labels[:80],
            }
        time.sleep(2)  # respect unauthenticated 10 req/min search limit
    return list(seen.values())


def scan_algora():
    for url in ALGORA_URLS:
        try:
            data = _get(url, accept="application/json")
        except Exception:
            continue
        items = data.get("items") or data.get("bounties") or data
        if not isinstance(items, list):
            continue
        out = []
        for b in items:
            try:
                out.append({
                    "source": "algora",
                    "amount": int(b.get("amount", {}).get("amount", 0)) // 100
                              if isinstance(b.get("amount"), dict) else int(b.get("amount", 0)),
                    "repo": b.get("repo_full_name") or b.get("repo", ""),
                    "number": b.get("number", 0),
                    "title": (b.get("title") or "")[:100],
                    "comments": b.get("attempt_count", 0),
                    "created": (b.get("created_at") or "")[:10],
                    "updated": (b.get("updated_at") or "")[:10],
                    "url": b.get("url", ""),
                    "labels": "",
                })
            except Exception:
                continue
        if out:
            return out
    print("  [algora] unreachable (need Full/Custom network incl. algora.io)", file=sys.stderr)
    return []


def winnability(b):
    """Higher = better bet. Rewards fresh + paid + low-competition issues."""
    score = 0
    c = b["comments"]
    if c <= 2:      score += 50      # nobody's grabbed it yet
    elif c <= 8:    score += 25
    elif c <= 20:   score += 5
    else:           score -= 20      # swarmed; AI drive-by rarely wins
    if b["amount"] >= 1000: score += 30
    elif b["amount"] >= 200: score += 20
    elif b["amount"] >= 50:  score += 10
    return score


def main():
    print("Scanning GitHub for open bounties…", file=sys.stderr)
    rows = scan_github()
    rows += scan_algora()

    # dedupe by url
    uniq = {r["url"]: r for r in rows if r["url"]}
    rows = list(uniq.values())
    for r in rows:
        r["score"] = winnability(r)

    # GitHub-title search is noisy (many issues just say "bounty" as a feature
    # word). Keep GitHub rows only when a real $ amount was parsed; keep all
    # Algora rows (their amount is authoritative even if 0 here).
    rows = [r for r in rows if r["source"] == "algora" or r["amount"] > 0]

    rows.sort(key=lambda r: (-r["score"], -r["amount"]))

    if "--json" in sys.argv:
        path = sys.argv[sys.argv.index("--json") + 1]
        with open(path, "w") as f:
            json.dump(rows, f, indent=2, ensure_ascii=False)
        print(f"Wrote {len(rows)} rows -> {path}", file=sys.stderr)

    print(f"\n{'SCORE':>5} {'$':>6} {'COMP':>6}  {'CREATED':<10} REPO#ISSUE")
    print("-" * 78)
    for r in rows[:30]:
        comp = "FRESH" if r["comments"] <= 2 else (f"{r['comments']}c")
        amt = f"${r['amount']}" if r["amount"] else "?"
        flag = "🟢" if r["score"] >= 60 else ("🟡" if r["score"] >= 30 else "🔴")
        print(f"{flag}{r['score']:>4} {amt:>6} {comp:>6}  {r['created']:<10} "
              f"{r['repo']}#{r['number']}")
        print(f"        {r['title']}")
    print(f"\n{len(rows)} bounties total. 🟢=good bet  🟡=maybe  🔴=swarmed/low-value")


if __name__ == "__main__":
    main()
