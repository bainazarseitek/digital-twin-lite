"""Data connectors: pull the plant's spreadsheets from where they already live, on a schedule.

Supported today: a Google Sheets link (shared as "anyone with the link can view") and any public https link to an
.xlsx or .csv file. Every pull goes through the same importer and checks as an upload, and is recorded with its
time and outcome. Read-only by design: a connector never writes back.

Safety: https only; the host must resolve to a public address (no localhost or private networks, so a link cannot
be used to probe the plant's own network); at most 10 MB; 20 s timeout; redirects are checked the same way.
"""
from __future__ import annotations

import ipaddress
import re
import socket
import urllib.parse
import urllib.request
from datetime import datetime

MAX_BYTES = 10 * 1024 * 1024
TIMEOUT_S = 20
EVERY = {"manual": 0, "15min": 15, "hourly": 60, "daily": 1440}
GSHEET = re.compile(r"^https://docs\.google\.com/spreadsheets/d/([A-Za-z0-9_-]{20,100})")


class ConnectorError(ValueError):
    pass


def normalise(url: str) -> tuple[str, str, str]:
    """Return (download url, kind, file name) for a link the person pasted."""
    url = str(url or "").strip()[:2000]
    if m := GSHEET.match(url):
        sid = m.group(1)
        return (f"https://docs.google.com/spreadsheets/d/{sid}/export?format=xlsx", "google_sheets",
                f"google-sheet-{sid[:8]}.xlsx")
    p = urllib.parse.urlparse(url)
    if p.scheme != "https" or not p.hostname:
        raise ConnectorError("Use an https link: a Google Sheets link, or a link to an .xlsx or .csv file")
    name = p.path.rsplit("/", 1)[-1] or "data"
    if not name.lower().endswith((".xlsx", ".csv")):
        raise ConnectorError("The link must point to an .xlsx or .csv file, or be a Google Sheets link")
    return url, "file_link", name


def _public(host: str) -> None:
    try:
        infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
    except OSError:
        raise ConnectorError(f"Cannot resolve {host}") from None
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if not ip.is_global:
            raise ConnectorError("Links to local or private network addresses are not allowed")


class _CheckedRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        p = urllib.parse.urlparse(newurl)
        if p.scheme != "https" or not p.hostname:
            raise ConnectorError("The link redirected to a non-https address")
        _public(p.hostname)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url: str) -> bytes:
    """Download with the checks above. Replaced in tests."""
    _public(urllib.parse.urlparse(url).hostname or "")
    opener = urllib.request.build_opener(_CheckedRedirect())
    req = urllib.request.Request(url, headers={"User-Agent": "QazTwin-Lite-connector"})
    try:
        with opener.open(req, timeout=TIMEOUT_S) as r:
            data = r.read(MAX_BYTES + 1)
            ctype = r.headers.get("Content-Type", "")
    except ConnectorError:
        raise
    except Exception as e:
        raise ConnectorError(f"Download failed: {type(e).__name__}") from None
    if len(data) > MAX_BYTES:
        raise ConnectorError("The file is larger than 10 MB")
    if "text/html" in ctype:
        raise ConnectorError("The link opened a web page, not a file. For Google Sheets, share it as "
                             "\"Anyone with the link can view\".")
    return data


def due(conn: dict, now: datetime) -> bool:
    every = EVERY.get(conn.get("every", "manual"), 0)
    if not every:
        return False
    last = conn.get("last_sync")
    if not last:
        return True
    return (now - datetime.fromisoformat(last)).total_seconds() >= every * 60
