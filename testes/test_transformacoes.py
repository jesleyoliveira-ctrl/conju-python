# -*- coding: utf-8 -*-
"""Testes do fluxo padrão de tabelas (conju.transformacoes).

Cobrem as TABELAS BASE/INTERMEDIÁRIAS 1-4 e a TABELA FINAL da metodologia
descrita no README, para dados mensais e trimestrais, nas três naturezas
de variável (fluxo, variação e estoque).
"""
import pandas as pd
import pytest

from conju.transformacoes import (
    acumulado_12m,
    acumulado_ano,
    tabela_base,
    tabela_final,
    variacao_interanual,
)


@pytest.fixture
def base_mensal_variacao():
    # 2024-06: 1,00% / 2024-07: 2,00% / 2025-06: 1,00% / 2025-07: 4,00%
    periodos = pd.to_datetime(["2024-06-01", "2024-07-01", "2025-06-01", "2025-07-01"])
    return pd.DataFrame({
        "periodo": periodos,
        "indicador": ["IPCA"] * 4,
        "valor": [1.0, 2.0, 1.0, 4.0],
    })


@pytest.fixture
def base_mensal_fluxo():
    # R$ milhões mensais: 12 valores de 100 em 2025 (jan..dez)
    periodos = pd.date_range("2025-01-01", periods=12, freq="MS")
    return pd.DataFrame({
        "periodo": periodos,
        "indicador": ["Saldo"] * 12,
        "valor": [100.0] * 12,
    })


@pytest.fixture
def base_trimestral_variacao():
    periodos = pd.to_datetime(["2024-01-01", "2024-04-01", "2025-01-01", "2025-04-01"])
    return pd.DataFrame({
        "periodo": periodos,
        "indicador": ["PIB"] * 4,
        "valor": [1.0, 1.0, 1.0, 1.0],
    })


def test_tabela_base_descarta_nulos_e_normaliza(base_mensal_variacao):
    suja = pd.concat([base_mensal_variacao, base_mensal_variacao.iloc[[0]].assign(valor=None)])
    limpa = tabela_base(suja)
    assert list(limpa.columns) == ["periodo", "indicador", "valor"]
    assert len(limpa) == 4
    assert limpa["valor"].dtype.kind == "f"


def test_acumulado_ano_variacao_compoem(base_mensal_variacao):
    ti1 = acumulado_ano(base_mensal_variacao, natureza="variacao")
    por_periodo = dict(zip(ti1["periodo"], ti1["valor"]))
    # 2024: 1% depois 2% -> (1.01*1.02-1)*100 = 3.02
    assert por_periodo[pd.Timestamp("2024-07-01")] == pytest.approx(3.02)
    # 2025 recomeça: 1% depois 4% -> (1.01*1.04-1)*100 = 5.04
    assert por_periodo[pd.Timestamp("2025-07-01")] == pytest.approx(5.04)


def test_acumulado_12m_variacao_compoem(base_mensal_variacao):
    base = pd.DataFrame({
        "periodo": pd.date_range("2024-08-01", periods=13, freq="MS"),
        "indicador": ["IPCA"] * 13,
        "valor": [1.0] * 13,
    })
    ti2 = acumulado_12m(base, natureza="variacao")
    assert ti2["valor"].isna().sum() == 11  # 12 primeiros meses sem janela completa
    ultimo = ti2["valor"].iloc[-1]
    assert ultimo == pytest.approx((1.01 ** 12 - 1) * 100)


def test_acumulado_ano_fluxo_soma(base_mensal_fluxo):
    ti1 = acumulado_ano(base_mensal_fluxo, natureza="fluxo")
    assert ti1[ti1["periodo"] == pd.Timestamp("2025-12-01")]["valor"].iloc[0] == 1200.0


def test_acumulado_12m_fluxo_soma_janela(base_mensal_fluxo):
    ti2 = acumulado_12m(base_mensal_fluxo, natureza="fluxo")
    # 12 observações: só a última tem janela completa
    valores = ti2.dropna(subset=["valor"])
    assert len(valores) == 1
    assert valores["valor"].iloc[0] == 1200.0


def test_acumulado_estoque_repete_valor():
    base = pd.DataFrame({
        "periodo": pd.date_range("2025-01-01", periods=3, freq="MS"),
        "indicador": ["Selic"] * 3,
        "valor": [13.25, 13.0, 12.75],
    })
    assert acumulado_ano(base, natureza="estoque")["valor"].tolist() == [13.25, 13.0, 12.75]
    assert acumulado_12m(base, natureza="estoque")["valor"].tolist() == [13.25, 13.0, 12.75]


def test_natureza_por_dicionario(base_mensal_variacao):
    base = base_mensal_variacao.assign(indicador="Meta")
    combinada = pd.concat([base_mensal_variacao.assign(indicador="IPCA"), base])
    natureza = {"IPCA": "variacao", "Meta": "estoque"}
    ti1 = acumulado_ano(combinada, natureza=natureza)
    meta = ti1[ti1["indicador"] == "Meta"].sort_values("periodo")
    assert meta["valor"].tolist() == [1.0, 2.0, 1.0, 4.0]  # estoque: sem acumular


def test_variacao_interanual(base_mensal_fluxo):
    ti1 = acumulado_ano(base_mensal_fluxo, natureza="fluxo")
    ti3 = variacao_interanual(ti1)
    jul = ti3[ti3["periodo"] == pd.Timestamp("2025-07-01")]
    # Ac. ano jul/2025 = 700; jul/2024 não existe (base começa 2025) -> NaN
    assert pd.isna(jul["valor"].iloc[0])


def test_variacao_interanual_razao():
    base = pd.DataFrame({
        "periodo": pd.date_range("2024-01-01", periods=25, freq="MS"),
        "indicador": ["X"] * 25,
        "valor": [100.0 + i for i in range(25)],
    })
    ti2 = acumulado_12m(base, natureza="estoque")
    ti4 = variacao_interanual(ti2)
    jan25 = ti4[ti4["periodo"] == pd.Timestamp("2025-01-01")]
    assert jan25["valor"].iloc[0] == pytest.approx(112.0 / 100.0 - 1.0)


def test_variacao_interanual_base_zero_gera_nd():
    base = pd.DataFrame({
        "periodo": pd.date_range("2024-01-01", periods=25, freq="MS"),
        "indicador": ["X"] * 25,
        "valor": [0.0] * 24 + [10.0],
    })
    ti2 = acumulado_12m(base, natureza="estoque")
    ti4 = variacao_interanual(ti2)
    jan25 = ti4[ti4["periodo"] == pd.Timestamp("2025-01-01")]
    assert pd.isna(jan25["valor"].iloc[0])  # 'N/D' na camada de exibição


def test_tabela_final_formato(base_mensal_fluxo):
    ti1 = acumulado_ano(base_mensal_fluxo, natureza="fluxo")
    ti2 = acumulado_12m(base_mensal_fluxo, natureza="fluxo")
    final = tabela_final(base_mensal_fluxo, ti1, ti2, n_ultimas=3, frequencia="M")
    assert final["indicador"].tolist() == ["Saldo"]
    colunas = list(final.columns)
    assert colunas[1:4] == ["10/2025", "11/2025", "12/2025"]
    assert any(c.startswith("Ac. no ano") for c in colunas)
    assert any(c.startswith("Ac. em 12 meses") for c in colunas)
    assert final["Ac. no ano (até 12/2025)"].iloc[0] == 1200.0


def test_tabela_final_trimestral_rotulos(base_trimestral_variacao):
    ti1 = acumulado_ano(base_trimestral_variacao, natureza="variacao")
    ti2 = acumulado_12m(base_trimestral_variacao, natureza="variacao", janela=4)
    final = tabela_final(base_trimestral_variacao, ti1, ti2, n_ultimas=3, frequencia="Q")
    colunas = [c for c in final.columns if c != "indicador"]
    assert "T2/2025" in colunas and "T1/2025" in colunas


def test_tabela_final_respeita_data_ref(base_mensal_fluxo):
    ti1 = acumulado_ano(base_mensal_fluxo, natureza="fluxo")
    ti2 = acumulado_12m(base_mensal_fluxo, natureza="fluxo")
    final = tabela_final(base_mensal_fluxo, ti1, ti2, data_ref=pd.Timestamp("2025-06-01"))
    assert final["Ac. no ano (até 06/2025)"].iloc[0] == 600.0
