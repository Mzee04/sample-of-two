"""Canonical SHA-256 log and optional Ed25519 checkpoints."""

import fcntl
import json
import os
from datetime import UTC, datetime
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from sot.io import canonical, digest, read_json, write_json

GENESIS = "0" * 64


class AuditLog:
    def __init__(self, path):
        self.path = Path(path)

    @staticmethod
    def _read(stream):
        previous = GENESIS
        records = []
        for number, line in enumerate(stream, start=1):
            record = json.loads(line)
            body = {key: value for key, value in record.items() if key != "hash"}
            if (
                body.get("seq") != number
                or body.get("previous") != previous
                or record.get("hash") != digest(body)
            ):
                raise ValueError(f"audit chain broken at entry {number}")
            records.append(record)
            previous = record["hash"]
        return records

    def read(self):
        if not self.path.exists():
            return []
        with self.path.open(encoding="utf-8") as stream:
            fcntl.flock(stream, fcntl.LOCK_SH)
            return self._read(stream)

    def append(self, action, status, args=None, result=None, *, action_id=None, require=None):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a+", encoding="utf-8") as stream:
            fcntl.flock(stream, fcntl.LOCK_EX)
            stream.seek(0)
            records = self._read(stream)
            if require is not None:
                require(records)
            record = {
                "seq": len(records) + 1,
                "utc": datetime.now(UTC).isoformat(),
                "previous": records[-1]["hash"] if records else GENESIS,
                "action": action,
                "status": status,
                "args_hash": digest(args),
                "result_hash": digest(result),
                "action_id": action_id,
            }
            record["hash"] = digest(record)
            stream.write(canonical(record).decode() + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        return record

    def sign(self, key_path, output):
        key_path = Path(key_path)
        key_path.parent.mkdir(parents=True, exist_ok=True)
        if not key_path.exists():
            private = Ed25519PrivateKey.generate()
            with os.fdopen(os.open(key_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as f:
                f.write(private.private_bytes_raw())
        private = Ed25519PrivateKey.from_private_bytes(key_path.read_bytes())
        records = self.read()
        if not records:
            raise ValueError("cannot sign an empty action log")
        payload = {"entries": len(records), "head": records[-1]["hash"]}
        write_json(output, {
            **payload,
            "public_key": private.public_key().public_bytes_raw().hex(),
            "signature": private.sign(canonical(payload)).hex(),
        })

    def verify_signature(self, path, expected_key=None):
        signed = read_json(path)
        records = self.read()
        count = signed["entries"]
        if not 0 < count <= len(records) or signed["head"] != records[count - 1]["hash"]:
            raise ValueError("signed checkpoint is missing from the action log")
        if expected_key is not None and signed["public_key"] != expected_key:
            raise ValueError("signer does not match the pinned public key")
        payload = {"entries": count, "head": signed["head"]}
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(signed["public_key"])).verify(
            bytes.fromhex(signed["signature"]), canonical(payload)
        )
        return count
