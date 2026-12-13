# -*- coding: utf-8 -*-
"""Pacote com um módulo de dados por grupo de alunos.

Cada módulo ``conju/grupos/g{n}_{tema}.py`` segue o mesmo contrato:

- ``NOME``/``DESCRICAO``/``TAREFAS``: metadados usados no dashboard e na
  documentação (feedback por tarefa/tabela do grupo);
- ``baixar()``: baixa as séries das fontes oficiais, salva o cache em
  ``cache/g{n}_*/`` no formato TABELA BASE e devolve um relatório
  ``(tabelas_baixadas, erros)``. Falhas de rede em uma fonte não impedem
  as demais;
- ``tabelas(data_ref=None)``: lê o cache e devolve uma lista de
  :class:`Tabela` (títulos + TABELA FINAL pronta para exibição), aplicando
  a metodologia do README (acumulados por natureza, TIs e últimas
  observações até ``data_ref``).

Grupos: g1 nível de atividade, g2 mercado de trabalho, g3 política
fiscal, g4 política monetária, g5 setor externo, g6 América Latina,
g7 geopolítica/credibilidade institucional.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from importlib import import_module

import pandas as pd

NOMES_MODULOS = [
    "g1_nivel_atividade",
    "g2_mercado_trabalho",
    "g3_politica_fiscal",
    "g4_politica_monetaria",
    "g5_setor_externo",
    "g6_america_latina",
    "g7_geopolitica",
]


@dataclass
class Tabela:
    """Uma tabela final pronta para o dashboard (aba de um grupo)."""

    titulo: str
    df: pd.DataFrame
    natureza: str = "estoque"
    frequencia: str = "M"
    grafico: str | None = None  # "linha", "pizza", "barras" ou None
    observacoes: list[str] = field(default_factory=list)
    base: pd.DataFrame | None = None  # TABELA BASE (histórico) p/ gráficos


JANELAS = {"M": 12, "Q": 4, "A": 1}


def finalizar(base: pd.DataFrame, natureza, frequencia: str = "M",
              data_ref: pd.Timestamp | None = None, n_ultimas: int = 3) -> pd.DataFrame:
    """Roda o fluxo completo do README (TI1, TI2 e TABELA FINAL) de uma base."""
    from ..transformacoes import acumulado_12m, acumulado_ano, tabela_final

    ti1 = acumulado_ano(base, natureza, data_ref)
    ti2 = acumulado_12m(base, natureza, JANELAS[frequencia.upper()], data_ref)
    return tabela_final(base, ti1, ti2, n_ultimas=n_ultimas, data_ref=data_ref,
                        frequencia=frequencia)


def grupos():
    """Devolve a lista de módulos de grupo (na ordem das aulas)."""
    return [import_module(f"conju.grupos.{nome}") for nome in NOMES_MODULOS]


def baixar_tudo(somente: list[str] | None = None) -> pd.DataFrame:
    """Baixa o cache de todos os grupos (ou dos módulos indicados).

    Devolve um resumo ``grupo | tabela | status`` — usado pelo CLI e pelo
    botão de atualização do dashboard.
    """
    registros = []
    for modulo in grupos():
        if somente and modulo.__name__.rsplit(".", 1)[-1] not in somente:
            continue
        try:
            baixadas, erros = modulo.baixar()
        except Exception as exc:  # a aula continua se um grupo inteiro falhar
            baixadas, erros = [], {f"{modulo.__name__}": str(exc)}
        for nome in baixadas:
            registros.append({"grupo": modulo.NOME, "tabela": nome, "status": "ok"})
        for nome, erro in erros.items():
            registros.append({"grupo": modulo.NOME, "tabela": nome, "status": f"ERRO: {erro}"})
    return pd.DataFrame(registros, columns=["grupo", "tabela", "status"])


def tabelas_de_todos(data_ref: pd.Timestamp | None = None) -> dict[str, list[Tabela]]:
    """Agrega as TABELAS FINAIS de todos os grupos, chaveadas pelo nome."""
    saida = {}
    for modulo in grupos():
        try:
            saida[modulo.NOME] = modulo.tabelas(data_ref)
        except FileNotFoundError:
            saida[modulo.NOME] = []
    return saida
