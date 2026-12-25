"""Optional: commit changed files back to GitHub so data survives Streamlit Cloud restarts."""
import base64
import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import streamlit as st

from . import config as C


def secret(key, default=""):
    try:
        return st.secrets.get(key, default)
    except Exception:          # no secrets file at all
        return default


def enabled():
    return bool(secret("GITHUB_TOKEN") and secret("GITHUB_REPO"))


def push(path: Path):
    """Returns (ok, message). Does nothing when sync is not configured."""
    if not enabled():
        return True, ""
    path = Path(path)
    rel = urllib.parse.quote(path.relative_to(C.ROOT).as_posix())
    branch = secret("GITHUB_BRANCH", "main")
    url = f"https://api.github.com/repos/{secret('GITHUB_REPO')}/contents/{rel}"
    headers = {"Authorization": f"Bearer {secret('GITHUB_TOKEN')}",
               "Accept": "application/vnd.github+json"}
    try:
        sha = None
        try:
            req = urllib.request.Request(f"{url}?ref={urllib.parse.quote(branch)}", headers=headers)
            with urllib.request.urlopen(req, timeout=20) as res:
                sha = json.load(res)["sha"]
        except urllib.error.HTTPError as err:
            if err.code != 404:
                raise
        body = {"message": f"data: update {path.name}", "branch": branch,
                "content": base64.b64encode(path.read_bytes()).decode()}
        if sha:
            body["sha"] = sha
        req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers, method="PUT")
        with urllib.request.urlopen(req, timeout=30):
            pass
        return True, "Synced to GitHub."
    except Exception as err:
        return False, f"Saved in the app, but GitHub sync failed: {err}"
