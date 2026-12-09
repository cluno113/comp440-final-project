"""Public gallery of real surprise sandwiches, stored as files on this repo's `gallery-data` branch.

Each post is one commit of `entries/<id>.json`, plus `photos/<id>.jpg` if it has a photo. The branch is separate
from `main` so a post doesn't redeploy the app. Reading needs no token (the repo is public). Posting needs a
GitHub token with write access to the repo's contents: GITHUB_TOKEN in Streamlit Secrets or in `.env`.
To take a post down, delete its files on the `gallery-data` branch.
"""
import base64
import io
import json
import os
import uuid
from datetime import datetime

import requests

REPO = os.getenv("GALLERY_REPO", "cluno113/comp440-final-project")
BRANCH = os.getenv("GALLERY_BRANCH", "gallery-data")
API = f"https://api.github.com/repos/{REPO}/contents"
RAW = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}"
PHOTO_MAX_PX = 1280


BAD_TOKEN = ("GitHub rejected GITHUB_TOKEN (401 Bad credentials). Paste the token again in the app's Secrets, "
             "with no spaces or line breaks, or generate a new one if it expired.")


def _token():
    token = os.getenv("GITHUB_TOKEN")
    if not token:
        try:
            import streamlit as st
            token = st.secrets.get("GITHUB_TOKEN")
        except Exception:
            token = None
    return (token or "").strip() or None


def _headers(auth=True):
    h = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if auth and _token():   # also used for reads: unauthenticated API calls share a small per-IP limit on Streamlit Cloud
        h["Authorization"] = f"Bearer {_token()}"
    return h


def can_post():
    return bool(_token())


def prepare_photo(data):
    """Upright, shrunk JPEG bytes, so phone photos (HEIC included) display in any browser and keep the repo small."""
    from PIL import Image, ImageOps
    try:
        from pillow_heif import register_heif_opener
        register_heif_opener()
    except ImportError:
        pass
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    img.thumbnail((PHOTO_MAX_PX, PHOTO_MAX_PX))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=85)
    return out.getvalue()


def _put(path, data, message):
    r = requests.put(f"{API}/{path}", headers=_headers(), timeout=30, json={
        "message": message, "branch": BRANCH, "content": base64.b64encode(data).decode()})
    if r.status_code == 401:
        raise RuntimeError(BAD_TOKEN)
    r.raise_for_status()


def post(entry, photo_jpeg=None):
    """Commit one gallery entry (and its photo). Returns the entry id."""
    entry_id = f"{datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:6]}"
    entry = {"id": entry_id, "posted": datetime.now().isoformat(timespec="seconds"), **entry, "photo": ""}
    if photo_jpeg:
        entry["photo"] = f"photos/{entry_id}.jpg"
        _put(entry["photo"], photo_jpeg, f"Gallery photo {entry_id}")
    _put(f"entries/{entry_id}.json", json.dumps(entry, indent=2, ensure_ascii=False).encode(),
         f"Gallery entry {entry_id}")
    return entry_id


def load():
    """All entries, newest first, each with `photo_url` ("" if it has no photo)."""
    r = requests.get(f"{API}/entries", params={"ref": BRANCH}, headers=_headers(), timeout=30)
    if r.status_code == 401:   # a bad token shouldn't hide a public gallery: read without it
        r = requests.get(f"{API}/entries", params={"ref": BRANCH}, headers=_headers(auth=False), timeout=30)
    if r.status_code == 404:   # no posts yet
        return []
    r.raise_for_status()
    entries = []
    for f in r.json():
        if f["type"] == "file" and f["name"].endswith(".json"):
            try:
                e = requests.get(f["download_url"], timeout=30).json()
            except (requests.RequestException, ValueError):
                continue   # skip one unreadable entry rather than break the gallery
            e["photo_url"] = f"{RAW}/{e['photo']}" if e.get("photo") else ""
            entries.append(e)
    return sorted(entries, key=lambda e: e.get("id", ""), reverse=True)
