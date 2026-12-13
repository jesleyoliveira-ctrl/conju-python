# -*- coding: utf-8 -*-
"""Painel de Conjuntura — dashboard Streamlit com uma aba por grupo de alunos.

Execução::

    streamlit run app.py

Na primeira execução (cache vazio) as tabelas de todos os grupos são
baixadas das fontes oficiais para ``cache/``; depois o painel lê apenas o
cache — as APIs só voltam a ser chamadas pelo botão "Atualizar dados".
A data de referência recorta tabelas e gráficos; o relatório (aba final,
bônus minimalista) envia as tabelas como contexto para um endpoint
OpenAI-compatível cuja URL, modelo e chave são indicados na própria aba —
a chave existe só em memória e nunca é gravada.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st
from st_aggrid import AgGrid, GridOptionsBuilder

from conju.config import LLM_BASE_URL_PADRAO, LLM_MODEL_PADRAO, PASTA_CACHE
from conju.grupos import baixar_tudo, tabelas_de_todos
from conju.relatorio import gerar_relatorio
from conju.viz import grafico_barras, grafico_linha, grafico_pizza

st.set_page_config(
    page_title="Painel de Conjuntura",
    page_icon="📈",
    layout="wide",
)

st.markdown(
    """
    <style>
      .block-container {padding-top: 1.2rem; padding-bottom: 3rem;}
      h1 {margin-bottom: 0.1rem;}
      div[data-testid="stCaptionContainer"] {color: #666;}
      .streamlit-expanderHeader {font-size: 0.95rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

ABAS = [
    ("Atividade", "g1"),
    ("Trabalho", "g2"),
    ("Fiscal", "g3"),
    ("Monetária", "g4"),
    ("Externo", "g5"),
    ("América Latina", "g6"),
    ("Geopolítica", "g7"),
    ("Relatório", None),
]


def _numero_ptbr(valor: float) -> str:
    texto = f"{valor:,.2f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def _tabela_exibicao(df: pd.DataFrame) -> pd.DataFrame:
    """Cópia para exibição com números formatados em pt-BR."""
    saida = df.copy()
    for coluna in saida.columns[1:]:
        saida[coluna] = [
            "" if pd.isna(v) else _numero_ptbr(v) for v in saida[coluna]
        ]
    return saida


@st.cache_data(ttl=300, show_spinner=False)
def _tabelas(data_ref_iso: str) -> dict[str, list]:
    return tabelas_de_todos(pd.Timestamp(data_ref_iso))


# --------------------------------------------------------------------------- #
# Barra lateral: data de referência, download do cache e status
# --------------------------------------------------------------------------- #
with st.sidebar:
    st.title("Painel de Conjuntura")
    st.caption(
        "Tabelas dos grupos de alunos sobre fontes oficiais (BCB, IBGE, "
        "Ipeadata, OCDE, Banco Mundial e BIS), metodologia do README."
    )
    data_ref = st.date_input(
        "Data de referência",
        value=pd.Timestamp.today().normalize(),
        help="Tabelas e gráficos usam apenas observações até esta data.",
    )
    data_ref = pd.Timestamp(data_ref)

    if "inicializado" not in st.session_state:
        st.session_state.inicializado = True
        if not any(PASTA_CACHE.rglob("*.csv")):
            with st.spinner("Primeira execução: baixando as tabelas de todos os grupos..."):
                st.session_state.resumo_download = baixar_tudo()
            _tabelas.clear()

    if st.button("Atualizar dados (fontes oficiais)", width="stretch"):
        with st.spinner("Baixando as tabelas de todos os grupos..."):
            st.session_state.resumo_download = baixar_tudo()
        _tabelas.clear()

    if (resumo := st.session_state.get("resumo_download")) is not None:
        falhas = resumo[resumo["status"] != "ok"]
        if falhas.empty:
            st.success(f"{len(resumo)} tabelas baixadas sem falhas.")
        else:
            st.warning(f"{len(falhas)} tabela(s) com falha — as demais foram baixadas.")
            st.dataframe(falhas, width="stretch", hide_index=True)

    arquivos = list(PASTA_CACHE.rglob("*.csv"))
    st.caption(f"Cache local: {len(arquivos)} tabela(s) em `{PASTA_CACHE}/`.")

todas = _tabelas(data_ref.isoformat())

st.title("Painel de Conjuntura")
st.caption(
    f"Observações até **{data_ref.strftime('%d/%m/%Y')}** — apenas o observado, "
    "sem interpolação."
)
abas = st.tabs([rotulo for rotulo, _ in ABAS])

for indice, aba in enumerate(abas[:-1]):
    sufixo = ABAS[indice][1]
    with aba:
        nome_grupo = list(todas)[indice]
        tabelas = todas[nome_grupo]
        st.header(nome_grupo)
        if not tabelas:
            st.warning(
                "Cache ausente para este grupo — clique em "
                "“Atualizar dados” na barra lateral."
            )
            continue
        for tabela in tabelas:
            st.subheader(tabela.titulo)
            grade = GridOptionsBuilder.from_dataframe(_tabela_exibicao(tabela.df))
            grade.configure_default_column(resizable=True, filter=False)
            AgGrid(
                _tabela_exibicao(tabela.df),
                gridOptions=grade.build(),
                key=f"grade-{sufixo}-{tabela.titulo}",
                enable_enterprise_modules=False,
                theme="streamlit",
                allow_unsafe_jscode=False,
            )
            if tabela.observacoes:
                st.caption(" • ".join(tabela.observacoes))
            if tabela.grafico and tabela.base is not None:
                base = tabela.base.copy()
                base = base[base["periodo"] <= data_ref]
                if tabela.grafico == "linha":
                    st.plotly_chart(
                        grafico_linha(base, tabela.titulo),
                        width="stretch",
                    )
                elif tabela.grafico == "pizza":
                    st.plotly_chart(
                        grafico_pizza(base, tabela.titulo, ultima_data=data_ref),
                        width="stretch",
                    )
                elif tabela.grafico == "barras":
                    st.plotly_chart(
                        grafico_barras(base, tabela.titulo),
                        width="stretch",
                    )

# --------------------------------------------------------------------------- #
# Aba bônus: relatório de conjuntura via LLM OpenAI-compatível
# --------------------------------------------------------------------------- #
with abas[-1]:
    st.header("Relatório de conjuntura")
    st.caption(
        "As TABELAS FINAIS (até a data de referência) entram como contexto "
        "de um prompt que replica a análise de abertura de um boletim. "
        "A chave fica apenas em memória: não é gravada em arquivo, cache ou log."
    )
    with st.expander("Configuração do modelo (endpoint OpenAI-compatível)"):
        base_url = st.text_input(
            "URL base da API", value=LLM_BASE_URL_PADRAO,
            help="Ex.: https://llm.grupo.pro.br/v1 ou https://ai.distintive.com.br/v1",
        )
        modelo = st.text_input("Modelo", value=LLM_MODEL_PADRAO)
        chave = st.text_input("Chave da API (API key)", type="password")

    if st.button("Gerar relatório", type="primary"):
        if not chave:
            st.error("Informe a chave da API no campo acima (ela não é gravada).")
        else:
            try:
                with st.spinner("Gerando o relatório a partir das tabelas..."):
                    texto = gerar_relatorio(
                        todas,
                        base_url=base_url,
                        api_key=chave,
                        modelo=modelo,
                        data_ref=data_ref.strftime("%d/%m/%Y"),
                    )
                st.markdown(texto)
            except Exception as exc:
                st.error(f"Falha ao chamar o modelo: {exc}")
