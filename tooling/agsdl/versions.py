"""Conservative, advisory range checks for ordinary x.y.z releases."""

import re

_PART = r"(0|[1-9][0-9]{0,17})"
_COMPARISON = re.compile(r"(>=|<=|=|<|>)" + r"\.".join([_PART] * 3))


def version_warning(request, coverage):
    """Intersect both ranges as half-open intervals on release triples."""
    lower, upper = (0, 0, 0), None
    for expression in (request, coverage):
        if expression == "*":
            continue
        if not expression.split():
            return "empty version range"
        for term in expression.split():
            match = _COMPARISON.fullmatch(term)
            if not match:
                return "cannot check this version range statically"
            op = match[1]
            version = tuple(map(int, match.groups()[1:]))
            after = (*version[:2], version[2] + 1)
            if op in (">", ">=", "="):
                lower = max(lower, after if op == ">" else version)
            if op in ("<", "<=", "="):
                bound = version if op == "<" else after
                upper = bound if upper is None else min(upper, bound)
    if upper is not None and lower >= upper:
        return f"no common release with module range {coverage}"
    return None
