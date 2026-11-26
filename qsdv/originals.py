"""Persistent document/version records backed by a trusted detached signature."""
from pathlib import Path
from uuid import uuid4

from .keys import database
from .limits import InputError
from .pdf import inspect_pdf
from .signatures import parse_package


def verify_reference(data, detached, keys, limits):
    inspect_pdf(data, limits)
    if keys.verify(detached, data).status != "trusted":
        raise InputError("Change localization requires an original with a valid signature and a trusted key.")
    return data, detached


class Originals:
    schema = """CREATE TABLE IF NOT EXISTS originals (
        record_id TEXT NOT NULL, version INTEGER NOT NULL, title TEXT NOT NULL,
        document BLOB NOT NULL, package BLOB NOT NULL, PRIMARY KEY (record_id, version)
    )"""

    def __init__(self, root):
        self.root = Path(root)

    def open(self):
        return database(self.root, "originals.sqlite", self.schema)

    def list(self):
        with self.open() as db:
            return db.execute("""SELECT record_id, version, title FROM originals
                                 ORDER BY title, record_id, version DESC""").fetchall()

    def save(self, title, data, detached, keys, limits, record_id=None):
        verify_reference(data, detached, keys, limits)
        with self.open() as db:
            db.execute("BEGIN IMMEDIATE")
            if record_id is None:
                record_id, version = uuid4().hex, 1
            else:
                last = db.execute("SELECT MAX(version) FROM originals WHERE record_id = ?",
                                  (record_id,)).fetchone()[0]
                if last is None:
                    raise InputError("The selected document record is unavailable.")
                version = last + 1
            db.execute("INSERT INTO originals VALUES (?, ?, ?, ?, ?)",
                       (record_id, version, title.strip()[:100] or "Untitled", data, detached.package(data)))
        return record_id, version

    def verified(self, record_id, version, keys, limits):
        with self.open() as db:
            row = db.execute("SELECT document, package FROM originals WHERE record_id = ? AND version = ?",
                             (record_id, version)).fetchone()
        if row is None:
            raise InputError("The selected original version is unavailable.")
        return verify_reference(row[0], parse_package(row[1]), keys, limits)

