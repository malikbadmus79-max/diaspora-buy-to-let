"""Download HM Land Registry Price Paid files in parallel, resumable chunks.

Standard library only. Finished chunks are kept in <file>.parts/ so a rerun resumes.
Each finished file is checked against the S3 multipart ETag (MD5 of 8 MiB part MD5s).

Usage: python src/download_ppd.py [workers] [file ...]
"""
import hashlib
import json
import queue
import shutil
import sys
import threading
import time
import urllib.request
from pathlib import Path

BASE = "http://prod1.publicdata.landregistry.gov.uk.s3-website-eu-west-1.amazonaws.com/"
OUT = Path(__file__).resolve().parents[1] / "data" / "raw" / "ppd"
PART = 8 * 1024 * 1024  # S3 part size used by the publisher
CHUNK = PART // 8
MONTHLY = "pp-monthly-update-new-version.csv"
YEARS = [2024, 2025, 2026, 2023, 2022, 2021, 2020, 2019, 2018, 2017, 2016, 2015]
MAX_TRIES = 200


def s3_etag(path: Path, part: int = PART) -> str:
    digests = []
    with path.open("rb") as f:
        while block := f.read(part):
            digests.append(hashlib.md5(block).digest())
    return f"{hashlib.md5(b''.join(digests)).hexdigest()}-{len(digests)}"


def retry(fn):
    for attempt in range(MAX_TRIES):
        try:
            return fn()
        except OSError:
            if attempt == MAX_TRIES - 1:
                raise
            time.sleep(min(2 + attempt, 15))


def head(name: str) -> dict:
    req = urllib.request.Request(BASE + name, method="HEAD")
    with urllib.request.urlopen(req, timeout=30) as r:
        return {"file": name, "url": BASE + name, "bytes": int(r.headers["Content-Length"]),
                "etag": r.headers["ETag"].strip('"'), "last_modified": r.headers["Last-Modified"]}


def fetch(meta: dict, index: int) -> None:
    target = OUT / (meta["file"] + ".parts") / f"{index:05d}"
    if target.exists():
        return
    start = index * CHUNK
    end = min(start + CHUNK, meta["bytes"]) - 1

    def go():
        req = urllib.request.Request(meta["url"], headers={"Range": f"bytes={start}-{end}"})
        with urllib.request.urlopen(req, timeout=30) as r:
            if r.status != 206 or r.headers["ETag"].strip('"') != meta["etag"]:
                raise RuntimeError(f"{meta['file']}: source changed or range ignored")
            data = r.read()
        if len(data) != end - start + 1:
            raise OSError("short read")
        tmp = target.with_suffix(".tmp")
        tmp.write_bytes(data)
        tmp.replace(target)

    retry(go)


def finish(meta: dict) -> None:
    final, parts = OUT / meta["file"], OUT / (meta["file"] + ".parts")
    tmp = final.with_suffix(".joining")
    with tmp.open("wb") as out:
        for p in sorted(parts.glob("?????")):
            out.write(p.read_bytes())
    if tmp.stat().st_size != meta["bytes"] or s3_etag(tmp) != meta["etag"]:
        raise RuntimeError(f"{meta['file']}: checksum mismatch")
    tmp.replace(final)
    shutil.rmtree(parts)
    meta["downloaded_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    (OUT / (meta["file"] + ".meta.json")).write_text(json.dumps(meta, indent=1))
    print(time.strftime("%H:%M:%S"), "verified", meta["file"], meta["bytes"], flush=True)


def main() -> int:
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 16
    names = sys.argv[2:] or [MONTHLY] + [f"pp-{y}.csv" for y in YEARS]
    OUT.mkdir(parents=True, exist_ok=True)
    jobs: queue.Queue = queue.Queue()
    left, lock, errors = {}, threading.Lock(), []
    for name in names:
        if (OUT / (name + ".meta.json")).exists():
            continue
        meta = retry(lambda n=name: head(n))
        (OUT / (name + ".parts")).mkdir(exist_ok=True)
        chunks = -(-meta["bytes"] // CHUNK)
        left[name] = chunks
        for i in range(chunks):
            jobs.put((meta, i))

    def worker():
        while not errors:
            try:
                meta, i = jobs.get_nowait()
            except queue.Empty:
                return
            try:
                fetch(meta, i)
                with lock:
                    left[meta["file"]] -= 1
                    done = left[meta["file"]] == 0
                if done:
                    finish(meta)
            except Exception as e:  # stop everything; a rerun resumes
                errors.append(e)

    threads = [threading.Thread(target=worker) for _ in range(workers)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    if errors:
        print("FAILED", errors[0], flush=True)
        return 1
    print("ALL DONE", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
