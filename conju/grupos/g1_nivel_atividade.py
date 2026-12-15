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
  texto (código não versionado). A tabela 1846 também traz os componentes
  da demanda (consumo das famílias, consumo público, FBCF, estoques,
  exportações e importações). Oferta (setores) e demanda são identidades
  distintas: cada bloco virou uma TABELA FINAL própria, no formato largo
  dos boletins do GECEBR (linhas = categorias em ordem fixa, colunas =
  últimos trimestres + acumulados), sem misturar os dois.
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

# Oferta (valor adicionado por setor) e demanda são blocos distintos do
# PIB: cada um tem sua TABELA FINAL, com rótulos curtos e ordem fixa
# (última linha = PIB a preços de mercado, como o "Saldo" das tabelas do
# Boletim 11 do GECEBR).
PIB_SETORES = (
    ("Valores a preços correntes - Agropecuária - total", "Agropecuária"),
    ("Valores a preços correntes - Indústria - total", "Indústria"),
    ("Valores a preços correntes - Serviços - total", "Serviços"),
    ("Valores a preços correntes - PIB a preços de mercado", "PIB a preços de mercado"),
)
PIB_DEMANDA = (
    ("Valores a preços correntes - Despesa de consumo das famílias", "Consumo das famílias"),
    ("Valores a preços correntes - Despesa de consumo da administração pública",
     "Consumo da administração pública"),
    ("Valores a preços correntes - Formação bruta de capital fixo", "FBCF"),
    ("Valores a preços correntes - Variação de estoque", "Variação de estoque"),
    ("Valores a preços correntes - Exportação de bens e serviços", "Exportações"),
    ("Valores a preços correntes - Importação de bens e serviços (-)", "Importações (-)"),
    ("Valores a preços correntes - PIB a preços de mercado", "PIB a preços de mercado"),
)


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
    saida.append(_tabela_pib(
        "PIB trimestral por setor (R$ milhões, preços correntes)",
        pib, PIB_SETORES, data_ref,
        "Oferta: valor adicionado por setor; a última linha é o PIB a preços "
        "de mercado (inclui impostos sobre produtos, por isso não é a soma "
        "dos três setores).",
    ))
    saida.append(_tabela_pib(
        "PIB trimestral por componente da demanda (R$ milhões, correntes)",
        pib, PIB_DEMANDA, data_ref,
        "Demanda: consumo (famílias e administração pública), investimento "
        "(FBCF e variação de estoque) e setor externo (exportações menos "
        "importações); a última linha é o PIB a preços de mercado.",
    ))
    return saida


def _tabela_pib(titulo: str, pib: pd.DataFrame, rotulos: tuple,
                data_ref: pd.Timestamp | None, observacao: str) -> Tabela:
    """TABELA FINAL de um bloco do PIB (setores ou demanda), pivoteada.

    Linhas = categorias do bloco em ordem fixa; colunas = últimos
    trimestres + acumulado no ano e em 4 trimestres. Natureza fluxo: os
    acumulados somam os valores correntes (PIB acumulado), como a coluna
    "No ano" das tabelas do Boletim 11 do GECEBR.
    """
    mapa = dict(rotulos)
    bloco = pib[pib["indicador"].isin(mapa)].copy()
    bloco["indicador"] = bloco["indicador"].map(mapa)
    df = finalizar(bloco, "fluxo", "Q", data_ref, n_ultimas=4)
    ordem = [nome for _, nome in rotulos if nome in set(df["indicador"])]
    df = df.set_index("indicador").reindex(ordem).reset_index()
    return Tabela(
        titulo=titulo,
        df=df,
        natureza="fluxo", frequencia="Q",
        observacoes=[
            "Valores a preços correntes (SIDRA 1846, v585).",
            observacao,
            "Ac. no ano e Ac. em 12 meses somam os trimestres correntes "
            "(PIB acumulado), no formato largo das tabelas do Boletim 11 "
            "do GECEBR.",
        ],
    )
