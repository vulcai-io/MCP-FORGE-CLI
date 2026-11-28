"""
Constats de l'évaluateur qui portent sur un choix de conception du générateur, classés hors note
(décision du PO du 2026-11-27, régénération 0.4.7).

Un tool de codebase ou d'application CLI exécute du code ou un programme dont le serveur ne voit
pas les effets : readOnlyHint=False y est voulu (application CLI : toujours ; codebase : sauf un
nom de lecture). La règle 22 du prompt le dit, mais une consigne ne suffit pas : à la
régénération 0.4.7, 8 codebases sur 12 avaient encore ce constat (mineur, critère docs), souvent
avec « this is not a defect » dans le même texte.

Garde mécanique, jamais confiée au LLM :
- seulement pour un serveur dont `_SOURCE_KIND` est "codebase" ou "cli_app" (constante écrite
  par le générateur) ;
- un constat est un choix de conception s'il parle de readOnlyHint dès sa première phrase, et
  reproche `readOnlyHint=False` ou demande `readOnlyHint=True` ;
- jamais le constat inverse : dès que le texte dit qu'un tool marqué readOnlyHint=True modifie
  des données (`git fetch`), il reste compté, même s'il parle aussi d'un readOnlyHint=False.

Les constats classés quittent `bugs_critiques` (et `ameliorations_prioritaires`) pour
`choix_de_conception` : aucun effet sur la note ni sur les plafonds, toujours visibles dans le
rapport. Limite : la note brute qu'a donnée le LLM au critère n'est pas recalculée.
"""
from __future__ import annotations

import re

DESIGN_KINDS = ("codebase", "cli_app")
_SOURCE_KIND = re.compile(r'^_SOURCE_KIND = "([a-z_]+)"', re.MULTILINE)

_HINT = r"readOnlyHint\W{0,3}(?:=|:|is|set to|to)?\W{0,3}"
_MENTIONS = re.compile(r"readOnlyHint", re.IGNORECASE)
# « readOnlyHint=False », « readOnlyHint on 'factorial' … is set to False »
_BLAMES_FALSE = re.compile(r"readOnlyHint[^.]{0,80}?\bFalse\b")
# « Consider setting readOnlyHint=True », « readOnlyHint could be set to True », « Missing readOnlyHint=True »
_ASKS_TRUE = re.compile(r"readOnlyHint[^.]{0,60}?\bTrue\b")
# Constat inverse : un tool marqué lecture seule qui modifie des données (jamais classé)
_INVERSE = re.compile(r"from\W{0,3}" + _HINT + r"True|" + _HINT + r"True\b[^.]{0,120}?"
                      r"(?<!\bno )(?<!\bnot )\b(?:does modify|modifies|modify|writes?|deletes?|changes data|"
                      r"updates?|is not read-only|not read-only|mutates?)\b", re.IGNORECASE)
# readOnlyHint doit être le sujet du constat : nommé dans ses premiers caractères
_FIRST_SENTENCE = 100


def source_kind(code: str) -> str:
    """Sorte de source du serveur (constante `_SOURCE_KIND` du générateur), ou ""."""
    match = _SOURCE_KIND.search(code or "")
    return match.group(1) if match else ""


def is_design_choice(text: str) -> bool:
    """Le constat reproche-t-il seulement readOnlyHint=False (ou demande-t-il True) ?"""
    text = str(text or "")
    if not _MENTIONS.search(text[:_FIRST_SENTENCE]) or _INVERSE.search(text):
        return False
    return bool(_BLAMES_FALSE.search(text) or _ASKS_TRUE.search(text))


def _text(item: object) -> str:
    return str(item.get("description", "")) if isinstance(item, dict) else str(item)


def classify_design_choices(report: dict, code: str) -> int:
    """Déplace les constats « choix de conception » dans `choix_de_conception`.
    Retourne le nombre de constats déplacés (0 hors codebase et CLI)."""
    if source_kind(code) not in DESIGN_KINDS:
        return 0
    moved = []
    for field in ("bugs_critiques", "ameliorations_prioritaires"):
        items = report.get(field)
        if not isinstance(items, list):
            continue
        kept = []
        for item in items:
            if is_design_choice(_text(item)):
                moved.append({"field": field, "description": _text(item),
                              "reason": "readOnlyHint=False is deliberate on codebase and CLI tools"})
            else:
                kept.append(item)
        report[field] = kept
    if moved:
        report["choix_de_conception"] = (report.get("choix_de_conception") or []) + moved
    return len(moved)
