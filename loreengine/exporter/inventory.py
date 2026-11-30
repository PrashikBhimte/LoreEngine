"""Inspect shipped PE imports and bind approval to an exact payload."""

from hashlib import file_digest
import json
import struct


NATIVE = {".exe", ".dll", ".pyd"}
CG_HASHES = {
    "cg.dll": "124c758001dd52bd6ef04db670fe93b2107c7d4c9930eed805b766f30418e8fd",
    "cggl.dll": "4966d2f0eb64cd2802c22ede9ee73f3ae053eb24b47a9babe3bd41dbdf005caf",
}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def imports(path):
    data = path.read_bytes()

    def unpack(fmt, offset):
        return struct.unpack_from("<" + fmt, data, offset)

    try:
        pe, = unpack("I", 60)
        if data[:2] != b"MZ" or data[pe:pe + 4] != b"PE\0\0":
            raise ValueError("missing PE signature")
        machine, count = unpack("HH", pe + 4)
        size, = unpack("H", pe + 20)
        optional = pe + 24
        magic, = unpack("H", optional)
        if machine != 0x8664 or magic != 0x20b:
            raise ValueError("expected Windows x64 PE")
        directories = optional + 112
        number, = unpack("I", directories - 4)
        image_base, = unpack("Q", optional + 24)
        sections = [unpack("IIII", optional + size + 40 * index + 8) for index in range(count)]

        def offset(address):
            for _, base, span, raw in sections:
                if base <= address < base + span:
                    return raw + address - base
            raise ValueError("invalid PE import address")

        names = set()
        for index, fields, name_index in ((1, 5, 3), (13, 8, 1)):
            if number <= index:
                continue
            address, length = unpack("II", directories + 8 * index)
            if not address or not length:
                continue
            start = offset(address)
            for row in range(start, start + length, fields * 4):
                values = unpack("I" * fields, row)
                if not any(values):
                    break
                name = values[name_index]
                if index == 13 and not values[0] & 1:
                    name -= image_base
                first = offset(name)
                last = data.index(b"\0", first, first + 512)
                names.add(data[first:last].decode("ascii").lower())
        return sorted(names)
    except (struct.error, UnicodeError, ValueError) as exc:
        raise ValueError(f"{path.name}: {exc}") from exc


def inventory(root):
    records = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        record = {"path": path.relative_to(root).as_posix(), "sha256": digest(path), "bytes": path.stat().st_size}
        name = path.name.lower()
        if path.suffix.lower() in NATIVE:
            record["imports"] = imports(path)
        if name in CG_HASHES and record["sha256"] != CG_HASHES[name]:
            raise ValueError(f"unexpected NVIDIA Cg hash: {path.name}")
        records.append(record)
    return records


def require_review(records, clearance):
    if not isinstance(clearance, dict) or not isinstance(clearance.get("reviewer"), str) or not clearance["reviewer"].strip():
        raise ValueError("commercial export requires an audited payload and named reviewer")
    if clearance.get("files") != {entry["path"]: entry["sha256"] for entry in records}:
        raise ValueError("commercial clearance does not match the exact export payload")
    terms = clearance.get("native")
    expected = {entry["path"] for entry in records if "imports" in entry}
    if not isinstance(terms, dict) or terms.keys() != expected:
        raise ValueError("commercial clearance must identify terms for every native file")
    for name, info in terms.items():
        if not isinstance(info, dict) or any(not str(info.get(key) or "").strip()
                                             for key in ("version", "origin", "license", "notice")):
            raise ValueError(f"missing redistribution evidence for {name}")
        if info["notice"] not in clearance["files"] or not info["notice"].startswith("licenses/"):
            raise ValueError(f"missing bundled license notice for {name}")
    return terms
