# -*- coding: utf-8 -*-
"""Camada de acesso a dados do projeto de conjuntura.

Baixa séries das fontes oficiais, devolve tudo no esquema da TABELA BASE
(``periodo | indicador | valor``) e persiste o resultado em CSVs na pasta
``cache/`` (uma subpasta por grupo). O dashboard e o relatório leem
exclusivamente do cache, de modo que a plataforma funcione mesmo quando
alguma API está fora do ar (comum em horários de divulgção).

Fontes e endpoints REST (todos verificados empiricamente em dez/2026):

- **BCB/SGS** — ``https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados``
  (JSON; datas DD/MM/YYYY; a API sofre 503/timeout intermitentes, por isso
  todas as chamadas passam por :func:`_obter_com_retries`).
- **IBGE/SIDRA** — ``https://apisidra.ibge.gov.br/values/t/{t}/n1/all/v/{v}/p/{p}/...``
  (JSON; a primeira linha é legenda de cabeçalho e é descartada; D3C mensal
  ``AAAAMM`` ou trimestral ``AAAAQ``).
- **Ipeadata (OData4)** — ``http://www.ipeadata.gov.br/api/odata4/ValoresSerie(SERCODIGO='{codigo}')``
  (JSON ``value`` com VALDATA/VALVALOR). Usado para CAGED (validado: saldo
  ago/2026 = 165.827, igual ao painel do grupo 2), balança comercial
  (BPAG12_BCX12/BCM12/BC12) e reservas internacionais mensais (BM12_RES12).
- **Banco Mundial** — ``https://api.worldbank.org/v2/country/{ISO3;...}/indicator/{codigo}?format=json&per_page=1000``
  (a resposta útil é o segundo elemento do JSON).
- **BIS** — ``https://stats.bis.org/api/v1/data/WS_CBPOL/M.{paises}/all?format=csvfile``
  (CSV com colunas TIME_PERIOD/OBS_VALUE).
- **DBnomics/OECD** — ``https://api.db.nomics.world/v22/series/OECD/DSD_NAMAIN1@DF_QNA``
  (JSON; PIB trimestral em volume, transformação GY = var. % interanual).

Convenções:

- valores vindos como string ``"..."``/``"-"`` (SIGA/SIDRA) viram ``NaN``;
- períodos sempre como ``pandas.Timestamp`` no primeiro dia do mês/trimestre/ano;
- o nome do indicador é construído a partir dos rótulos da própria fonte,
  nunca inventado aqui.
"""
from __future__ import annotations

import time
from pathlib import Path

import pandas as pd
import requests

from .config import PASTA_CACHE

COLUNAS_BASE = ["periodo", "indicador", "valor"]

# Cabeçalhos HTTP mínimos; o FMI rejeita requisições sem User-Agent de navegador.
CABECALHOS = {"User-Agent": "Mozilla/5.0 (conju-python; uso educacional)"}

TENTATIVAS = 4
PAUSA_SEGUNDOS = 5


class ErroFonte(RuntimeError):
    """Falha de download depois de todas as tentativas."""


def _obter_com_retries(url: str, params: dict | None = None,
                       aceitavel=None) -> requests.Response:
    """GET com tentativas repetidas (a API do BCB oscila entre 503 e timeout).

    ``aceitavel(resposta)`` devolve True quando a resposta deve ser usada
    (status 200 por padrão); permite tratar códigos determinísticos — ex.:
    o 406 do SGS para janelas de mais de 10 anos em séries diárias — sem
    queimar as tentativas.
    """
    ultimo: Exception | None = None
    for tentativa in range(TENTATIVAS):
        try:
            resposta = requests.get(url, params=params, timeout=60, headers=CABECALHOS)
            ok = resposta.status_code == 200 if aceitavel is None else aceitavel(resposta)
            if ok:
                return resposta
            ultimo = ErroFonte(f"HTTP {resposta.status_code} em {url}")
        except requests.RequestException as exc:  # timeout, DNS, conexão
            ultimo = exc
        time.sleep(PAUSA_SEGUNDOS * (tentativa + 1))
    raise ErroFonte(f"Falha ao acessar {url}: {ultimo}") from ultimo


def _eh_json(resposta: requests.Response) -> bool:
    return resposta.text.lstrip()[:1] in "{["


def _para_base(linhas: list[dict], col_periodo: str, col_indicador: str) -> pd.DataFrame:
    """Monta a TABELA BASE a partir de dicionários já rotulados."""
    df = pd.DataFrame(linhas, columns=[col_periodo, col_indicador, "valor"])
    df["periodo"] = pd.to_datetime(df["periodo"])
    df["valor"] = pd.to_numeric(df["valor"], errors="coerce")
    df = df.dropna(subset=["valor"])
    return df[COLUNAS_BASE]


# --------------------------------------------------------------------------- #
# BCB / SGS
# --------------------------------------------------------------------------- #
def sgs(codigo: int, indicador: str, inicio: str = "01/01/2000") -> pd.DataFrame:
    """Baixa uma série do SGS do Banco Central.

    ``inicio`` em DD/MM/AAAA. Séries **diárias** aceitam janela de no
    máximo 10 anos (erro 406); nesses casos a consulta é refeita com a
    janela de ~10 anos até hoje — suficiente para os gráficos do
    boletim. Séries diárias são devolvidas com período diário (dia);
    use :func:`mensalizar` para agregá-las em mês. O formato pedido é
    CSV (``"data";"valor"``, decimal vírgula), o mesmo do etl.py de
    referência — mais estável que o ``formato=json``.
    """
    url = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"
    params = {"dataInicial": inicio, "formato": "csv"}

    def _aceita(resposta: requests.Response) -> bool:
        if resposta.status_code == 406:  # janela diária longa demais (determinístico)
            return True
        return resposta.status_code == 200 and _eh_csv_sgs(resposta.text)

    resposta = _obter_com_retries(url, params, aceitavel=_aceita)
    if not _eh_csv_sgs(resposta.text):  # era o 406: refaz com janela curta
        hoje = pd.Timestamp.today().normalize()
        params = {
            "dataInicial": (hoje - pd.DateOffset(years=9, months=11)).strftime("%d/%m/%Y"),
            "dataFinal": hoje.strftime("%d/%m/%Y"),
            "formato": "csv",
        }
        resposta = _obter_com_retries(url, params)
    linhas = _ler_csv_sgs(resposta.text)
    registros = [
        (pd.to_datetime(data, format="%d/%m/%Y"), indicador, valor)
        for data, valor in linhas
    ]
    return _para_base(registros, "periodo", "indicador")


def _eh_csv_sgs(texto: str) -> bool:
    return texto.lstrip().startswith('"data"')


def _ler_csv_sgs(texto: str) -> list[tuple[str, float]]:
    from io import StringIO

    bruto = pd.read_csv(StringIO(texto), sep=";", decimal=",")
    bruto = bruto.dropna(subset=["valor"])
    return list(zip(bruto["data"], bruto["valor"]))


def mensalizar(base: pd.DataFrame, como: str = "ultimo") -> pd.DataFrame:
    """Agrega uma base de frequência diária (ou irregular) em mensal.

    ``como``: ``"ultimo"`` (valor no fim do mês, ex.: Selic meta) ou
    ``"media"`` (média do mês, ex.: câmbio).
    """
    df = base.copy()
    df["periodo"] = df["periodo"].dt.to_period("M").dt.to_timestamp()
    if como == "media":
        agregado = df.groupby(["periodo", "indicador"], as_index=False)["valor"].mean()
    else:
        agregado = df.groupby(["periodo", "indicador"], as_index=False)["valor"].last()
    return agregado[COLUNAS_BASE]


# --------------------------------------------------------------------------- #
# IBGE / SIDRA
# --------------------------------------------------------------------------- #
def sidra(
    tabela: int,
    variaveis: str,
    indicadores: dict[str, str] | None = None,
    periodo: str = "all",
    classificacoes: dict[str, str] | None = None,
    frequencia: str = "M",
) -> pd.DataFrame:
    """Baixa uma consulta da API SIDRA/IBGE já no esquema da TABELA BASE.

    Parâmetros:

    - ``variaveis``: códigos separados por vírgula (a dimensão ``v``);
    - ``indicadores``: renomeia (código da variável -> rótulo desejado).
      Sem renomeação, usa-se o rótulo devolvido pela própria API (D2N);
    - ``periodo``: ``all``, ``last N`` ou lista de períodos;
    - ``classificacoes``: pares ``c{código}`` -> ``"cat1,cat2"``. As
      categorias (D4N) entram como sufixo do indicador quando há mais de
      uma (ex.: ``PIB - Agropecuária``); com uma única categoria o sufixo
      é omitido.
    - ``frequencia``: ``"M"`` (mensal, D3C=AAAAMM), ``"T"`` (trimestral,
      D3C=AAAAQ) ou ``"A"`` (anual).

    A primeira linha da resposta é descartada (legenda de cabeçalho).
    """
    caminho = f"https://apisidra.ibge.gov.br/values/t/{tabela}/n1/all/v/{variaveis}/p/{periodo}"
    if classificacoes:
        for chave, categorias in classificacoes.items():
            caminho += f"/{chave}/{categorias}"
    resposta = _obter_com_retries(caminho, aceitavel=_eh_json)
    linhas = []
    for registro in resposta.json()[1:]:
        periodo_codigo = str(registro["D3C"])
        if frequencia.upper() in ("Q", "T"):
            # trimestral: D3C = AAAA + "0" + trimestre (ex.: 202603 = T3/2026)
            ano, trimestre = periodo_codigo[:4], int(periodo_codigo[4:6])
            momento = pd.Timestamp(year=int(ano), month=3 * trimestre - 2, day=1)
        elif frequencia.upper() == "A" or len(periodo_codigo) == 4:
            momento = pd.to_datetime(periodo_codigo, format="%Y")
        else:
            momento = pd.to_datetime(periodo_codigo, format="%Y%m")
        codigo_variavel = str(registro["D2C"])
        nome = (indicadores or {}).get(codigo_variavel, str(registro["D2N"]))
        if "D4N" in registro and str(registro.get("D4N", "")).strip() not in ("", "Total", "Brasil"):
            nome = f"{nome} - {registro['D4N']}"
        valor = str(registro["V"]).replace(",", ".")
        if valor in ("...", "-", "..", ""):
            continue
        linhas.append((momento, nome, valor))
    df = _para_base(linhas, "periodo", "indicador")
    df["indicador"] = (
        df["indicador"]
        .str.replace(r"^\d+\.\s*", "", regex=True)  # remove numeração dos grupos
        .str.strip()
    )
    return df


# --------------------------------------------------------------------------- #
# Ipeadata
# --------------------------------------------------------------------------- #
def ipeadata(codigo: str, indicador: str) -> pd.DataFrame:
    """Baixa uma série mensal/anual do Ipeadata (espelho de BCB/MTE/MDIC)."""
    url = f"http://www.ipeadata.gov.br/api/odata4/ValoresSerie(SERCODIGO='{codigo}')?$format=json"
    resposta = _obter_com_retries(url, aceitavel=_eh_json)
    linhas = []
    for registro in resposta.json()["value"]:
        # VALDATA vem com fuso ("-02:00"/"-03:00" mistos): normaliza p/ UTC e remove o fuso
        momento = pd.to_datetime(registro["VALDATA"], utc=True).tz_localize(None).normalize()
        valor = registro.get("VALVALOR")
        if valor is None:
            continue
        linhas.append((momento, indicador, valor))
    return _para_base(linhas, "periodo", "indicador")


# --------------------------------------------------------------------------- #
# Banco Mundial
# --------------------------------------------------------------------------- #
def banco_mundial(
    indicador: str,
    paises: str,
    inicio: int = 1990,
    fim: int = 2035,
) -> pd.DataFrame:
    """Baixa um indicador anual do Banco Mundial para um ou mais países.

    ``paises``: códigos ISO3 separados por ``;`` (ex.: ``BRA;ARG``); aceita
    agregados como ``WLD`` (mundo) e ``EUU`` (zona do euro).
    """
    url = f"https://api.worldbank.org/v2/country/{paises}/indicator/{indicador}"
    resposta = _obter_com_retries(
        url, params={"format": "json", "date": f"{inicio}:{fim}", "per_page": 2000},
        aceitavel=_eh_json,
    )
    linhas = []
    for registro in resposta.json()[1]:
        if registro["value"] is None:
            continue
        pais = registro["country"]["value"]
        linhas.append((pd.Timestamp(year=int(registro["date"]), month=1, day=1), pais, registro["value"]))
    return _para_base(linhas, "periodo", "indicador")


# --------------------------------------------------------------------------- #
# BIS
# --------------------------------------------------------------------------- #
def bis_politica_monetaria(paises: list[str], inicio: str = "2014-01") -> pd.DataFrame:
    """Taxa de política monetária (WS_CBPOL) mensal de vários países (BIS).

    ``paises`` usa os códigos do BIS (AR, BR, CL, CO, MX...). Uma única
    requisição ``M/all`` traz todas as áreas; o resultado é filtrado em
    seguida (a notação composta ``M.AR.BR...`` devolve só a primeira área).
    """
    url = "https://stats.bis.org/api/v1/data/WS_CBPOL/M/all"
    resposta = _obter_com_retries(url, params={"startPeriod": inicio, "format": "csvfile"})
    from io import StringIO

    bruto = pd.read_csv(StringIO(resposta.text))
    bruto = bruto[bruto["REF_AREA"].isin(paises)]
    linhas = []
    for _, linha in bruto.iterrows():
        momento = pd.to_datetime(linha["TIME_PERIOD"]).to_period("M").to_timestamp()
        linhas.append((momento, str(linha["REF_AREA"]), float(linha["OBS_VALUE"])))
    return _para_base(linhas, "periodo", "indicador")


# --------------------------------------------------------------------------- #
# DBnomics (OECD)
# --------------------------------------------------------------------------- #
def dbnomics(
    provedor: str,
    conjunto: str,
    dimensoes: dict[str, list[str]],
) -> pd.DataFrame:
    """Baixa séries do DBnomics com observações, com rótulo por país.

    O rótulo do indicador é o código ISO da área (``REF_AREA``); quando a
    série não tem ``REF_AREA``, usa o código da série.
    """
    import json as _json

    url = f"https://api.db.nomics.world/v22/series/{provedor}/{conjunto}"
    resposta = _obter_com_retries(
        url,
        params={
            "dimensions": _json.dumps(dimensoes),
            "observations": "1",
            "format": "json",
            "limit": 1000,
        },
        aceitavel=_eh_json,
    )
    linhas = []
    for serie in resposta.json()["series"]["docs"]:
        rotulo = serie["dimensions"].get("REF_AREA") or serie["series_code"]
        for momento, valor in zip(serie["period"], serie["value"]):
            if valor is None:
                continue
            # periodos "AAAA-Qn" ou "AAAA" ou "AAAA-MM"
            momento = str(momento)
            if "-Q" in momento:
                ano, trimestre = momento.split("-Q")
                data = pd.Timestamp(year=int(ano), month=3 * int(trimestre) - 2, day=1)
            elif len(momento) == 4:
                data = pd.Timestamp(year=int(momento), month=1, day=1)
            else:
                data = pd.to_datetime(momento)
            linhas.append((data, rotulo, valor))
    return _para_base(linhas, "periodo", "indicador")


# --------------------------------------------------------------------------- #
# Cache em CSV
# --------------------------------------------------------------------------- #
def salvar_cache(grupo: str, nome: str, base: pd.DataFrame) -> Path:
    """Grava uma TABELA BASE em ``cache/{grupo}/{nome}.csv`` (utf-8-sig)."""
    pasta = PASTA_CACHE / grupo
    pasta.mkdir(parents=True, exist_ok=True)
    caminho = pasta / f"{nome}.csv"
    base.to_csv(caminho, index=False, encoding="utf-8-sig")
    return caminho


def ler_cache(grupo: str, nome: str) -> pd.DataFrame:
    """Lê uma TABELA BASE do cache (levanta FileNotFoundError se ausente)."""
    caminho = PASTA_CACHE / grupo / f"{nome}.csv"
    base = pd.read_csv(caminho, encoding="utf-8-sig")
    return _para_base(base.to_dict("records"), "periodo", "indicador")
