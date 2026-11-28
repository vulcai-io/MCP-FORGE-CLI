"""Filtre des sous-commandes d'une application CLI : --include-commands et --exclude-commands
(décision du PO du 2026-11-28, CLI 0.4.8), mêmes clés dans mcp-forge.yaml.

- Un nom est celui du tool : la sous-commande (`fetch`) ou, au second niveau, la sous-commande
  et la sienne jointes par « _ » (`remote_add`) ; « remote add » s'écrit aussi. Comparés sans
  casse, comme le nom normalisé du tool.
- Une sous-commande nommée vaut aussi pour les siennes : `--include-commands remote` garde
  `remote` et `remote_add`, `--exclude-commands remote` les retire toutes.
- Une exclusion l'emporte toujours. Sans inclusion, tout est gardé sauf les exclusions.
- Le filtre agit pendant la découverte, avant de lire l'aide de chaque sous-commande : une
  sous-commande écartée n'est pas lancée.
- Il ne remet jamais une commande retirée pour la sécurité : `--include-commands bisect` garde
  `bisect` à la découverte, le générateur la retire ensuite (mcp_forge/generation/cli_safety.py).
- Un nom qui ne correspond à aucune sous-commande est signalé, pas ignoré en silence.
"""
from __future__ import annotations

import re
from collections.abc import Iterable

from mcp_forge.discovery.limits import parse_list


def command_key(name: str) -> str:
    """Nom comparé : celui du tool (minuscules, « _ » entre les mots)."""
    return re.sub(r"[^a-z0-9]+", "_", str(name).lower()).strip("_")


class CommandFilter:
    def __init__(self, include: Iterable[str] = (), exclude: Iterable[str] = ()):
        self.include = {command_key(n) for n in parse_list(list(include or ()))} - {""}
        self.exclude = {command_key(n) for n in parse_list(list(exclude or ()))} - {""}
        self._matched: set[str] = set()

    @property
    def active(self) -> bool:
        return bool(self.include or self.exclude)

    def explore(self, sub: str) -> bool:
        """Lire l'aide de la sous-commande `sub` (premier niveau) ? Oui si elle-même ou
        l'une des siennes peut être gardée."""
        if sub in self.exclude:
            self._matched.add(sub)
            return False
        if not self.include:
            return True
        return sub in self.include or any(name.startswith(f"{sub}_") for name in self.include)

    def keeps(self, name: str, parent: str | None = None) -> bool:
        """Garder le tool `name` (`parent` : sa sous-commande de premier niveau) ?"""
        names = [name] + ([parent] if parent else [])
        excluded = [n for n in names if n in self.exclude]
        if excluded:
            self._matched.update(excluded)
            return False
        if not self.include:
            return True
        included = [n for n in names if n in self.include]
        self._matched.update(included)
        return bool(included)

    def unmatched(self) -> list[str]:
        """Noms donnés qui ne correspondent à aucune sous-commande."""
        return sorted((self.include | self.exclude) - self._matched)
