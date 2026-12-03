"""Path names shared by portable projects and archives."""

import re
import unicodedata


_RESERVED = re.compile(r"con|prn|aux|nul|conin\$|conout\$|com[1-9¹²³]|lpt[1-9¹²³]", re.I)


def check_portable_name(name: str):
    """Reject paths that are unsafe or ambiguous on common filesystems."""
    if not isinstance(name, str) or not name:
        raise ValueError(f"invalid portable path: {name!r}")
    if len(name.encode("utf-8")) > 4096 or name.count("/") >= 64:
        raise ValueError("portable path exceeds depth or length limit")
    for part in name.split("/"):
        folded = part.casefold()
        stem = part.partition(".")[0].rstrip(" ")
        if (not part or part in (".", "..") or part[-1] in " ."
                or any(c in '<>:"\\|?*' or unicodedata.category(c).startswith("C") for c in part)
                or len(part.encode("utf-8")) > 255
                or _RESERVED.fullmatch(stem) or folded in (".git", ".env", ".agsdl-history.bundle")
                or folded.startswith(".env.")):
            raise ValueError(f"invalid portable path: {name!r}")
