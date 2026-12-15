# Grupo 1 — Nível de Atividade

Loaders em `conju/grupos/g1_nivel_atividade.py`; cache em `cache/g1_nivel_atividade/`.

| Tarefa | Aluno | Feedback | Ajuste |
|---|---|---|---|
| PMC — comércio varejista | P. | Notebook correto (SIDRA 8880, número-índice 2022=100), mas com janela 200001-202612 fixa | Loader usa `p/all` (sempre atual); tabela mensal com/sem ajuste sazonal |
| IBC-BR | Yi. | `NameError` (funções de células perdidas) e janelas 2025/2026 fixas; sem tabela exportada | Série oficial SGS 24364 (dessazonalizada) desde 2000 no loader |
| PIB trimestral por setor | V.R. | Consulta correta (SIDRA 1846, v585), mas script interativo com `input()` e saída só no console | Mesma consulta sem interação; cache `pib_setores_demanda.csv`; tabela própria no formato largo (T4/2025-T3/2026 + acumulados) |
| Componentes da demanda | L. | Restou apenas um log de saída (código não versionado) | Bloco separado do de setores: TABELA FINAL própria, pivoteada, com ordem fixa (consumo, FBCF, estoques, externo e PIB na última linha) |

**Formato (Boletim 11 do GECEBR, em `cache/`)**: as tabelas do boletim-referência são largas — linhas = categorias em ordem fixa, colunas = últimos períodos + acumulado no ano (ex.: Tabela V.2, VI.1). As duas tabelas de PIB seguem esse formato: 4 últimos trimestres + Ac. no ano (soma T1-T3/2026) + Ac. em 12 meses (4 trimestres); natureza fluxo, pois o PIB acumulado soma os valores correntes.

**Validação empírica**: PIB OCDE GY T1/2026 Brasil = 1,81% interanual (tabela do G6).
