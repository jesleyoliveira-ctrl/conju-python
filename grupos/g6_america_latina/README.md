# Grupo 6 — América Latina

Loaders em `conju/grupos/g6_america_latina.py`; cache em `cache/g6_america_latina/`.

Países observados nos materiais: **Argentina, Brasil, Chile, Colômbia e México** (nada além disso foi adicionado).

| Tarefa | Aluno | Feedback | Ajuste |
|---|---|---|---|
| PIB trimestral | B. | Diagnóstico correto: FMI 403 (sem User-Agent), CEPAL desativada, OCDE/DBnomics como única fonte trimestral | Loader usa DBnomics DSD_NAMAIN1@DF_QNA (B1GQ, variação % interanual); validado: BRA T1/2026 = 1,81% |
| Transações correntes (% PIB) | — | `wbdata` (pacote) para BN.CAB.XOKA.GD.ZS | Mesma série via REST direto do Banco Mundial |
| Taxa de juros | — | Arquivo era JSON de notebook **sem extensão**; BIS WS_CBPOL com `endPeriod=2025-12` fixo | Renomeado; loader com `startPeriod=2014-01` sem data final (BR 11/2026 = 13,75 ✓) |
| Desemprego | — | SL.UEM.TOTL.ZS (Banco Mundial) | Mesma série no loader, tabela anual |

**Detalhe técnico BIS**: a notação composta `M.AR.BR.CL.CO.MX` devolve só a primeira área — o loader faz `M/all` e filtra os 5 países. AR termina em 06/2025 e por isso fica fora do recorte dos últimos 3 meses.
