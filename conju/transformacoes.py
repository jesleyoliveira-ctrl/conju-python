# -*- coding: utf-8 -*-
"""Transformações do fluxo padrão de tabelas do projeto.

Implementa a metodologia descrita no README:

1. TABELA BASE (formato longo): ``periodo | indicador | valor``;
2. Funções de acumulado (acumulado no ano e acumulado em 12 meses), que
   precisam ser distintas conforme a natureza da variável:
   - ``fluxo``     -> soma (ex.: saldo de crédito, resultado fiscal em R$);
   - ``variacao``  -> composição de taxas (ex.: IPCA mensal %, PIB tri %);
   - ``estoque``   -> valor do próprio período (ex.: DLSP % do PIB, Selic);
3. TABELAS INTERMEDIÁRIAS 1 (acumulado no ano) e 2 (acumulado em 12 meses);
4. TABELAS INTERMEDIÁRIAS 3 e 4 (variação interanual das acumuladas,
   valor/valor_12m_antes - 1, com ``N/D`` quando a base é zero/vazia);
5. TABELA FINAL (junção): formato largo com as últimas observações da base
   mais as colunas de acumulado no ano e em 12 meses até a data de referência.

A frequência (mensal ou trimestral) entra pelo parâmetro ``janela``:
12 observações para dados mensais, 4 para trimestrais.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

NATUREZAS = ("fluxo", "variacao", "estoque")

COLUNAS_BASE = ["periodo", "indicador", "valor"]


def tabela_base(df: pd.DataFrame) -> pd.DataFrame:
    """Normaliza um DataFrame para o esquema da TABELA BASE.

    Exige/garante colunas ``periodo`` (datetime), ``indicador`` (str) e
    ``valor`` (float), ordenadas por indicador e período, sem duplicatas.
    """
    faltando = set(COLUNAS_BASE) - set(df.columns)
    if faltando:
        raise ValueError(f"Tabela sem as colunas da base {COLUNAS_BASE}: {sorted(faltando)}")
    base = df[COLUNAS_BASE].copy()
    base["periodo"] = pd.to_datetime(base["periodo"])
    base["indicador"] = base["indicador"].astype(str)
    base["valor"] = pd.to_numeric(base["valor"], errors="coerce")
    base = base.dropna(subset=["valor"]).drop_duplicates(["periodo", "indicador"])
    return base.sort_values(["indicador", "periodo"]).reset_index(drop=True)


def _acumular_por_grupo(grupo: pd.DataFrame, natureza: str, janela: int) -> pd.DataFrame:
    """Aplica a acumulação adequada a um único indicador (grupo ordenado)."""
    grupo = grupo.sort_values("periodo").copy()
    if natureza == "fluxo":
        grupo["valor"] = grupo["valor"].cumsum()
    elif natureza == "variacao":
        fator = (1.0 + grupo["valor"] / 100.0).cumprod()
        grupo["valor"] = (fator - 1.0) * 100.0
    elif natureza == "estoque":
        pass  # mantém o valor do próprio período
    else:
        raise ValueError(f"Natureza desconhecida: {natureza!r} (use {NATUREZAS})")
    return grupo


def acumulado_ano(base: pd.DataFrame, natureza: str | dict, data_ref: pd.Timestamp | None = None) -> pd.DataFrame:
    """TABELA INTERMEDIÁRIA 1: acumulado no ano (YTD) até cada período.

    ``natureza`` pode ser uma única string para todos os indicadores ou um
    dict ``indicador -> natureza``. Fluxos somam desde janeiro (ou do 1º
    trimestre); variações compõem as taxas desde o início do ano; estoques
    repetem o valor observado. ``data_ref`` limita o período.
    """
    base = tabela_base(base)
    if data_ref is not None:
        base = base[base["periodo"] <= pd.Timestamp(data_ref)]
    partes = []
    for indicador, grupo in base.groupby("indicador", sort=True):
        natureza_ind = natureza.get(indicador, "estoque") if isinstance(natureza, dict) else natureza
        if natureza_ind == "estoque":
            acumulado = grupo.sort_values("periodo").copy()
        else:
            ano = grupo["periodo"].dt.year
            acumulado = grupo.groupby(ano, group_keys=False).apply(
                _acumular_por_grupo, natureza=natureza_ind, janela=12)
        partes.append(acumulado)
    return pd.concat(partes, ignore_index=True) if partes else base.iloc[0:0]


def acumulado_12m(base: pd.DataFrame, natureza: str | dict, janela: int = 12,
                  data_ref: pd.Timestamp | None = None) -> pd.DataFrame:
    """TABELA INTERMEDIÁRIA 2: acumulado nos 12 meses (4 trimestres) terminados em cada período.

    Para fluxos é a soma da janela; para variações, a composição das taxas da
    janela; para estoques, o valor do próprio período.
    """
    base = tabela_base(base)
    if data_ref is not None:
        base = base[base["periodo"] <= pd.Timestamp(data_ref)]
    partes = []
    for indicador, grupo in base.groupby("indicador", sort=True):
        natureza_ind = natureza.get(indicador, "estoque") if isinstance(natureza, dict) else natureza
        grupo = grupo.sort_values("periodo").copy()
        if natureza_ind == "fluxo":
            grupo["valor"] = grupo["valor"].rolling(janela, min_periods=janela).sum()
        elif natureza_ind == "variacao":
            composto = grupo["valor"].rolling(janela, min_periods=janela).apply(
                lambda valores: (1.0 + valores / 100.0).prod() - 1.0, raw=True)
            grupo["valor"] = composto * 100.0
        partes.append(grupo)
    return pd.concat(partes, ignore_index=True) if partes else base.iloc[0:0]


def _deslocar_12m(periodo: pd.Series) -> pd.Series:
    """Desloca um período em 1 ano (12 meses = 4 trimestres)."""
    return periodo - pd.DateOffset(months=12)


def variacao_interanual(acumulada: pd.DataFrame) -> pd.DataFrame:
    """TABELAS INTERMEDIÁRIAS 3 e 4: variação relativa interanual das acumuladas.

    Segue o README: junta a acumulada a ela própria com ``periodo_anterior``
    (= periodo - 1 ano) como chave, anexando ``valor_12m_antes``; calcula
    ``valor / valor_12m_antes - 1`` (em decimal). Bases zero ou ausentes
    geram NaN (exibido como ``N/D`` na camada de formatação).
    """
    acumulada = tabela_base(acumulada)
    anterior = acumulada.rename(columns={"periodo": "periodo_anterior", "valor": "valor_12m_antes"})
    comparada = acumulada.copy()
    comparada["periodo_anterior"] = _deslocar_12m(comparada["periodo"])
    comparada = comparada.merge(anterior, on=["indicador", "periodo_anterior"], how="left")
    with np.errstate(divide="ignore", invalid="ignore"):
        comparada["valor"] = comparada["valor"] / comparada["valor_12m_antes"] - 1.0
    sem_base = comparada["valor_12m_antes"].isna() | (comparada["valor_12m_antes"] == 0)
    comparada.loc[sem_base, "valor"] = pd.NA
    return comparada[["periodo", "indicador", "valor", "valor_12m_antes"]]


def tabela_final(base: pd.DataFrame, ti1: pd.DataFrame, ti2: pd.DataFrame,
                 n_ultimas: int = 3, data_ref: pd.Timestamp | None = None,
                 frequencia: str = "M") -> pd.DataFrame:
    """TABELA FINAL: junção da base (últimas observações, em largo) com os acumulados.

    Linhas = indicadores; colunas = últimos ``n_ultimas`` períodos da base +
    'Ac. no ano (até <ref>)' (TI1) + 'Ac. em 12 meses (até <ref>)' (TI2),
    ambos avaliados no último período disponível (ou em ``data_ref``).
    ``frequencia`` ('M' mensal ou 'Q' trimestral) define o rótulo dos períodos.
    """
    base = tabela_base(base)
    if data_ref is not None:
        base = base[base["periodo"] <= pd.Timestamp(data_ref)]
    if base.empty:
        return pd.DataFrame()

    periodos = sorted(base["periodo"].unique())
    ultimos = pd.to_datetime(periodos[-n_ultimas:])
    recorte = base[base["periodo"].isin(ultimos)]
    largo = recorte.pivot(index="indicador", columns="periodo", values="valor")

    ref = ultimos[-1]
    rotulo = _rotulo_periodo(ref, frequencia)
    ac_ano = _ultimo_por_indicador(ti1, ref)
    ac_12m = _ultimo_por_indicador(ti2, ref)
    largo[f"Ac. no ano (até {rotulo})"] = ac_ano
    largo[f"Ac. em 12 meses (até {rotulo})"] = ac_12m

    largo.columns = [_rotulo_periodo(col, frequencia) if not isinstance(col, str) else col
                     for col in largo.columns]
    return largo.reset_index().rename(columns={"index": "indicador"})


def _ultimo_por_indicador(acumulada: pd.DataFrame, ref: pd.Timestamp) -> pd.Series:
    acumulada = tabela_base(acumulada)
    acumulada = acumulada[acumulada["periodo"] <= ref]
    return acumulada.groupby("indicador")["valor"].last()


def _rotulo_periodo(periodo: pd.Timestamp, frequencia: str = "M") -> str:
    """Formata um período em pt-BR: 'out/2026', 'T3/2026' ou '2026' (anual)."""
    periodo = pd.Timestamp(periodo)
    if frequencia.upper() == "A":
        return f"{periodo.year}"
    if frequencia.upper().startswith("Q"):
        trimestre = (periodo.month - 1) // 3 + 1
        return f"T{trimestre}/{periodo.year}"
    return f"{periodo.month:02d}/{periodo.year}"
