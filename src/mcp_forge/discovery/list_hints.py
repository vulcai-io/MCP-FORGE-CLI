"""
Parameter of an untyped codebase used as a list in the body of its function (point 5 of CLI
0.4.7, decision of the PO of 2026-11-27, option (a): no LLM).

`function sumList(numbers) { return numbers.reduce(…) }` (JavaScript) or
`for _, v in ipairs(numbers)` (Lua): the source declares no type, the parser left "string", and
the enrichment chose a comma-separated string: the generated server could not receive the list.
A parameter is an array when the body uses it with a method or function that only takes a list.
The patterns stay prudent: nothing a string also accepts (`#x` in Lua, `for (… of x)` or `.length`
in JavaScript, `.each_char` in Ruby). The source facts then say "untyped in the source, used as
a list" (mcp_forge/eval_origin.py).
"""
from __future__ import annotations

import re

from mcp_forge.models import ParameterType, ToolParameter

_MAX_BODY = 4_000
_PATTERNS: dict[str, tuple[str, ...]] = {
    "javascript": (r"\b{n}\s*\.\s*(?:reduce|map|filter|forEach|some|every|flatMap|push|findIndex)\s*\(",),
    "lua": (r"\bipairs\s*\(\s*{n}\s*\)", r"\btable\.(?:insert|concat|sort|unpack|remove)\s*\(\s*{n}\b"),
    "ruby": (r"\b{n}\s*\.\s*(?:each|each_with_index|map|sum|select|reject|reduce|inject|join|flat_map|sort_by)\b",),
    # `length(x)` du noyau, pas `String.length(x)`
    "elixir": (r"\bEnum\.\w+\(\s*{n}\b", r"\b{n}\s*\|>\s*Enum\.", r"(?<![.\w])length\(\s*{n}\s*\)"),
}
# Le corps teste le type du paramètre (fonction polymorphe : un scalaire passe aussi) ou s'en
# sert comme d'un dictionnaire : pas de liste (échantillon du banc du 2026-11-27 :
# normalizeValue(value), convert_value(value), update(hash))
_EXCLUDE: dict[str, tuple[str, ...]] = {
    # isArray : Array.isArray, utils.isArray, _.isArray… (axios : normalizeValue, sanitizeValue)
    "javascript": (r"\bisArray\(\s*{n}\b", r"\btypeof\s+{n}\b", r"\b{n}\s+instanceof\b",
                   r"\bObject\.(?:keys|values|entries)\(\s*{n}\b", r"\bString\(\s*{n}\s*\)"),
    "lua": (r"\btype\s*\(\s*{n}\s*\)", r"\bpairs\s*\(\s*{n}\s*\)"),
    "ruby": (r"\b{n}\s*\.\s*(?:is_a\?|kind_of\?|instance_of\?|respond_to\?|keys|values|each_pair|key\?|"
             r"has_key\?|fetch|transform_values|to_h)", r"\bcase\s+{n}\b", r"\b{n}\s*\[\s*:"),
    "elixir": (r"\bis_(?:list|map|binary|atom|integer|float|tuple|struct)\(\s*{n}\b", r"\bMap\.\w+\(\s*{n}\b",
               r"\bcase\s+{n}\b", r"\b{n}\s*\.\s*\w"),
}
_NAME_RE = re.compile(r"\s*[*&]*([A-Za-z_][A-Za-z0-9_]*)")


def body_after(text: str, matches: list[re.Match], index: int) -> str:
    """Body of the declaration `matches[index]`: up to the next declaration, bounded."""
    end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
    start = matches[index].end()
    return text[start:min(end, start + _MAX_BODY)]


def used_as_list(language: str, name: str, body: str) -> bool:
    escaped = re.escape(name)
    if any(re.search(p.format(n=escaped), body) for p in _EXCLUDE.get(language, ())):
        return False
    return any(re.search(p.format(n=escaped), body) for p in _PATTERNS.get(language, ()))


def apply_list_hints(language: str, params: list[ToolParameter], raw_params: str, body: str) -> None:
    """An untyped parameter (string by default, no declared type) used as a list becomes an
    array, marked `type_from_body`."""
    originals: dict[str, str] = {}
    for part in raw_params.split(","):
        m = _NAME_RE.match(part)
        if m:
            originals[re.sub(r"[^a-z0-9_]", "_", m.group(1).lower()).strip("_")] = m.group(1)
    for p in params:
        if p.type != ParameterType.STRING or p.declared_type:
            continue
        original = originals.get(p.name.rstrip("_")) or originals.get(p.name)
        if original and used_as_list(language, original, body):
            p.type, p.type_from_body = ParameterType.ARRAY, True
