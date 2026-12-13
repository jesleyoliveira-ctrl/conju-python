# -*- coding: utf-8 -*-
"""Geração do relatório de conjuntura via LLM (API OpenAI-compatível).

Fluxo (bônus minimalista, inspirado em rodrigoesborges/macro_relatorio_insp):

1. :func:`contexto` compacta as TABELAS FINAIS de todos os grupos em
   texto markdown (títulos, últimas linhas e acumulados);
2. :func:`gerar_relatorio` envia o contexto com um prompt de analista de
   conjuntura para qualquer endpoint **OpenAI-compatível** — a URL base,
   a chave e o modelo são configuráveis pelo usuário
   (ex.: llm.grupo.pro.br/v1 ou ai.distintive.com.br/v1).

A chave nunca é gravada em cache, arquivo ou log: só existe em memória
durante a chamada.
"""
from __future__ import annotations

import pandas as pd

from .config import LLM_API_KEY_PADRAO, LLM_BASE_URL_PADRAO, LLM_MODEL_PADRAO

PROMPT_SISTEMA = (
    "Você é um analista de conjuntura econômica brasileira escrevendo a "
    "seção de abertura de um boletim mensal. Escreva em português brasileiro, "
    "tom sóbrio e minimalista, sem exageros. Use APENAS os dados fornecidos "
    "no contexto: cite números das tabelas, nunca invente valores, datas ou "
    "tendências que não estejam explícitas. Estruture em 4 blocos curtos, com "
    "títulos: 'Atividade', 'Inflação e juros', 'Fiscal' e 'Externo e global', "
    "cada um com 2 a 4 frases. Encerre com uma linha 'Destaques' com 3 "
    "marcadores. Ao final, em itálico, uma linha com a data de referência dos "
    "dados informada no contexto."
)


def _tabela_markdown(df: pd.DataFrame, max_linhas: int = 12) -> str:
    df = df.fillna("N/D")
    if len(df) > max_linhas:
        df = pd.concat([df.head(max_linhas - 3), df.tail(3)], ignore_index=True)
    return df.to_markdown(index=False)


def contexto(tabelas_por_grupo: dict[str, list], data_ref=None) -> str:
    """Compacta as tabelas de todos os grupos em um contexto markdown."""
    partes = [
        "Dados de conjuntura (TABELAS FINAIS, última observação e acumulados)."
    ]
    if data_ref is not None:
        partes.append(f"Data de referência: {data_ref}.")
    for nome_grupo, tabelas in tabelas_por_grupo.items():
        blocos = [f"## {nome_grupo}"]
        for tabela in tabelas:
            if tabela.df is None or tabela.df.empty:
                continue
            blocos.append(f"### {tabela.titulo}")
            blocos.append(_tabela_markdown(tabela.df))
            for obs in tabela.observacoes:
                blocos.append(f"({obs})")
        if len(blocos) > 1:
            partes.append("\n".join(blocos))
    return "\n\n".join(partes)


def gerar_relatorio(
    tabelas_por_grupo: dict[str, list],
    base_url: str = LLM_BASE_URL_PADRAO,
    api_key: str = LLM_API_KEY_PADRAO,
    modelo: str = LLM_MODEL_PADRAO,
    data_ref=None,
    temperatura: float = 0.2,
) -> str:
    """Gera o texto do relatório de conjuntura a partir das tabelas."""
    from openai import OpenAI  # import tardio: só quando o bônus é usado

    if not api_key:
        raise ValueError(
            "Configure a chave da API (campo 'Chave' na aba Relatório ou "
            "variável de ambiente). A chave não é gravada em nenhum arquivo."
        )
    cliente = OpenAI(base_url=base_url, api_key=api_key)
    resposta = cliente.chat.completions.create(
        model=modelo,
        temperature=temperatura,
        messages=[
            {"role": "system", "content": PROMPT_SISTEMA},
            {"role": "user", "content": contexto(tabelas_por_grupo, data_ref)},
        ],
    )
    return resposta.choices[0].message.content
