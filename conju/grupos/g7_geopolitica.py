# -*- coding: utf-8 -*-
"""Grupo 7 — Geopolítica e Credibilidade Institucional.

Tarefas (feedback por aluno/tabela):

- **Y.A. (crescimento do PIB mundial)**: série Banco Mundial
  NY.GDP.MKTP.KD.ZG (mundo, EUA, zona do euro, China, Japão, Brasil),
  mantida; o scraping manual substituído pela chamada REST.
- **A. (inflação global)**: FP.CPI.TOTL.ZG (mesmos agregados), mantida.
- **V. (resultado primário/nominal global)**: GC.NLD.TOTL.GD.ZS para os
  12 países observados no material original, mantida. O notebook está
  nesta pasta (não no Grupo 6, apesar do nome do arquivo).
- **N. (crédito e derivativos)**: o crédito ao setor privado
  (FS.AST.PRVT.GD.ZS) foi mantido via Banco Mundial; a parte de
  derivativos (BIS WS_OTC_DERIV2) usava uma heurística frágil de nomes
  de países numa API que exige timebox e retorna séries gigantes — fica
  como **lacuna documentada**.
- **geopolitica.py / untitled2.py**: o ``untitled2.py`` (raiz) era
  duplicata byte a byte do ``Grupo7/untitled2.py``; a cópia da raiz foi
  removida. Ambos raspavam o site comercial indexbox.io (fonte pagável,
  não reproduzível) para "governo — saldo fiscal global", função
  substituída pelo indicador GC.NLD.TOTL.GD.ZS do Banco Mundial acima.
"""
from __future__ import annotations

import pandas as pd

from ..dados import banco_mundial, ler_cache, salvar_cache
from . import Tabela, finalizar

PASTA = "g7_geopolitica"
NOME = "Grupo 7 — Geopolítica e Credibilidade"
DESCRICAO = "PIB e inflação globais, resultado fiscal, crédito privado (% do PIB)."

# Mesmo conjunto de agregados do geopolitica.py original (apenas o observado)
PAISES_MACRO = "WLD;USA;EUU;CHN"
PAISES_FISCAL = "ARG;BRA;CHL;COL;MEX;USA;EMU;JPN;CHN;IND;GBR;DEU"
PAISES_CREDITO = "WLD;USA;EUU;CHN;BRA"


def baixar():
    baixadas, erros = [], {}

    def _baixar(nome, funcao):
        try:
            resultado = funcao()
            salvar_cache(PASTA, nome, resultado)
            baixadas.append(nome)
        except Exception as exc:
            erros[nome] = str(exc)

    _baixar("pib_global", lambda: banco_mundial("NY.GDP.MKTP.KD.ZG", PAISES_MACRO))
    _baixar("inflacao_global", lambda: banco_mundial("FP.CPI.TOTL.ZG", PAISES_MACRO))
    _baixar("resultado_fiscal", lambda: banco_mundial("GC.NLD.TOTL.GD.ZS", PAISES_FISCAL))
    _baixar("credito_privado", lambda: banco_mundial("FS.AST.PRVT.GD.ZS", PAISES_CREDITO))
    return baixadas, erros


def tabelas(data_ref: pd.Timestamp | None = None) -> list[Tabela]:
    return [
        Tabela(
            titulo="Crescimento do PIB global e grandes economias (% a.a.)",
            df=finalizar(ler_cache(PASTA, "pib_global"), "variacao", "A", data_ref),
            base=ler_cache(PASTA, "pib_global"),
            natureza="variacao", frequencia="A", grafico="linha",
        ),
        Tabela(
            titulo="Inflação global de preços ao consumidor (% a.a.)",
            df=finalizar(ler_cache(PASTA, "inflacao_global"), "variacao", "A", data_ref),
            base=ler_cache(PASTA, "inflacao_global"),
            natureza="variacao", frequencia="A", grafico="linha",
        ),
        Tabela(
            titulo="Resultado fiscal (primário/nominal) global (% do PIB)",
            df=finalizar(ler_cache(PASTA, "resultado_fiscal"), "estoque", "A", data_ref),
            base=ler_cache(PASTA, "resultado_fiscal"),
            natureza="estoque", frequencia="A",
            observacoes=[
                "12 países observados no material original (V.); "
                "derivativos OTC do BIS: lacuna documentada (ver cabeçalho do módulo).",
            ],
        ),
        Tabela(
            titulo="Crédito doméstico ao setor privado (% do PIB)",
            df=finalizar(ler_cache(PASTA, "credito_privado"), "estoque", "A", data_ref),
            base=ler_cache(PASTA, "credito_privado"),
            natureza="estoque", frequencia="A", grafico="linha",
        ),
    ]
