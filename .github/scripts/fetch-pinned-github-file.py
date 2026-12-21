#!/usr/bin/env python3
"""Fetch a file from an immutable GitHub commit through the Contents API."""
import argparse
import base64
import json
import os
import pathlib
import urllib.request

p = argparse.ArgumentParser()
p.add_argument("repository")
p.add_argument("ref")
p.add_argument("path")
p.add_argument("output")
p.add_argument("--contains", action="append", default=[])
a = p.parse_args()
url = "https://api.github.com/repos/{}/contents/{}?ref={}".format(
    a.repository, a.path, a.ref
)
headers = {
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
    "User-Agent": "SynThinkV1-build-audit",
}
token = os.environ.get("GITHUB_TOKEN")
if token:
    headers["Authorization"] = "Bearer " + token
req = urllib.request.Request(url, headers=headers)
with urllib.request.urlopen(req, timeout=30) as response:
    payload = json.load(response)
if payload.get("type") != "file" or payload.get("encoding") != "base64":
    raise SystemExit("GitHub API did not return a base64 file payload")
data = base64.b64decode(payload["content"], validate=False)
if not data:
    raise SystemExit("Fetched file is empty")
for needle in a.contains:
    if needle.encode() not in data:
        raise SystemExit("Fetched file is missing required marker: " + needle)
out = pathlib.Path(a.output)
out.parent.mkdir(parents=True, exist_ok=True)
out.write_bytes(data)
print("PASS: fetched {}@{}:{} ({} bytes, blob {})".format(
    a.repository, a.ref, a.path, len(data), payload.get("sha", "unknown")
))
