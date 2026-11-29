"""Logged, checksummed downloader.

Every request is appended to data/raw/download_log.csv with URL, HTTP status,
UTC time, local file and SHA-256. Raw responses are saved byte-for-byte,
never modified.
"""
from __future__ import annotations

import csv
import hashlib
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
LOG = RAW / "download_log.csv"
FIELDS = ["utc_time", "source", "url", "http_status", "local_file", "bytes", "sha256"]
HEADERS = {"User-Agent": "green-credit-hackathon-research/0.1 (python-requests)"}


def _log(row: dict) -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    new = not LOG.exists()
    with LOG.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)


def fetch(url: str, source: str, filename: str, *, retries: int = 3,
          timeout: int = 120, skip_existing: bool = True) -> Path | None:
    """Download url to data/raw/<source>/<filename>. Returns path or None on failure."""
    dest = RAW / source / filename
    dest.parent.mkdir(parents=True, exist_ok=True)
    if skip_existing and dest.exists() and dest.stat().st_size > 0:
        return dest
    status, content = None, b""
    for attempt in range(retries):
        try:
            r = requests.get(url, headers=HEADERS, timeout=timeout)
            status, content = r.status_code, r.content
        except requests.RequestException as e:  # network error
            status, content = f"ERROR:{type(e).__name__}", b""
        _log({
            "utc_time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "source": source, "url": url, "http_status": status,
            "local_file": str(dest.relative_to(ROOT)) if status == 200 else "",
            "bytes": len(content),
            "sha256": hashlib.sha256(content).hexdigest() if status == 200 else "",
        })
        if status == 200:
            dest.write_bytes(content)
            return dest
        if isinstance(status, int) and status in (400, 404):
            return None  # not retryable
        time.sleep(2 * (attempt + 1))
    return None


def write_checksums() -> Path:
    """Write data/raw/SHA256SUMS covering every raw file."""
    out = RAW / "SHA256SUMS"
    lines = []
    for p in sorted(RAW.rglob("*")):
        if p.is_file() and p.name not in ("SHA256SUMS", "download_log.csv"):
            lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(RAW)}")
    out.write_text("\n".join(lines) + "\n")
    return out


def fetch_curl(url: str, source: str, filename: str, *, timeout: int = 300,
               skip_existing: bool = True, delay: float = 10.0) -> Path | None:
    """Download with the system curl (its own default User-Agent, no spoofing).

    Used for hosts that refuse python-requests but serve curl, e.g.
    openknowledge.fao.org; `delay` honours that site's robots.txt Crawl-delay.
    """
    import subprocess
    dest = RAW / source / filename
    dest.parent.mkdir(parents=True, exist_ok=True)
    if skip_existing and dest.exists() and dest.stat().st_size > 0:
        return dest
    time.sleep(delay)
    tmp = dest.with_suffix(dest.suffix + ".part")
    res = subprocess.run(["curl", "-sL", "--max-time", str(timeout), "-o", str(tmp),
                          "-w", "%{http_code}", url], capture_output=True, text=True)
    status = int(res.stdout) if res.stdout.isdigit() else f"ERROR:curl{res.returncode}"
    content = tmp.read_bytes() if tmp.exists() else b""
    ok = status == 200 and len(content) > 0
    _log({
        "utc_time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": source, "url": url, "http_status": status,
        "local_file": str(dest.relative_to(ROOT)) if ok else "",
        "bytes": len(content), "sha256": hashlib.sha256(content).hexdigest() if ok else "",
    })
    if ok:
        tmp.rename(dest)
        return dest
    tmp.unlink(missing_ok=True)
    return None
