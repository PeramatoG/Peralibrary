"""Minimal 3DS container check; not a mesh decoder."""
import struct

from .diagnostics import Diagnostic

def validate_3ds(path, label):
    def issue(code, message):
        return [Diagnostic(code, "integrity", label, message)]
    try:
        size = path.stat().st_size
        with path.open("rb") as stream:
            raw = stream.read(6)
            if len(raw) != 6:
                return issue("MODEL_3DS_HEADER", "Truncated main chunk")
            kind, length = struct.unpack("<HI", raw)
            if kind != 0x4D4D or length != size or length < 6:
                return issue("MODEL_3DS_HEADER", "Invalid 3DS main chunk or length")
            pos = 6
            count = 0
            while pos < size:
                count += 1
                if count > 100_000:
                    return issue("MODEL_3DS_LIMIT", "Chunk count budget exceeded")
                stream.seek(pos)
                raw = stream.read(6)
                if len(raw) != 6:
                    return issue("MODEL_3DS_CHUNK", "Truncated top-level chunk")
                _, length = struct.unpack("<HI", raw)
                if length < 6 or pos + length > size:
                    return issue("MODEL_3DS_CHUNK", "Invalid top-level chunk length")
                pos += length
    except OSError as exc:
        return issue("MODEL_3DS_READ", str(exc))
    return [Diagnostic("MODEL_3DS_UNVERIFIED", "coverage", label,
                       "Main chunk structure checked; mesh, materials and texture references not validated",
                       "warning")]
