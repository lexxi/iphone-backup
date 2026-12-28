#!/usr/bin/env python3
"""iPhone Backup Verification v0.1.0"""

import argparse
import getpass
import hashlib
import plistlib
import struct
import sys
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

VERSION = "0.1.0"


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
    print("No backup files modified")

    return 0


if __name__ == "__main__":
    sys.exit(main())
