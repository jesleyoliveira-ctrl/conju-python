# -*- coding: utf-8 -*-
"""Grupo 1 — Nível de Atividade.

Tarefas (feedback por aluno/tabela):

- **P. (PMC/varejo)**: o notebook usava a SIDRA 8880 com período
  hardcoded (200001-202612) e exportava CSV para o Colab. Aqui a consulta
  usa ``p/all`` e o cache local; séries: número-índice de volume de
  vendas (com e sem ajuste sazonal), 2022=100.
- **V.R. (PIB trimestral por setor)**: o código original (``funcoes.py``/
  ``main.py``) misturava ``input()`` interativo, cores ANSI e saída em
  texto; sem exportação de tabela. A mesma consulta (SIDRA 1846, valores
  a preços correntes por setor) virou loader reproduzível.
- **Yi. (IBC-BR)**: o notebook tinha uma célula com ``NameError``
  (funções perdidas) e anos 2025/2026 hardcoded. Série oficial: SGS 24364
  (índice dessazonalizado, 2002=100).
- **L. (componentes da demanda)**: no repositório só existia o log de
  texto (código não versionado). A tabela 1846 já traz os componentes da
  demanda (consumo das famílias, consumo público, FBCF, estoques,
  exportações e importações), incluídos na mesma tabela trimestral.
"""
from __future__ import annotations

import pandas as pd

from ..dados import ler_cache, salvar_cache, sgs, sidra
from . import Tabela, finalizar

PASTA = "g1_nivel_atividade"
NOME = "Grupo 1 — Nível de Atividade"
DESCRICAO = "PMC (varejo), PIB trimestral por setor e demanda, IBC-BR."

PMC = {
    "variaveis": "7169,7170",
    "classificacoes": {"c11046": "56734"},
}
PIB_CATEGORIAS = (
    "90687,90691,90696,90707,93404,93405,93406,102880,93407,93408"
)  # Agropecuária, Indústria, Serviços, PIB, consumo famílias/AP, FBCF,
# estoques, exportações, importações (valores a preços correntes)


def baixar():
    baixadas, erros = [], {}
    try:
        base = sidra(8880, PMC["variaveis"], classificacoes=PMC["classificacoes"])
        salvar_cache(PASTA, "pmc", base)
        baixadas.append("pmc")
    except Exception as exc:
        erros["pmc"] = str(exc)
    try:
        base = sidra(1846, "585", classificacoes={"c11255": PIB_CATEGORIAS},
                     frequencia="T")
        salvar_cache(PASTA, "pib_setores_demanda", base)
        baixadas.append("pib_setores_demanda")
    except Exception as exc:
        erros["pib_setores_demanda"] = str(exc)
    try:
        base = sgs(24364, "IBC-BR (índice, 2002=100, dessazonalizado)")
        salvar_cache(PASTA, "ibc_br", base)
        baixadas.append("ibc_br")
    except Exception as exc:
        erros["ibc_br"] = str(exc)
    return baixadas, erros


def tabelas(data_ref: pd.Timestamp | None = None) -> list[Tabela]:
    saida = []

    base = pd.concat(
        [ler_cache(PASTA, nome) for nome in ("pmc", "ibc_br")], ignore_index=True
    )
    saida.append(Tabela(
        titulo="Atividade mensal — PMC e IBC-BR (índices)",
        df=finalizar(base, "estoque", "M", data_ref),
        base=base,
        natureza="estoque", frequencia="M", grafico="linha",
        observacoes=[
            "PMC: número-índice de volume de vendas no comércio varejista "
            "(2022=100), com e sem ajuste sazonal.",
            "IBC-BR: índice dessazonalizado 2002=100 (BCB/SGS 24364).",
        ],
    ))

    pib = ler_cache(PASTA, "pib_setores_demanda")
    saida.append(Tabela(
        titulo="PIB trimestral por setor e componentes da demanda (R$ mi, correntes)",
        df=finalizar(pib, "estoque", "Q", data_ref),
        natureza="estoque", frequencia="Q",
        observacoes=[
            "Valores a preços correntes (SIDRA 1846, v585): natureza estoque "
            "na metodologia do README.",
        ],
    ))
    return saida
