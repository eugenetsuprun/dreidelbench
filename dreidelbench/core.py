"""Local collection, provenance, scoring, and reporting."""

import csv
from contextlib import contextmanager
import hashlib
import io
from itertools import islice
import json
import math
import os
from pathlib import Path
import plistlib
import random
import re
import secrets
import sqlite3
import subprocess
import sys
from datetime import date, datetime, timezone
from urllib.parse import urlparse

from . import CRITERIA, PROMPT, RUBRIC_VERSION

MAX_BYTES = 40 * 1024 * 1024
UNSET = object()
DOMAINS = {
    "chatgpt.com": "ChatGPT", "chat.openai.com": "ChatGPT",
    "gemini.google.com": "Gemini", "copilot.microsoft.com": "Copilot",
    "grok.com": "Grok", "meta.ai": "Meta AI",
}


def now():
    return datetime.now(timezone.utc).isoformat()


def text_field(value, name, limit, required=False):
    if not isinstance(value, str) or len(value) > limit or (required and not value.strip()):
        raise ValueError(f"{name} must be {'nonempty ' if required else ''}text, up to {limit} characters")
    if any(ord(c) < 32 and c not in "\n\t" for c in value):
        raise ValueError(f"{name} contains invalid control characters")
    return value.strip()


def image_type(data):
    # Restrict serving to raster formats; SVG and HTML never enter the dataset.
    if data.startswith(b"\x89PNG\r\n\x1a\n") and b"IHDR" in data[:32] and b"IEND" in data[-32:]:
        return "image/png"
    if data.startswith(b"\xff\xd8\xff") and data.endswith(b"\xff\xd9"):
        return "image/jpeg"
    if data[:6] in (b"GIF87a", b"GIF89a") and data.endswith(b";"):
        return "image/gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    raise ValueError("Not a supported image (PNG, JPEG, WebP, GIF), or file is incomplete")


def read_image(path):
    path = Path(path).expanduser()
    if path.is_symlink():
        raise ValueError("Symbolic links are skipped")
    if not path.is_file():
        raise ValueError("Image file does not exist")
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Image exceeds the 40 MB limit")
    return data, image_type(data)


def attribution(path):
    """Origin URLs are evidence, not proof of authorship or a generation date."""
    evidence, origins = [], []
    try:
        if hasattr(os, "getxattr"):
            raw = os.getxattr(path, "com.apple.metadata:kMDItemWhereFroms")
        elif sys.platform == "darwin":
            result = subprocess.run(["/usr/bin/xattr", "-px", "com.apple.metadata:kMDItemWhereFroms", str(Path(path).absolute())],
                                    capture_output=True, timeout=3, check=False)
            raw = bytes.fromhex(result.stdout.decode())
        else:
            raw = b""
        parsed = plistlib.loads(raw)
        if isinstance(parsed, list):
            origins = [x for x in parsed if isinstance(x, str)]
    except (OSError, ValueError, plistlib.InvalidFileException, AttributeError, subprocess.TimeoutExpired):
        pass
    candidates = set()
    for url in origins:
        try:
            parsed_url = urlparse(url)
            if parsed_url.scheme not in ("http", "https"):
                continue
            host = (parsed_url.hostname or "").lower()
        except ValueError:
            continue
        for domain, provider in DOMAINS.items():
            if host == domain or host.endswith("." + domain):
                candidates.add(provider)
                evidence.append({"method": "download_origin", "provider": provider, "host": host})
    name = Path(path).name
    hints = []
    for pattern, provider in ((r"^Gemini_Generated_Image_", "Gemini"),
                              (r"^ChatGPT Image[ _-]", "ChatGPT")):
        if re.match(pattern, name, re.I):
            hints.append(provider)
            evidence.append({"method": "filename_hint", "provider": provider})
    all_candidates = candidates | set(hints)
    provider = next(iter(all_candidates)) if len(all_candidates) == 1 else None
    confirmed = bool(provider and provider in candidates)
    return {"provider": provider, "confirmed": confirmed, "evidence": evidence,
            "origins": origins, "note": "Source inference is not a verified content credential."}


class Store:
    def __init__(self, root):
        self.root = Path(root).expanduser().resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.images = self.root / "originals"
        self.images.mkdir(exist_ok=True)
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS samples (
                  id TEXT PRIMARY KEY, sha256 TEXT UNIQUE NOT NULL,
                  original_name TEXT NOT NULL, source_path TEXT NOT NULL,
                  mime TEXT NOT NULL, provider TEXT, confirmed INTEGER NOT NULL,
                  provenance TEXT NOT NULL, imported_at TEXT NOT NULL,
                  generation_date TEXT, tier TEXT NOT NULL, model TEXT NOT NULL,
                  batch TEXT NOT NULL, prompt TEXT NOT NULL,
                  review_order REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS reviews (
                  seq INTEGER PRIMARY KEY AUTOINCREMENT,
                  sample_id TEXT NOT NULL REFERENCES samples(id),
                  criteria TEXT NOT NULL, verdict TEXT NOT NULL,
                  note TEXT NOT NULL, reviewer TEXT NOT NULL,
                  rubric TEXT NOT NULL, created_at TEXT NOT NULL,
                  undone INTEGER NOT NULL DEFAULT 0);
                CREATE TABLE IF NOT EXISTS attributions (
                  seq INTEGER PRIMARY KEY AUTOINCREMENT,
                  sample_id TEXT NOT NULL REFERENCES samples(id),
                  previous_provider TEXT, provider TEXT NOT NULL,
                  created_at TEXT NOT NULL);
            """)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.root / "benchmark.sqlite3", timeout=20)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    def scan(self, source):
        if isinstance(source, os.PathLike):
            source = os.fspath(source)
        text_field(source, "Path", 4096, required=True)
        path = Path(source).expanduser()
        if not path.exists():
            raise ValueError("Path does not exist")
        if path.is_symlink():
            raise ValueError("Choose a real file or directory, not a symbolic link")
        paths = sorted(islice(path.iterdir(), 5001)) if path.is_dir() else [path]
        if len(paths) > 5000:
            raise ValueError("Choose a smaller directory (at most 5,000 entries)")
        rows, errors = [], []
        with self.connect() as db:
            known = {row[0] for row in db.execute("SELECT sha256 FROM samples")}
        for item in paths:
            if item.is_dir() or item.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp", ".gif"}:
                continue
            try:
                if self.root == item.resolve() or self.root in item.resolve().parents:
                    continue
                data, mime = read_image(item)
                digest = hashlib.sha256(data).hexdigest()
                rows.append({"path": str(item.absolute()), "name": item.name,
                             "sha256": digest, "mime": mime, "duplicate": digest in known,
                             "attribution": attribution(item)})
                known.add(digest)
            except (ValueError, OSError) as exc:
                errors.append({"name": item.name, "error": str(exc)})
        return {"files": rows, "errors": errors}

    def import_files(self, files, batch="", generation_date=None, tier="Free", model="Default (not recorded)"):
        if not isinstance(files, list) or not 1 <= len(files) <= 500:
            raise ValueError("Select between 1 and 500 files")
        batch = text_field(batch, "Batch", 120)
        tier = text_field(tier, "Tier", 80, required=True)
        model = text_field(model, "Model", 120, required=True)
        if generation_date is not None and not isinstance(generation_date, str):
            raise ValueError("Generation date must be YYYY-MM-DD text")
        if generation_date:
            parsed = date.fromisoformat(generation_date)
            if parsed > date.today():
                raise ValueError("Generation date cannot be in the future")
        result = {"imported": 0, "duplicates": 0, "errors": []}
        for file in files:
            try:
                if not isinstance(file, dict):
                    raise ValueError("Each selected file must have a path and SHA-256 digest")
                text_field(file.get("path"), "Path", 4096, required=True)
                path = Path(file["path"]).expanduser()
                if self.root == path.resolve() or self.root in path.resolve().parents:
                    raise ValueError("Dataset files and reference images cannot be imported as new samples")
                data, mime = read_image(path)
                digest = hashlib.sha256(data).hexdigest()
                if digest != file["sha256"]:
                    raise ValueError("File changed since preview; scan it again")
                origin = attribution(path)
                sample_id = secrets.token_hex(12)
                with self.connect() as db:
                    db.execute("BEGIN IMMEDIATE")
                    if db.execute("SELECT 1 FROM samples WHERE sha256=?", (digest,)).fetchone():
                        result["duplicates"] += 1
                        continue
                    # Atomic write, with no renaming or modification of the source.
                    temp = self.images / (sample_id + ".tmp")
                    temp.write_bytes(data)
                    os.replace(temp, self.images / sample_id)
                    try:
                        db.execute("INSERT INTO samples VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                            sample_id, digest, path.name, str(path.absolute()), mime,
                            origin["provider"], int(origin["confirmed"]), json.dumps(origin), now(),
                            generation_date or None, tier[:80], model[:120], batch[:120],
                            PROMPT, random.SystemRandom().random()))
                    except Exception:
                        (self.images / sample_id).unlink(missing_ok=True)
                        raise
                result["imported"] += 1
            except (OSError, ValueError, KeyError, TypeError) as exc:
                result["errors"].append({"path": str(file.get("path", "")) if isinstance(file, dict) else "", "error": str(exc)})
        return result

    def confirm(self, sample_id, provider):
        text_field(sample_id, "Sample ID", 80, required=True)
        provider = text_field(provider, "Product", 80, required=True)
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT provider FROM samples WHERE id=?", (sample_id,)).fetchone()
            if not row:
                raise ValueError("Sample not found")
            db.execute("INSERT INTO attributions(sample_id, previous_provider, provider, created_at) VALUES (?,?,?,?)",
                       (sample_id, row[0], provider.strip(), now()))
            db.execute("UPDATE samples SET provider=?, confirmed=1 WHERE id=?", (provider.strip(), sample_id))

    def samples(self, db=None):
        if db is None:
            with self.connect() as connection:
                return self.samples(connection)
        rows = [dict(r) for r in db.execute("""SELECT s.*,
            (SELECT verdict FROM reviews WHERE sample_id=s.id AND undone=0 ORDER BY seq DESC LIMIT 1) verdict,
            (SELECT rubric FROM reviews WHERE sample_id=s.id AND undone=0 ORDER BY seq DESC LIMIT 1) review_rubric
            FROM samples s ORDER BY imported_at""")]
        for row in rows:
            row["provenance"] = json.loads(row["provenance"])
            row["needs_rescore"] = bool(row["review_rubric"] and row["review_rubric"] != RUBRIC_VERSION)
        return rows

    def annotated_samples(self):
        with self.connect() as db:
            db.execute("BEGIN")
            reviews = {r["sample_id"]: dict(r) for r in db.execute("SELECT * FROM reviews WHERE undone=0 ORDER BY seq")}
            records = []
            for sample in self.samples(db):
                review = reviews.get(sample["id"])
                records.append({"id": sample["id"], "provider": sample["provider"],
                    "filename": sample["original_name"], "confirmed": bool(sample["confirmed"]),
                    "verdict": review["verdict"] if review else None,
                    "criteria": json.loads(review["criteria"]) if review else {},
                    "note": review["note"] if review else "", "needs_rescore": sample["needs_rescore"]})
        return records

    def sample_review(self, sample_id):
        text_field(sample_id, "Sample ID", 80, required=True)
        with self.connect() as db:
            db.execute("BEGIN")
            sample = db.execute("SELECT id, confirmed FROM samples WHERE id=?", (sample_id,)).fetchone()
            if not sample:
                raise ValueError("Sample not found")
            history = [dict(r) for r in db.execute("SELECT seq,criteria,verdict,note,reviewer,rubric,created_at,undone FROM reviews WHERE sample_id=? ORDER BY seq DESC", (sample_id,))]
        for review in history:
            review["criteria"] = json.loads(review["criteria"])
        current = next((r for r in history if not r["undone"]), None)
        # Keep identity hidden even when revisiting a sample directly.
        return {"latest_review": self.latest_review(), "sample": {"id": sample_id, "confirmed": bool(sample["confirmed"]),
                "review_seq": current["seq"] if current else None}, "review": current, "history": history}

    def next_sample(self, uncertain=False):
        with self.connect() as db:
            db.execute("BEGIN")
            rows = db.execute("""SELECT s.id,
                (SELECT verdict FROM reviews WHERE sample_id=s.id AND undone=0 ORDER BY seq DESC LIMIT 1) verdict,
                (SELECT rubric FROM reviews WHERE sample_id=s.id AND undone=0 ORDER BY seq DESC LIMIT 1) rubric,
                (SELECT MAX(seq) FROM reviews WHERE sample_id=s.id AND undone=0) last_review
                FROM samples s WHERE confirmed=1
                ORDER BY CASE WHEN rubric=? THEN 1 ELSE 0 END,
                         CASE WHEN rubric=? THEN last_review END, review_order""",
                (RUBRIC_VERSION, RUBRIC_VERSION)).fetchall()
            latest = db.execute("SELECT seq, sample_id FROM reviews WHERE undone=0 AND rubric=? ORDER BY seq DESC LIMIT 1", (RUBRIC_VERSION,)).fetchone()
            unconfirmed = db.execute("SELECT COUNT(*) FROM samples WHERE confirmed=0").fetchone()[0]
        rows = [dict(r) for r in rows]
        for row in rows:
            if row["rubric"] != RUBRIC_VERSION:
                row["verdict"] = None
        pending = [r for r in rows if r["verdict"] == "unsure" or r["verdict"] is None] if uncertain else [r for r in rows if r["verdict"] is None]
        # Never send provider, original filenames, download URLs, or metadata here.
        return {"sample": {"id": pending[0]["id"], "review_seq": pending[0]["last_review"]} if pending else None,
                "remaining": len(pending), "total": len(rows),
                "unconfirmed": unconfirmed, "latest_review": dict(latest) if latest else None,
                "resolved": sum(r["verdict"] in ("pass", "fail") for r in rows)}

    def review(self, sample_id, criteria, note="", reviewer="Researcher", expected_review_seq=UNSET):
        text_field(sample_id, "Sample ID", 80, required=True)
        if expected_review_seq is not UNSET and expected_review_seq is not None and type(expected_review_seq) is not int:
            raise ValueError("Expected review ID must be an integer or null")
        note = text_field(note, "Note", 2000)
        reviewer = text_field(reviewer, "Reviewer", 80)
        if not isinstance(criteria, dict) or set(criteria) != set(CRITERIA):
            raise ValueError("Score all four criteria")
        if any(v not in ("pass", "fail", "na", "unsure") for v in criteria.values()):
            raise ValueError("Invalid criterion value")
        if criteria["letters"] == "na" or criteria["legibility"] == "na":
            raise ValueError("If letters cannot be assessed, use Unsure rather than N/A")
        if "fail" in criteria.values():
            verdict = "fail"
        elif "unsure" in criteria.values():
            verdict = "unsure"
        else:
            verdict = "pass"
        if verdict == "unsure" and not note.strip():
            raise ValueError("Add a short note explaining the uncertainty")
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT confirmed FROM samples WHERE id=?", (sample_id,)).fetchone()
            if not row or not row[0]:
                raise ValueError("Confirm the source before evaluation")
            latest = db.execute("SELECT MAX(seq) FROM reviews WHERE sample_id=? AND undone=0", (sample_id,)).fetchone()[0]
            if expected_review_seq is not UNSET and expected_review_seq != latest:
                raise ValueError("This sample changed in another tab. Reload before scoring it again")
            saved = db.execute("INSERT INTO reviews(sample_id,criteria,verdict,note,reviewer,rubric,created_at) VALUES (?,?,?,?,?,?,?)",
                       (sample_id, json.dumps(criteria), verdict, note[:2000], reviewer.strip()[:80] or "Researcher", RUBRIC_VERSION, now()))
            review_seq = saved.lastrowid
        return {"verdict": verdict, "latest_review": {"seq": review_seq, "sample_id": sample_id}}

    def undo(self, seq):
        if type(seq) is not int:
            raise ValueError("Review ID must be an integer")
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT seq FROM reviews WHERE undone=0 AND rubric=? ORDER BY seq DESC LIMIT 1", (RUBRIC_VERSION,)).fetchone()
            if not row or row[0] != seq:
                raise ValueError("Only the latest saved review can be undone; refresh the page")
            db.execute("UPDATE reviews SET undone=1 WHERE seq=?", (seq,))

    def latest_review(self):
        with self.connect() as db:
            row = db.execute("SELECT seq, sample_id FROM reviews WHERE undone=0 AND rubric=? ORDER BY seq DESC LIMIT 1", (RUBRIC_VERSION,)).fetchone()
            return dict(row) if row else None

    def references(self):
        return {"examples": [{"title": "Guided dreidel generation", "verdict": "fail",
                "failure": "arrangement", "assessment": "Researcher identified the face order as wrong",
                "generation": "Built-in image generation with explicit letter instructions",
                "benchmark_sample": False, "image_url": "/reference/guided-dreidel.png",
                "image_available": (self.root / "references" / "guided-dreidel.png").is_file()}]}

    def report(self, db=None):
        if db is None:
            with self.connect() as connection:
                connection.execute("BEGIN")
                return self.report(connection)
        groups = {}
        reviews = {r["sample_id"]: dict(r) for r in db.execute("SELECT * FROM reviews WHERE undone=0 ORDER BY seq")}
        samples = self.samples(db)
        for sample in samples:
            if not sample["confirmed"]:
                continue
            provider = sample["provider"]
            group = groups.setdefault(provider, {"provider": provider, "total": 0, "pass": 0, "fail": 0,
                "unsure": 0, "unreviewed": 0, "outdated": 0, "failures": dict.fromkeys(CRITERIA, 0), "cohorts": set()})
            group["total"] += 1
            group["cohorts"].add((sample["tier"], sample["model"], sample["generation_date"] or "Unknown date"))
            review = reviews.get(sample["id"])
            if review and review["rubric"] != RUBRIC_VERSION:
                group["outdated"] += 1
                review = None
            group[review["verdict"] if review else "unreviewed"] += 1
            if review:
                for criterion, value in json.loads(review["criteria"]).items():
                    if value == "fail":
                        group["failures"][criterion] += 1
        for g in groups.values():
            n = g["pass"] + g["fail"]
            g["resolved"] = n
            g["pass_rate"] = g["pass"] / n if n else None
            g["ci95"] = wilson(g["pass"], n) if n else None
            g["cohorts"] = [list(x) for x in sorted(g["cohorts"])]
        return {"prompt": PROMPT, "rubric": RUBRIC_VERSION, "generated_at": now(),
                "unattributed": sum(not r["confirmed"] for r in samples),
                "groups": sorted(groups.values(), key=lambda g: (-(g["pass_rate"] if g["pass_rate"] is not None else -1), g["provider"]))}

    def export(self):
        with self.connect() as db:
            db.execute("BEGIN")
            reviews = [dict(r) for r in db.execute("SELECT * FROM reviews ORDER BY seq")]
            corrections = [dict(r) for r in db.execute("SELECT * FROM attributions ORDER BY seq")]
            report, samples = self.report(db), self.samples(db)
        for r in reviews:
            r["criteria"] = json.loads(r["criteria"])
        return {"report": report, "samples": samples, "reviews": reviews,
                "attributions": corrections, "references": self.references()}

    def csv(self):
        output = io.StringIO()
        fields = ["provider", "total", "resolved", "pass", "fail", "unsure", "unreviewed", "pass_rate", "ci95_low", "ci95_high"] + list(CRITERIA) + ["rubric", "outdated"]
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        for row in self.report()["groups"]:
            values = {k: row[k] for k in fields if k in row}
            values["ci95_low"], values["ci95_high"] = row["ci95"] or (None, None)
            values.update(row["failures"])
            values["rubric"] = RUBRIC_VERSION
            # Prevent spreadsheet formula interpretation of user-supplied product names.
            if values["provider"].startswith(("=", "+", "-", "@", "\t", "\r")):
                values["provider"] = "'" + values["provider"]
            writer.writerow(values)
        return output.getvalue()


def wilson(passes, n):
    z = 1.959963984540054
    p = passes / n
    center = (p + z*z / (2*n)) / (1 + z*z/n)
    spread = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / (1 + z*z/n)
    return [max(0, center - spread), min(1, center + spread)]
