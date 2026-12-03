"""Jellyfin -> Telegram notifier with per-series batching and posters.

Jellyfin's Webhook plugin POSTs one JSON event per ItemAdded. Episodes are
buffered per series until no new episode arrives for QUIET_SECONDS (or
MAX_WAIT_SECONDS have passed), then a single sendPhoto is sent with the
series poster and a compact episode list. Movies are sent the same way,
one per item. Posters are fetched from Jellyfin inside the cluster and
uploaded to Telegram, so Jellyfin doesn't need to be publicly reachable.

Stdlib only: runs on a plain python image with the script mounted from a
ConfigMap.
"""

import html
import json
import logging
import os
import threading
import time
import urllib.error
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
JELLYFIN_URL = os.environ.get("JELLYFIN_URL", "http://jellyfin:8096").rstrip("/")
JELLYFIN_PUBLIC_URL = os.environ.get("JELLYFIN_PUBLIC_URL", "").rstrip("/")
QUIET_SECONDS = int(os.environ.get("QUIET_SECONDS", "180"))
MAX_WAIT_SECONDS = int(os.environ.get("MAX_WAIT_SECONDS", "1800"))
PORT = int(os.environ.get("PORT", "8080"))

CAPTION_LIMIT = 1024  # Telegram limit for photo captions
OVERVIEW_LIMIT = 350

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("notifier")

_lock = threading.Lock()
_pending: dict[str, dict] = {}  # key -> {"first": ts, "last": ts, "events": [..]}


# ---------------------------------------------------------------- formatting

def _int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _truncate(text: str, limit: int) -> str:
    text = (text or "").strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def _ranges(nums: list[int]) -> str:
    """[1,2,3,5,7,8] -> 'E01–E03, E05, E07–E08'"""
    nums = sorted(set(nums))
    out, start, prev = [], None, None
    for n in nums + [None]:
        if start is None:
            start = prev = n
        elif n is not None and n == prev + 1:
            prev = n
        else:
            out.append(f"E{start:02d}" if start == prev else f"E{start:02d}–E{prev:02d}")
            start = prev = n
    return ", ".join(out)


def _year(ev) -> str:
    y = _int(ev.get("Year"))
    return f" ({y})" if y else ""


def _link(item_id: str) -> str:
    if not JELLYFIN_PUBLIC_URL or not item_id:
        return ""
    return f'\n\n<a href="{JELLYFIN_PUBLIC_URL}/web/#/details?id={item_id}">Apri in Jellyfin</a>'


def format_movie(ev) -> str:
    title = html.escape(ev.get("Name") or "?")
    overview = html.escape(_truncate(ev.get("Overview"), OVERVIEW_LIMIT))
    caption = f"🎬 <b>Nuovo film</b>\n<b>{title}</b>{_year(ev)}"
    if overview:
        caption += f"\n\n{overview}"
    return caption + _link(ev.get("ItemId"))


def format_episodes(events: list[dict]) -> str:
    first = events[0]
    series = html.escape(first.get("SeriesName") or "?")
    by_season: dict[int, list[int]] = {}
    for ev in events:
        s, e = _int(ev.get("SeasonNumber")), _int(ev.get("EpisodeNumber"))
        if s is not None and e is not None:
            by_season.setdefault(s, []).append(e)
    unique = {(s, e) for s, eps in by_season.items() for e in eps}
    count = len(unique) or len(events)

    if count == 1:
        ev = events[0]
        s, e = _int(ev.get("SeasonNumber")), _int(ev.get("EpisodeNumber"))
        code = f"S{s:02d}E{e:02d}" if s is not None and e is not None else ""
        name = html.escape(ev.get("Name") or "")
        caption = f"📺 <b>Nuovo episodio</b>\n<b>{series}</b>{_year(ev)}"
        if code:
            caption += f" — {code}"
        if name:
            caption += f"\n<i>{name}</i>"
        overview = html.escape(_truncate(ev.get("Overview"), OVERVIEW_LIMIT))
        if overview:
            caption += f"\n\n{overview}"
    else:
        caption = f"📺 <b>{count} nuovi episodi</b>\n<b>{series}</b>{_year(first)}\n"
        for s in sorted(by_season):
            caption += f"\nStagione {s}: {_ranges(by_season[s])}"
    series_id = first.get("SeriesId") or first.get("ItemId")
    return caption + _link(series_id)


# ---------------------------------------------------------------- telegram

def fetch_image(item_id: str) -> bytes | None:
    if not item_id:
        return None
    url = f"{JELLYFIN_URL}/Items/{item_id}/Images/Primary?maxWidth=800&quality=85"
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            return r.read()
    except (urllib.error.URLError, TimeoutError) as e:
        log.warning("image fetch failed for %s: %s", item_id, e)
        return None


def _post_multipart(method: str, fields: dict, file_field: str, file_bytes: bytes):
    boundary = uuid.uuid4().hex
    body = bytearray()
    for k, v in fields.items():
        body += (
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n"
        ).encode()
    body += (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"{file_field}\"; "
        f"filename=\"poster.jpg\"\r\nContent-Type: image/jpeg\r\n\r\n"
    ).encode()
    body += file_bytes + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{BOT_TOKEN}/{method}",
        data=bytes(body),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def _post_json(method: str, payload: dict):
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{BOT_TOKEN}/{method}",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def send(caption: str, image_item_id: str):
    caption = _truncate(caption, CAPTION_LIMIT)
    image = fetch_image(image_item_id)
    try:
        if image:
            _post_multipart(
                "sendPhoto",
                {"chat_id": CHAT_ID, "caption": caption, "parse_mode": "HTML"},
                "photo",
                image,
            )
        else:
            _post_json(
                "sendMessage",
                {
                    "chat_id": CHAT_ID,
                    "text": caption,
                    "parse_mode": "HTML",
                    "disable_web_page_preview": True,
                },
            )
    except urllib.error.HTTPError as e:
        log.error("telegram error %s: %s", e.code, e.read().decode(errors="replace"))
    except (urllib.error.URLError, TimeoutError) as e:
        log.error("telegram unreachable: %s", e)


# ---------------------------------------------------------------- batching

def enqueue(ev: dict):
    item_type = ev.get("ItemType")
    if item_type == "Episode":
        key = "series:" + (ev.get("SeriesId") or ev.get("SeriesName") or "?")
    elif item_type == "Movie":
        key = "movie:" + (ev.get("ItemId") or ev.get("Name") or "?")
    else:
        log.info("ignoring %s %s", item_type, ev.get("Name"))
        return
    now = time.monotonic()
    with _lock:
        entry = _pending.setdefault(key, {"first": now, "events": []})
        entry["last"] = now
        entry["events"].append(ev)
    log.info("queued %s (%s): %s", item_type, key, ev.get("Name"))


def flush_loop():
    while True:
        time.sleep(10)
        now = time.monotonic()
        ready = []
        with _lock:
            for key, entry in list(_pending.items()):
                if now - entry["last"] >= QUIET_SECONDS or now - entry["first"] >= MAX_WAIT_SECONDS:
                    ready.append((key, _pending.pop(key)))
        for key, entry in ready:
            events = entry["events"]
            try:
                if key.startswith("movie:"):
                    ev = events[-1]
                    send(format_movie(ev), ev.get("ItemId"))
                else:
                    first = events[0]
                    poster = first.get("SeriesId") or first.get("ItemId")
                    send(format_episodes(events), poster)
                log.info("sent %s (%d events)", key, len(events))
            except Exception:  # never let one bad batch kill the loop
                log.exception("failed to send %s", key)


# ---------------------------------------------------------------- http

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200 if self.path == "/healthz" else 404)
        self.end_headers()

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length)
        try:
            ev = json.loads(raw)
        except json.JSONDecodeError:
            log.warning("bad payload: %r", raw[:200])
            self.send_response(400)
            self.end_headers()
            return
        if ev.get("NotificationType") in (None, "ItemAdded"):
            enqueue(ev)
        self.send_response(204)
        self.end_headers()

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    threading.Thread(target=flush_loop, daemon=True).start()
    log.info("listening on :%d (quiet=%ss, max=%ss)", PORT, QUIET_SECONDS, MAX_WAIT_SECONDS)
    ThreadingHTTPServer(("", PORT), Handler).serve_forever()
