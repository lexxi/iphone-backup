#!/usr/bin/env python3
"""iPhone Backup Verification v0.2.1"""

import argparse
import getpass
import hashlib
import plistlib
import struct
import sys
import sqlite3
import tempfile
import os
import time
from pathlib import Path

from cryptography.hazmat.primitives.keywrap import (
    aes_key_unwrap,
    InvalidUnwrap,
)
from cryptography.hazmat.primitives.ciphers import (
    Cipher,
    algorithms,
    modes,
)

VERSION = "0.2.1"


def parse_keybag(data):
    attributes = {}
    classes = {}
    current = None
    offset = 0

    while offset < len(data):
        if offset + 8 > len(data):
            raise ValueError("Incomplete KeyBag header")

        tag = data[offset:offset + 4].decode("ascii")
        length = struct.unpack_from(">I", data, offset + 4)[0]
        offset += 8

        if offset + length > len(data):
            raise ValueError("Invalid KeyBag field length")

        value = data[offset:offset + length]
        offset += length

        if tag == "CLAS":
            class_id = struct.unpack(">I", value)[0]
            current = {}
            classes[class_id] = current
        elif current is None:
            attributes[tag] = value
        else:
            current[tag] = value

    return attributes, classes


def uint32(value):
    return struct.unpack(">I", value)[0]



def verify_manifest(base, db_key):
    print()
    print("[6/9] Decrypting complete Manifest.db...", flush=True)

    source = base / "Manifest.db"

    if source.stat().st_size % 16:
        print("FAIL: Invalid encrypted database size")
        return 5

    with tempfile.TemporaryDirectory(
        prefix="iphone-backupcheck-"
    ) as tmp:

        target = Path(tmp) / "Manifest.db"

        cipher = Cipher(
            algorithms.AES(db_key),
            modes.CBC(bytes(16)),
        )
        decryptor = cipher.decryptor()

        with source.open("rb") as src, target.open("wb") as dst:
            os.chmod(target, 0o600)

            while True:
                chunk = src.read(4 * 1024 * 1024)
                if not chunk:
                    break
                dst.write(decryptor.update(chunk))

            dst.write(decryptor.finalize())

        # Determine actual SQLite size from its header.
        with target.open("r+b") as f:
            header = f.read(100)

            page_size = int.from_bytes(header[16:18], "big")
            if page_size == 1:
                page_size = 65536

            page_count = int.from_bytes(header[28:32], "big")
            expected_size = page_size * page_count
            actual_size = target.stat().st_size

            if (
                page_size < 512
                or page_size > 65536
                or page_size & (page_size - 1)
                or page_count == 0
                or expected_size > actual_size
                or actual_size - expected_size > 16
            ):
                print("FAIL: Invalid SQLite database geometry")
                return 5

            f.truncate(expected_size)

        print(f"OK: Decrypted {expected_size:,} bytes")
        print(f"SQLite page size: {page_size}")
        print(f"SQLite page count: {page_count}")

        conn = sqlite3.connect(
            target.as_uri() + "?mode=ro&immutable=1",
            uri=True,
        )

        try:
            print()
            print("[7/9] Checking SQLite integrity...", flush=True)

            result = conn.execute(
                "PRAGMA integrity_check"
            ).fetchall()

            if result != [("ok",)]:
                print("FAIL: SQLite integrity check")
                for row in result[:20]:
                    print(row)
                return 6

            print("OK: SQLite integrity check")

            print()
            print("=== MANIFEST STATISTICS ===")

            total = conn.execute(
                "SELECT COUNT(*) FROM Files"
            ).fetchone()[0]

            print(f"Total manifest records: {total:,}")

            for flags, count in conn.execute(
                "SELECT flags, COUNT(*) FROM Files "
                "GROUP BY flags ORDER BY flags"
            ):
                print(f"Flags {flags}: {count:,}")

            print()
            print("[8/9] Checking WhatsApp records...", flush=True)

            domains = conn.execute(
                "SELECT domain, COUNT(*) FROM Files "
                "WHERE LOWER(domain) LIKE '%whatsapp%' "
                "GROUP BY domain ORDER BY domain"
            ).fetchall()

            if not domains:
                print("WARNING: No WhatsApp domains found")

            for domain, count in domains:
                print(f"{domain}: {count:,} records")

            chats = conn.execute(
                "SELECT fileID, domain, relativePath "
                "FROM Files "
                "WHERE LOWER(domain) LIKE '%whatsapp%' "
                "AND LOWER(relativePath) LIKE '%chatstorage.sqlite%'"
            ).fetchall()

            print()
            print("=== WHATSAPP CHAT DATABASE ===")

            if not chats:
                print("WARNING: ChatStorage.sqlite not found")

            for file_id, domain, path in chats:
                exists = (base / file_id[:2] / file_id).is_file()
                print(f"Domain: {domain}")
                print(f"Path: {path}")
                print(f"FileID: {file_id}")
                print(f"Physical file exists: {exists}")
                print()

            print("[9/9] Checking physical backup files...", flush=True)

            # Read each backup directory once instead of
            # performing hundreds of thousands of SMB stat calls.
            available = set()

            for number in range(256):
                prefix = f"{number:02x}"
                folder = base / prefix

                if folder.is_dir():
                    with os.scandir(folder) as entries:
                        for entry in entries:
                            if entry.is_file(follow_symlinks=False):
                                available.add((prefix, entry.name))

                if (number + 1) % 32 == 0:
                    print(
                        f"Directories scanned: {number + 1}/256",
                        flush=True,
                    )

            expected = 0
            missing = 0
            missing_examples = []

            for (file_id,) in conn.execute(
                "SELECT fileID FROM Files WHERE flags = 1"
            ):
                expected += 1

                if (file_id[:2], file_id) not in available:
                    missing += 1

                    if len(missing_examples) < 20:
                        missing_examples.append(file_id)

            print()
            print("=== FILE VERIFICATION ===")
            print(f"Physical backup files: {len(available):,}")
            print(f"Expected regular files: {expected:,}")
            print(f"Present regular files: {expected - missing:,}")
            print(f"Missing regular files: {missing:,}")

            if expected == 0:
                print("FAIL: No regular file records in manifest")
                return 7

            if missing:
                print("Missing file examples:")
                for file_id in missing_examples:
                    print(file_id)

                print("FAIL: Referenced backup files missing")
                return 7

            print("OK: All referenced regular files present")
            print()
            print("SUCCESS: Manifest and file inventory verified")

        finally:
            conn.close()

    print("Temporary decrypted database removed")
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Verify encrypted iPhone backup"
    )
    parser.add_argument("backup", type=Path)
    args = parser.parse_args()

    base = args.backup

    print(f"iPhone Backup Verification v{VERSION}")
    print(f"Backup: {base}")

    with (base / "Manifest.plist").open("rb") as f:
        manifest = plistlib.load(f)

    if not manifest.get("IsEncrypted"):
        print("ERROR: Backup is not encrypted")
        return 1

    attrs, classes = parse_keybag(manifest["BackupKeyBag"])

    manifest_key = manifest["ManifestKey"]
    class_id = struct.unpack("<I", manifest_key[:4])[0]

    print(f"Manifest protection class: {class_id}")

    if class_id not in classes:
        print("ERROR: Protection class not found")
        return 1

    class_data = classes[class_id]
    wrap = uint32(class_data["WRAP"])

    if wrap != 2:
        print(f"ERROR: Unsupported WRAP type: {wrap}")
        return 1

    password = getpass.getpass("Backup password: ")

    start = time.monotonic()

    print("[1/5] Deriving password key (SHA256)...", flush=True)

    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        attrs["DPSL"],
        uint32(attrs["DPIC"]),
        dklen=32,
    )

    print("[2/5] Deriving password key (SHA1)...", flush=True)

    passcode_key = hashlib.pbkdf2_hmac(
        "sha1",
        derived,
        attrs["SALT"],
        uint32(attrs["ITER"]),
        dklen=32,
    )

    print("[3/5] Unlocking protection class...", flush=True)

    try:
        class_key = aes_key_unwrap(
            passcode_key,
            class_data["WPKY"],
        )
    except InvalidUnwrap:
        print("FAIL: Password or wrapped class key invalid")
        return 2

    print("OK: Protection class unlocked")

    print("[4/5] Unlocking ManifestKey...", flush=True)

    try:
        db_key = aes_key_unwrap(
            class_key,
            manifest_key[4:],
        )
    except InvalidUnwrap:
        print("FAIL: ManifestKey unwrap failed")
        return 3

    print("OK: ManifestKey unlocked")

    print("[5/5] Checking encrypted SQLite header...", flush=True)

    with (base / "Manifest.db").open("rb") as f:
        encrypted_header = f.read(16)

    if len(encrypted_header) != 16:
        print("FAIL: Incomplete Manifest.db header")
        return 4

    cipher = Cipher(
        algorithms.AES(db_key),
        modes.CBC(bytes(16)),
    )

    decryptor = cipher.decryptor()
    header = (
        decryptor.update(encrypted_header)
        + decryptor.finalize()
    )

    if header != b"SQLite format 3\x00":
        print("FAIL: Invalid SQLite header")
        return 4

    print("OK: Valid SQLite header")
    print()
    print("SUCCESS: Backup password verified")
    print("SUCCESS: Manifest encryption key verified")
    print("SUCCESS: Manifest.db header decrypted")
    print(f"Duration: {time.monotonic() - start:.2f} seconds")
    result = verify_manifest(base, db_key)
    print("No backup files modified")
    return result


if __name__ == "__main__":
    sys.exit(main())
