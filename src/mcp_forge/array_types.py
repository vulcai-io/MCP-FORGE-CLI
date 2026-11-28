"""
Array parameters of a codebase: the closed list of the declaration forms known per language
(CLI 0.4.7, decision of the PO of 2026-11-27).

`array_shape(language, declared)` says whether the type as written in the analyzed code
(`declared_type`, untrusted text) is one of the known forms of an array of simple items:
`[]float64`, `...int` (Go), `number[]` (TypeScript), `&[f64]`, `Vec<String>` (Rust),
`List<Double>` (Kotlin)… The parsers use it to give the parameter its type (array, and the type of
its items), the generator to write the list literal itself (mcp_forge/generation/list_literals.py).

The result never carries the declared text: the container and the item are names taken from the
tables below, so nothing from the analyzed code can reach the generated server. Anything else
(nested arrays, arrays of objects, fixed-size arrays, unknown names) gives None, and the parameter
keeps its behavior from before 0.4.7.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from mcp_forge.models import ParameterType

_F, _I, _S, _B = ParameterType.NUMBER, ParameterType.INTEGER, ParameterType.STRING, ParameterType.BOOLEAN

# Simple item types per language: name in the source -> (type of the items, kind of literal).
# Kinds: float (written 1.0), int, num (as given), str, rust_string (String), bool,
# scalar (PHP `array`: numbers, strings or booleans as given).
_ITEMS: dict[str, dict[str, tuple[ParameterType, str]]] = {
    "go": {**{n: (_F, "float") for n in ("float64", "float32")},
           **{n: (_I, "int") for n in ("int", "int8", "int16", "int32", "int64", "uint", "uint8",
                                       "uint16", "uint32", "uint64")},
           "string": (_S, "str"), "bool": (_B, "bool")},
    "typescript": {"number": (_F, "num"), "string": (_S, "str"), "boolean": (_B, "bool")},
    "rust": {**{n: (_F, "float") for n in ("f64", "f32")},
             **{n: (_I, "int") for n in ("i8", "i16", "i32", "i64", "i128", "isize", "u8", "u16", "u32",
                                         "u64", "u128", "usize")},
             "&str": (_S, "str"), "String": (_S, "rust_string"), "bool": (_B, "bool")},
    "dart": {"double": (_F, "float"), "num": (_F, "num"), "int": (_I, "int"), "String": (_S, "str"),
             "bool": (_B, "bool")},
    "groovy": {**{n: (_F, "float") for n in ("Double", "double", "Float", "float", "BigDecimal")},
               **{n: (_I, "int") for n in ("Integer", "int", "Long", "long")},
               "String": (_S, "str"), "Boolean": (_B, "bool"), "boolean": (_B, "bool")},
    # Kotlin and Scala Float would need an `f` suffix: not in the list
    "kotlin": {"Double": (_F, "float"), "Int": (_I, "int"), "Long": (_I, "int"), "String": (_S, "str"),
               "Boolean": (_B, "bool")},
    "scala": {"Double": (_F, "float"), "Int": (_I, "int"), "Long": (_I, "int"), "String": (_S, "str"),
              "Boolean": (_B, "bool")},
    "julia": {**{n: (_F, "float") for n in ("Float64", "Float32")},
              **{n: (_I, "int") for n in ("Int", "Int64", "Int32")},
              "String": (_S, "str"), "Bool": (_B, "bool")},
    # C# float and decimal would need an `f` or `m` suffix: not in the list
    "csharp": {"double": (_F, "float"), "int": (_I, "int"), "long": (_I, "int"), "string": (_S, "str"),
               "String": (_S, "str"), "bool": (_B, "bool")},
    "swift": {**{n: (_F, "float") for n in ("Double", "Float")}, "Int": (_I, "int"), "String": (_S, "str"),
              "Bool": (_B, "bool")},
}

_NAME = r"(&?[A-Za-z_][A-Za-z0-9_]*)"
# Containers per language: (pattern on the whole declaration, container name)
_FORMS: dict[str, list[tuple[re.Pattern, str]]] = {
    "go": [(re.compile(rf"\[\]{_NAME}"), "slice"), (re.compile(rf"\.\.\.{_NAME}"), "variadic")],
    "typescript": [(re.compile(rf"{_NAME}\[\]"), "array"), (re.compile(rf"(?:Readonly)?Array<{_NAME}>"), "array"),
                   (re.compile(rf"readonly {_NAME}\[\]"), "array")],
    "rust": [(re.compile(rf"&\[{_NAME}\]"), "slice"), (re.compile(rf"&mut \[{_NAME}\]"), "slice_mut"),
             (re.compile(rf"Vec<{_NAME}>"), "vec"), (re.compile(rf"&Vec<{_NAME}>"), "vec_ref")],
    "dart": [(re.compile(rf"(?:List|Iterable)<{_NAME}>\??"), "list")],
    "groovy": [(re.compile(rf"(?:List|Collection|Iterable)<{_NAME}>"), "list"), (re.compile(rf"{_NAME}\[\]"), "array")],
    "kotlin": [(re.compile(rf"(?:List|Collection|Iterable)<{_NAME}>\??"), "list"),
               (re.compile(rf"MutableList<{_NAME}>\??"), "mutable_list"),
               (re.compile(rf"Array<{_NAME}>\??"), "array"),
               (re.compile(r"(Double|Int|Long|Boolean)Array\??"), "primitive_array")],
    "scala": [(re.compile(rf"List\[{_NAME}\]"), "List"), (re.compile(rf"Seq\[{_NAME}\]"), "Seq"),
              (re.compile(rf"Vector\[{_NAME}\]"), "Vector"), (re.compile(rf"Array\[{_NAME}\]"), "Array"),
              (re.compile(rf"IndexedSeq\[{_NAME}\]"), "IndexedSeq")],
    "julia": [(re.compile(rf"(?:Abstract)?Vector\{{{_NAME}\}}"), "vector"),
              (re.compile(rf"(?:Abstract)?Array\{{{_NAME}, ?1\}}"), "vector")],
    "csharp": [(re.compile(rf"{_NAME}\[\]\??"), "array"), (re.compile(rf"List<{_NAME}>\??"), "list"),
               (re.compile(rf"(?:IEnumerable|IList|IReadOnlyList|ICollection|IReadOnlyCollection)<{_NAME}>\??"), "array")],
    "swift": [(re.compile(rf"\[{_NAME}\]\??"), "array")],
}
_PHP_ARRAY = re.compile(r"\??array")


@dataclass(frozen=True)
class ArrayShape:
    container: str              # name from _FORMS (never the declared text)
    item: str | None            # name from _ITEMS (never the declared text); None for PHP `array`
    items_type: ParameterType | None
    kind: str


def array_shape(language: str, declared: str) -> ArrayShape | None:
    declared = (declared or "").strip()
    if not declared or len(declared) > 100:
        return None
    if language == "php":
        return ArrayShape("array", None, None, "scalar") if _PHP_ARRAY.fullmatch(declared) else None
    items = _ITEMS.get(language, {})
    for pattern, container in _FORMS.get(language, []):
        m = pattern.fullmatch(declared)
        if not m:
            continue
        found = m.group(1)
        if container == "primitive_array":   # DoubleArray, IntArray… : the item is in the name
            found = {"Double": "Double", "Int": "Int", "Long": "Long", "Boolean": "Boolean"}[found]
        # The item is looked up in the table, and the name kept is the TABLE's own key
        item = next((name for name in items if name == found), None)
        if item is None:
            return None
        items_type, kind = items[item]
        return ArrayShape(container, item, items_type, kind)
    return None
