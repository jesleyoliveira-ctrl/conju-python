# -*- coding: utf-8 -*-
"""Grupo 5 — Setor Externo.

Tarefas (feedback por aluno/tabela):

- **M. (câmbio e reservas)**: o ``grupo_5.ipynb`` entregue estava vazio.
  Implementado do zero com validação empírica: câmbio SGS 1 (R$/US$,
  diária, agregada pela média mensal) e reservas internacionais mensais
  via Ipeadata ``BM12_RES12`` (US$ mi; nov/2026 = 359.797, compatível
  com o estoque ~US$ 360 bi). Os códigos SGS 3696/3697/3698 devolvem
  valores ~5,5 (câmbio, não reservas) e o 3543 é anual — por isso o
  espelho mensal do Ipeadata.
- **S.R. (balança comercial)**: idem, implementada do zero via Ipeadata
  (espelho MDIC/BCB): exportações ``BPAG12_BCX12``, importações
  ``BPAG12_BCM12`` e saldo ``BPAG12_BC12`` (US$ mi mensais), com
  magnitudes conferidas (exportações ~US$ 30-38 bi/mês em 2026).
"""
from __future__ import annotations

import pandas as pd

from ..dados import ipeadata, ler_cache, mensalizar, salvar_cache, sgs
from . import Tabela, finalizar

PASTA = "g5_setor_externo"
NOME = "Grupo 5 — Setor Externo"
DESCRICAO = "Câmbio, reservas internacionais e balança comercial."

BALANCA_SERIES = {
    "exportacoes": ("BPAG12_BCX12", "Exportações FOB (US$ mi)"),
    "importacoes": ("BPAG12_BCM12", "Importações FOB (US$ mi)"),
    "saldo": ("BPAG12_BC12", "Saldo da balança comercial (US$ mi)"),
}


def baixar():
    baixadas, erros = [], {}

    def _baixar(nome, funcao):
        try:
            resultado = funcao()
            salvar_cache(PASTA, nome, resultado)
            baixadas.append(nome)
        except Exception as exc:
            erros[nome] = str(exc)

    _baixar("cambio", lambda: mensalizar(sgs(1, "Câmbio R$/US$ (média do mês)"), "media"))
    _baixar("reservas", lambda: ipeadata("BM12_RES12", "Reservas internacionais (US$ mi)"))
    for nome, (codigo, rotulo) in BALANCA_SERIES.items():
        _baixar(nome, lambda c=codigo, r=rotulo: ipeadata(c, r))
    return baixadas, erros


def tabelas(data_ref: pd.Timestamp | None = None) -> list[Tabela]:
    externo = pd.concat(
        [ler_cache(PASTA, nome) for nome in ("cambio", "reservas")], ignore_index=True
    )
    balanca = pd.concat(
        [ler_cache(PASTA, nome) for nome in BALANCA_SERIES], ignore_index=True
    )
    return [
        Tabela(
            titulo="Câmbio e reservas internacionais (mensal)",
            df=finalizar(externo, "estoque", "M", data_ref),
            base=externo,
            natureza="estoque", frequencia="M", grafico="linha",
        ),
        Tabela(
            titulo="Balança comercial mensal (US$ mi, FOB)",
            df=finalizar(balanca, "fluxo", "M", data_ref),
            base=balanca,
            natureza="fluxo", frequencia="M", grafico="linha",
        ),
    ]
