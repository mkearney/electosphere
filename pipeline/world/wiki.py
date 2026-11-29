"""Small cached client for the Wikipedia API."""
import hashlib
import json
import os
import time

import requests

UA = "electosphere-data-builder/1.0 (https://github.com/mkearney/electosphere)"
API = "https://en.wikipedia.org/w/api.php"
CACHE = os.environ.get("WIKI_CACHE", os.path.join(os.path.dirname(__file__), "..", "..", ".cache", "wiki"))
os.makedirs(CACHE, exist_ok=True)

_s = requests.Session()
_s.headers["User-Agent"] = UA


def _get(params, method="get"):
    params = {**params, "format": "json", "formatversion": 2}
    key = hashlib.sha1(json.dumps(params, sort_keys=True).encode()).hexdigest()
    path = os.path.join(CACHE, key + ".json")
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    for attempt in range(6):
        try:
            if method == "post":
                r = _s.post(API, data=params, timeout=60)
            else:
                r = _s.get(API, params=params, timeout=60)
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(5 * (attempt + 1))
                continue
            r.raise_for_status()
            data = r.json()
            break
        except requests.RequestException:
            time.sleep(5 * (attempt + 1))
    else:
        raise RuntimeError(f"wiki request failed: {params}")
    with open(path, "w") as f:
        json.dump(data, f)
    time.sleep(0.25)
    return data


def wikitext(title):
    """Return (resolved_title, wikitext) following redirects, or (title, None)."""
    d = _get({"action": "parse", "page": title, "prop": "wikitext", "redirects": 1})
    if "error" in d:
        return title, None
    return d["parse"]["title"], d["parse"]["wikitext"]


def expand(texts, title="API"):
    """Expand a list of wikitext snippets in one request."""
    if not texts:
        return []
    sep = "\n@@@SEP@@@\n"
    out = []
    # chunk to keep requests reasonably sized
    chunk, size = [], 0
    chunks = []
    for t in texts:
        if size + len(t) > 6000 and chunk:
            chunks.append(chunk)
            chunk, size = [], 0
        chunk.append(t)
        size += len(t)
    if chunk:
        chunks.append(chunk)
    for c in chunks:
        d = _get({"action": "expandtemplates", "text": sep.join(c), "prop": "wikitext", "title": title}, method="post")
        parts = d.get("expandtemplates", {}).get("wikitext", "").split("@@@SEP@@@")
        parts = [p.strip("\n") for p in parts]
        if len(parts) != len(c):
            parts = (parts + [""] * len(c))[: len(c)]
        out.extend(parts)
    return out


def pageimages(titles):
    """Map title -> thumbnail url (for candidate portraits)."""
    out = {}
    titles = list(dict.fromkeys(t for t in titles if t))
    for i in range(0, len(titles), 40):
        d = _get({"action": "query", "titles": "|".join(titles[i : i + 40]), "prop": "pageimages",
                  "piprop": "thumbnail", "pithumbsize": 160, "redirects": 1})
        q = d.get("query", {})
        norm = {n["from"]: n["to"] for n in q.get("normalized", [])}
        redir = {n["from"]: n["to"] for n in q.get("redirects", [])}
        pages = {p["title"]: p for p in q.get("pages", [])}
        for t in titles[i : i + 40]:
            tt = redir.get(norm.get(t, t), norm.get(t, t))
            p = pages.get(tt)
            if p and "thumbnail" in p:
                out[t] = p["thumbnail"]["source"]
    return out
