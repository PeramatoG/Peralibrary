"""Read-only local path and ZIP integrity checks; not format conformance."""
from pathlib import Path
import stat
import unicodedata
import zipfile
import zlib

from .diagnostics import Diagnostic

MAX_ENTRIES = 10000
MAX_FILE = 256 * 1024 * 1024
MAX_TOTAL = 512 * 1024 * 1024
MAX_ARCHIVE = 512 * 1024 * 1024

def safe_parts(name):
    if not name or "\\" in name or ":" in name or name.startswith("/"):
        raise ValueError("Unsafe path")
    parts = name.split("/")
    reserved = {"CON", "PRN", "AUX", "NUL"} | {
        f"{prefix}{i}" for prefix in ("COM", "LPT") for i in range(1, 10)
    }
    for part in parts:
        if (part in ("", ".", "..") or part.endswith((" ", "."))
                or any(ord(c) < 32 or ord(c) == 127 or c in '<>"|?*' for c in part)
                or part.split(".")[0].upper() in reserved):
            raise ValueError("Unsafe or non-portable path")
    return parts

def local_file(root, name):
    current = root.resolve()
    for part in safe_parts(name):
        current = current / part
        if current.is_symlink():
            raise ValueError("Symbolic links are not allowed")
    if not current.is_file():
        raise ValueError("File missing or not a regular file")
    return current

def inspect_archive(path, required, label=None):
    """Check declared limits before reading data, then stream CRC checks.
    Never extract or interpret XML. Limits are library safety policy."""
    label = label or str(path)
    errors = []
    def error(code, message):
        errors.append(Diagnostic(code, "integrity", label, message))
    try:
        if path.is_symlink() or not path.is_file():
            error("ZIP_READ", "Expected a regular file, not a symlink")
            return errors
        if path.stat().st_size > MAX_ARCHIVE:
            error("ZIP_LIMIT", "Archive exceeds size limit")
            return errors
        with zipfile.ZipFile(path) as archive:
            entries = archive.infolist()
            if len(entries) > MAX_ENTRIES:
                error("ZIP_LIMIT", "Too many entries")
                return errors
            seen = {}
            prefixes = {}
            total = 0
            regular = set()
            for item in entries:
                name = item.orig_filename
                directory = item.is_dir()
                try:
                    parts = safe_parts(name[:-1] if directory else name)
                except ValueError as exc:
                    error("ZIP_PATH", f"{name!r}: {exc}")
                    continue
                for i in range(1, len(parts)+1):
                    prefix = "/".join(parts[:i])
                    folded = unicodedata.normalize("NFC", prefix).casefold()
                    if folded in prefixes and prefixes[folded] != prefix:
                        error("ZIP_PREFIX_COLLISION", f"Ambiguous directory or file spelling: {prefix!r}")
                    prefixes[folded] = prefix
                key = unicodedata.normalize("NFC", "/".join(parts)).casefold()
                if key in seen:
                    error("ZIP_DUPLICATE", f"Ambiguous entry: {name!r}")
                seen[key] = directory
                mode = stat.S_IFMT(item.external_attr >> 16)
                if mode not in (0, stat.S_IFDIR if directory else stat.S_IFREG):
                    error("ZIP_TYPE", f"Unsupported entry type: {name!r}")
                if item.flag_bits & 1:
                    error("ZIP_ENCRYPTED", f"Encrypted entry: {name!r}")
                if item.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                    error("ZIP_COMPRESSION", f"Unsupported compression: {name!r}")
                if not directory:
                    regular.add(name)
                total += item.file_size
                if item.file_size > MAX_FILE or total > MAX_TOTAL:
                    error("ZIP_LIMIT", "Uncompressed size exceeds library limit")
                    return errors
            for key in seen:
                parts = key.split("/")
                if any(seen.get("/".join(parts[:i])) is False for i in range(1, len(parts))):
                    error("ZIP_COLLISION", f"File used as directory: {key!r}")
            if required not in regular:
                error("ZIP_REQUIRED", f"Missing required root file: {required}")
            if errors:
                return errors
            # Stream within explicit bounds instead of extracting to disk.
            actual_total = 0
            for item in entries:
                if item.is_dir():
                    continue
                actual = 0
                with archive.open(item) as stream:
                    while chunk := stream.read(1024 * 1024):
                        actual += len(chunk)
                        actual_total += len(chunk)
                        if actual > MAX_FILE or actual_total > MAX_TOTAL:
                            error("ZIP_LIMIT", "Read exceeds library limit")
                            return errors
                if actual != item.file_size:
                    error("ZIP_SIZE", f"Unexpected size: {item.filename!r}")
    except (OSError, ValueError, EOFError, RuntimeError, NotImplementedError, zipfile.BadZipFile, zlib.error) as exc:
        error("ZIP_READ", str(exc))
    return errors
