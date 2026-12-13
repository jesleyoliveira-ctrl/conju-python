# Grupo 2 — Mercado de Trabalho

Loaders em `conju/grupos/g2_mercado_trabalho.py`; cache em `cache/g2_mercado_trabalho/`.

| Tarefa | Aluno | Feedback | Ajuste |
|---|---|---|---|
| Taxa de desemprego (PNAD) | Ly. | Baixava 4093/4094 via Excel manual; parse do `sidrapy` quebrado (código territorial como período; `cumsum` numa taxa: 6,1% → 12,4%...) | Loader consulta a SIDRA 4093 (v4099, desocupação por sexo) direto |
| Taxa de informalidade | J.P. | Notebook em R com valores da 8529 digitados à mão (dois trimestres), sem download | Refeito em Python: SIDRA 8529 (v12466) trimestral |
| Painel do CAGED | V. | Dependia de upload manual de `Tabelas01.xlsx` (44,5 MB) | Espelho oficial do Novo CAGED no Ipeadata (CAGED12_*), validado: **saldo ago/2026 = 165.827**, igual ao painel original |

**Dados validados**: PNAD desocupação 2026Q3 — Total 5,2 / Homens 4,3 / Mulheres 6,3 (%).

Tabelas finais: taxas trimestrais (desocupação + informalidade) e CAGED mensal (admissões, desligamentos, saldo).
