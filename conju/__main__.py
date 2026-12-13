# -*- coding: utf-8 -*-
"""Interface de linha de comando do conju.

Uso::

    python -m conju baixar          # baixa o cache de todos os grupos
    python -m conju baixar g4_politica_monetaria   # apenas um grupo

O comando baixa as séries de todos os grupos (com repetições diante dos
503 intermitentes do SGS), grava o cache em ``cache/`` e imprime o
relatório de status por tabela — o mesmo relatório usado pelo botão de
atualização do dashboard.
"""
from __future__ import annotations

import sys

from .grupos import baixar_tudo


def principal(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] != "baixar":
        print(__doc__)
        return 1
    resumo = baixar_tudo(somente=argv[1:] or None)
    falhas = resumo[~resumo["status"].str.startswith("ok")]
    if len(resumo):
        print(resumo.to_string(index=False))
    print(f"\n{len(resumo) - len(falhas)} tabela(s) em cache; {len(falhas)} falha(s).")
    if not resumo.empty and len(falhas) == len(resumo):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
