# -*- coding: utf-8 -*-
"""Grupo 4 — Política Monetária.

Tarefas (feedback por aluno/tabela):

- **Y. (Selic)**: mantida a série SGS 432 (taxa Selic meta, diária),
  agregada para mensal pelo último valor do mês.
- **S. (meta + IPCA)**: o material original combinava a meta (SGS 13521)
  com IGP-M (189) — a tarefa, porém, pede IPCA. Corrigido: meta 13521 +
  IPCA total da SIDRA 1737 (v63 variação mensal; v2265 acumulada em 12
  meses). O notebook da "Cópia de Untitled0" (meta + IGP-M) foi movido
  para esta pasta.
- **k. (IPCA por componentes)**: ``grupo4_ipca_total.ipynb`` estava
  vazio. Implementado com a SIDRA 7060 (v63 variação mensal e v66 peso
  mensal, 9 grupos da classificação c315), permitindo o gráfico de
  contribuição/pizza por grupo.
- **J. (crédito)**: mantidas as 9 séries SGS de estoque de crédito por
  setor (R$ mi) usadas pelo grupo, agora com gráfico pizza/treemap.

O arquivo "Grupo 6: Taxa de Juros" (taxas de política monetária da
América Latina via BIS) foi movido para o Grupo 6.
"""
from __future__ import annotations

import pandas as pd

from ..dados import ler_cache, mensalizar, salvar_cache, sgs, sidra
from . import Tabela, finalizar

PASTA = "g4_politica_monetaria"
NOME = "Grupo 4 — Política Monetária"
DESCRICAO = "Selic, meta de inflação, IPCA total e por grupos, crédito por setor."

CREDITO_SERIES = {
    20539: "Crédito total",
    20540: "PJ - Total",
    20543: "PJ - Recursos livres",
    20594: "PJ - Recursos direcionados",
    20541: "PF - Total",
    20570: "PF - Recursos livres",
    20606: "PF - Recursos direcionados",
    20607: "PF - Crédito rural",
    20610: "PF - Financiamento imobiliário",
}
IPCA_GRUPOS = "7170,7445,7486,7558,7625,7660,7712,7766,7786"


def baixar():
    baixadas, erros = [], {}

    def _baixar(nome, funcao):
        try:
            resultado = funcao()
            salvar_cache(PASTA, nome, resultado)
            baixadas.append(nome)
        except Exception as exc:
            erros[nome] = str(exc)

    _baixar("selic_meta", lambda: mensalizar(sgs(432, "Selic meta (% a.a.)"), "ultimo"))
    _baixar("meta_inflacao", lambda: sgs(13521, "Meta de inflação (% a.a.)"))
    _baixar(
        "ipca_total",
        lambda: sidra(1737, "63,2265"),
    )
    _baixar(
        "ipca_grupos",
        lambda: sidra(
            7060, "63,66",
            classificacoes={"c315": IPCA_GRUPOS},
        ),
    )
    for nome, series in CREDITO_SERIES.items():
        _baixar(f"credito_{nome}", lambda c=nome, r=series: sgs(c, r, "01/01/2023"))
    return baixadas, erros


def _natureza_ipca(base: pd.DataFrame) -> dict[str, str]:
    """Variação mensal compõe; peso e acumulada 12m são estoques."""
    return {
        indicador: ("variacao" if "Variação mensal" in indicador else "estoque")
        for indicador in base["indicador"].unique()
    }


def _contribuicao_grupos(ipca_grupos: pd.DataFrame) -> pd.DataFrame:
    """Contribuição de cada grupo do IPCA (p.p.) = peso × variação / 100.

    Usada no gráfico de barras (pizza não aceita contribuições negativas).
    """
    var = ipca_grupos[ipca_grupos["indicador"].str.contains("Variação mensal")].copy()
    var["indicador"] = var["indicador"].str.replace("IPCA - Variação mensal - ", "", regex=False)
    peso = ipca_grupos[ipca_grupos["indicador"].str.contains("Peso mensal")].copy()
    peso["indicador"] = peso["indicador"].str.replace("IPCA - Peso mensal - ", "", regex=False)
    m = var.merge(peso, on=["periodo", "indicador"], suffixes=("_var", "_peso"))
    m["valor"] = m["valor_var"] * m["valor_peso"] / 100
    return m[["periodo", "indicador", "valor"]]


def _meta_mensal(meta: pd.DataFrame, ate: pd.Timestamp) -> pd.DataFrame:
    """Meta anual repetida em cada mês (vigente no mês), até ``ate``.

    Necessário para exibir a meta (SGS 13521, uma observação por ano) na
    mesma tabela mensal da Selic sem perder a linha no recorte final.
    """
    mensal = (
        meta.assign(periodo=pd.to_datetime(meta["periodo"]))
        .set_index("periodo")
        .resample("MS")
        .ffill()
    )
    meses = pd.date_range(mensal.index.min(), ate, freq="MS", name="periodo")
    return mensal.reindex(meses).ffill().reset_index()


def tabelas(data_ref: pd.Timestamp | None = None) -> list[Tabela]:
    selic = ler_cache(PASTA, "selic_meta")
    juros = pd.concat(
        [selic, _meta_mensal(ler_cache(PASTA, "meta_inflacao"), selic["periodo"].max())],
        ignore_index=True,
    )
    ipca_total = ler_cache(PASTA, "ipca_total")
    ipca_grupos = ler_cache(PASTA, "ipca_grupos")
    credito = pd.concat(
        [
            ler_cache(PASTA, f"credito_{codigo}")
            for codigo in CREDITO_SERIES
        ],
        ignore_index=True,
    )

    return [
        Tabela(
            titulo="Juros — Selic meta e meta de inflação (% a.a., mensal)",
            df=finalizar(juros, "estoque", "M", data_ref),
            base=juros,
            natureza="estoque", frequencia="M", grafico="linha",
            observacoes=[
                "Selic: último valor do mês da série diária (SGS 432).",
                "Meta (anual) repetida por mês vigente, apenas para exibição.",
            ],
        ),
        Tabela(
            titulo="IPCA — variação mensal e acumulada em 12 meses (%)",
            df=finalizar(ipca_total, _natureza_ipca(ipca_total), "M", data_ref),
            base=ipca_total,
            natureza="variacao", frequencia="M", grafico="linha",
            observacoes=[
                "Tarefa S. corrigida: IPCA (1737) no lugar do IGP-M.",
            ],
        ),
        Tabela(
            titulo="IPCA por grupos — variação mensal (%) e peso (%)",
            df=finalizar(ipca_grupos, _natureza_ipca(ipca_grupos), "M", data_ref),
            base=_contribuicao_grupos(ipca_grupos),
            natureza="variacao", frequencia="M", grafico="barras",
            observacoes=[
                "Contribuição por grupo = peso × variação / 100 (gráfico).",
            ],
        ),
        Tabela(
            titulo="Estoque de crédito por setor (R$ mi, mensal)",
            df=finalizar(credito, "estoque", "M", data_ref),
            base=credito,
            natureza="estoque", frequencia="M", grafico="pizza",
        ),
    ]
