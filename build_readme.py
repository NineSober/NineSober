#!/usr/bin/env python3
"""Refresh the 'Latest releases' block of the profile README.

Collects the newest published release of each public, non-fork repo owned
by NineSober and rewrites the marked block in README.md. Stdlib only.
"""
import json
import os
import re
import urllib.request
from datetime import datetime

USER = "NineSober"
API = "https://api.github.com"
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
START = "<!-- releases:start -->"
END = "<!-- releases:end -->"


def get(path):
    req = urllib.request.Request(API + path, headers={
        "Accept": "application/vnd.github+json",
        **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}),
    })
    with urllib.request.urlopen(req) as resp:
        return json.load(resp)


def main():
    repos = get(f"/users/{USER}/repos?per_page=100&type=owner")
    entries = []
    for repo in repos:
        if repo["fork"] or repo["archived"] or repo["name"] == USER:
            continue
        releases = get(f"/repos/{USER}/{repo['name']}/releases?per_page=1")
        if not releases:
            continue
        rel = releases[0]
        when = datetime.fromisoformat(rel["published_at"].replace("Z", "+00:00"))
        entries.append((when, repo["name"], rel["tag_name"], rel["html_url"]))
    entries.sort(reverse=True)
    lines = [
        f"- [{name} {tag}]({url}) · {when.strftime('%d %b %Y')}"
        for when, name, tag, url in entries[:5]
    ] or ["- Nothing released yet."]
    block = START + "\n" + "\n".join(lines) + "\n" + END

    with open("README.md", encoding="utf-8") as fh:
        readme = fh.read()
    updated, n = re.subn(re.escape(START) + r".*?" + re.escape(END), block, readme, flags=re.S)
    if n != 1:
        raise SystemExit("release markers not found in README.md")
    if updated != readme:
        with open("README.md", "w", encoding="utf-8") as fh:
            fh.write(updated)
        print("README updated")
    else:
        print("README unchanged")


if __name__ == "__main__":
    main()
