# -*- coding: utf-8 -*-
"""Configurações centrais do projeto de conjuntura (conju).

Caminhos padrão, data de referência e constantes compartilhadas entre os
módulos de dados, visualização e relatório.
"""
from __future__ import annotations

from pathlib import Path

# Raiz do repositório (pasta que contém app.py, conju/, grupos/ e cache/)
RAIZ: Path = Path(__file__).resolve().parent.parent

# Cache das tabelas baixadas das APIs (BCB/SGS, SIDRA/IBGE, Banco Mundial, BIS).
# Regenerável a qualquer momento com `python -m conju baixar`.
PASTA_CACHE: Path = RAIZ / "cache"

# Pasta com os notebooks/scripts originais de cada grupo de alunos,
# reorganizados por tema (documentação do trabalho de cada grupo).
PASTA_GRUPOS: Path = RAIZ / "grupos"

# Configuração do relatório via LLM (API OpenAI-compatível).
# Pode ser sobrescrita por variáveis de ambiente ou pela interface do app.
# Exemplos de endpoints compatíveis: https://llm.grupo.pro.br/v1 ,
# https://ai.distintive.com.br/v1 .
LLM_BASE_URL_PADRAO = "https://llm.grupo.pro.br/v1"
LLM_API_KEY_PADRAO = ""  # nunca versionar chaves; usar env LLM_API_KEY
LLM_MODEL_PADRAO = "ipeagpt"

# Idioma oficial do projeto: português brasileiro (tabelas, gráficos e textos).
