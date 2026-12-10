"""Saved taste profiles for Surprise me: one file per name, `profiles/<slug>.json` on the gallery-data branch.

How a profile grows, following web/prototype.html:
- The first round's shaped flavor target (0-10) becomes the saved taste. After that, each new round counts 60%
  and the saved taste 40%.
- Each liked sandwich adds 5% weight, up to 30%, toward the average flavor profile of the liked sandwiches.
  That blend is the profile Claude and the menu match use.
Anyone who types the same name loads the same profile, and the files are public on GitHub.
"""
import base64
import json
import re
from datetime import datetime

import numpy as np
import requests

import gallery
from generator import DIMS

ROUND_WEIGHT = 0.6           # a new round vs. the saved taste
LIKE_STEP, LIKE_CAP = 0.05, 0.30


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")[:60] or "guest"


def blank(name):
    return {"name": name.strip(), "slug": slug(name), "base": None, "rounds": 0, "ing_ratings": {}, "likes": []}


def _path(doc_or_name):
    s = doc_or_name["slug"] if isinstance(doc_or_name, dict) else slug(doc_or_name)
    return f"profiles/{s}.json"


# Reading and writing profile files. These use only gallery.API, BRANCH, BAD_TOKEN and _headers, so they work
# even if a running app still holds an older copy of gallery.py (Streamlit can keep one in memory after an update).
def _get(path):
    """(bytes, sha) of a file on the branch, or (None, None) if it doesn't exist."""
    r = requests.get(f"{gallery.API}/{path}", params={"ref": gallery.BRANCH}, headers=gallery._headers(), timeout=30)
    if r.status_code == 401:   # a bad token shouldn't block reading a public repo
        r = requests.get(f"{gallery.API}/{path}", params={"ref": gallery.BRANCH},
                         headers=gallery._headers(auth=False), timeout=30)
    if r.status_code == 404:
        return None, None
    r.raise_for_status()
    body = r.json()
    return base64.b64decode(body["content"]), body["sha"]


def _put(path, data, message, sha=None):
    """Create the file, or replace it given the sha of the version being replaced. Returns the new sha."""
    body = {"message": message, "branch": gallery.BRANCH, "content": base64.b64encode(data).decode()}
    if sha:
        body["sha"] = sha
    r = requests.put(f"{gallery.API}/{path}", headers=gallery._headers(), timeout=30, json=body)
    if r.status_code == 401:
        raise RuntimeError(gallery.BAD_TOKEN)
    r.raise_for_status()
    return r.json()["content"]["sha"]


def load(name):
    """(profile, sha). A name with no saved profile gives a blank one and sha None."""
    data, sha = _get(_path(name))
    if data is None:
        return blank(name), None
    return {**blank(name), **json.loads(data)}, sha


def save(doc, sha):
    """Write the profile and return its new sha. If it changed elsewhere since it was loaded, this copy wins."""
    doc["updated"] = datetime.now().isoformat(timespec="seconds")
    body = json.dumps(doc, indent=2, ensure_ascii=False).encode()
    message = f"Profile {doc['slug']}"
    try:
        return _put(_path(doc), body, message, sha)
    except requests.HTTPError as e:
        if e.response is None or e.response.status_code not in (409, 422):   # 409/422: stale or missing sha
            raise
        _, latest = _get(_path(doc))
        return _put(_path(doc), body, message, latest)


# ---------------- the profile math (vectors are dicts of flavor -> 0-10) ----------------
def _vec(d):
    return np.array([float((d or {}).get(k) or 0) for k in DIMS])


def _dict(v):
    return {k: round(float(x), 1) for k, x in zip(DIMS, v)}


def blend_round(base, round_target):
    """The saved taste after a round: the round itself the first time, then 60% round + 40% saved."""
    if not base:
        return _dict(_vec(round_target))
    return _dict(ROUND_WEIGHT * _vec(round_target) + (1 - ROUND_WEIGHT) * _vec(base))


def like_weight(n_likes):
    return min(LIKE_CAP, LIKE_STEP * n_likes)


def effective(doc):
    """The saved taste with the liked sandwiches' weight added; None before the first round."""
    if not doc.get("base"):
        return None
    likes = [l for l in doc.get("likes", []) if l.get("profile")]
    if not likes:
        return dict(doc["base"])
    w = like_weight(len(likes))
    avg = np.mean([_vec(l["profile"]) for l in likes], axis=0)
    return _dict((1 - w) * _vec(doc["base"]) + w * avg)


def toggle_like(doc, entry):
    """Like the sandwich, or unlike it if it's already liked. Returns True if it's now liked."""
    before = len(doc["likes"])
    doc["likes"] = [l for l in doc["likes"] if l["id"] != entry["id"]]
    if len(doc["likes"]) < before:
        return False
    doc["likes"].append({**entry, "liked_at": datetime.now().isoformat(timespec="seconds")})
    return True
