"""Conservative, advisory range checks for ordinary x.y.z releases."""

import re

_PART = r"(0|[1-9][0-9]{0,17})"
_COMPARISON = re.compile(r"(>=|<=|=|<|>)" + r"\.".join([_PART] * 3))
_MAX = 10**18 - 1
_END = (_MAX + 1, 0, 0)


def _successor(major, minor, patch):
    if patch < _MAX:
        return major, minor, patch + 1
    if minor < _MAX:
        return major, minor + 1, 0
    return major + 1, 0, 0


def version_warning(request, coverage):
    """Intersect both ranges as half-open intervals on release triples."""
    lower, upper = (0, 0, 0), _END
    for expression in (request, coverage):
        if expression == "*":
            continue
        if not expression.strip(" "):
            return "empty version range"
        for term in expression.split(" "):
            if not term:
                continue
            match = _COMPARISON.fullmatch(term)
            if not match:
                return "cannot check this version range statically"
            op = match[1]
            version = tuple(map(int, match.groups()[1:]))
            after = _successor(*version)
            if op in (">", ">=", "="):
                lower = max(lower, after if op == ">" else version)
            if op in ("<", "<=", "="):
                bound = version if op == "<" else after
                upper = min(upper, bound)
    if lower >= upper:
        return f"no common release with module range {coverage}"
    return None
