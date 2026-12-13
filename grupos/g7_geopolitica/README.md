# Grupo 7 — Geopolítica e Credibilidade

Loaders em `conju/grupos/g7_geopolitica.py`; cache em `cache/g7_geopolitica/`.

| Tarefa | Aluno | Feedback | Ajuste |
|---|---|---|---|
| PIB e inflação global | Y.A./A. | Script do Colab com NY.GDP.MKTP.KD.ZG e FP.CPI.TOTL.ZS para WLD;USA;EUU;CHN, `date=2015:2025` fixo | Mesmos indicadores e países, janela 2015 em diante |
| Saldo fiscal global | — | Raspava o site comercial indexbox.io (fonte pagável, não reproduzível) | Substituído por GC.NLD.TOTL.GD.ZS (Banco Mundial, 12 países) |
| Crédito e derivativos | N. | Parte Banco Mundial correta (FS.AST.PRVT.GD.ZS); derivativos (BIS WS_OTC_DERIV2) com heurística frágil de nomes de países | Crédito mantido (WLD;USA;EUU;CHN;BRA); derivativos = **lacuna documentada** |
| Resultado primário/nominal global | V. | GC.NLD para 12 países (arquivo com nome "Grupo 6", mas escopo global → G7) | Mesma série e países no loader |

As cópias de `geopolitica.py` e `untitled2.py` que estavam na raiz eram duplicatas byte a byte das de `Grupo7/` e foram removidas.
