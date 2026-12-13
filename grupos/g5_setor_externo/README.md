# Grupo 5 — Setor Externo

Loaders em `conju/grupos/g5_setor_externo.py`; cache em `cache/g5_setor_externo/`.

| Tarefa | Aluno | Feedback | Ajuste |
|---|---|---|---|
| Câmbio, reservas e balança | M./S.R. | Notebook entregue **vazio** | Implementado do zero, com validação empírica |

**Ajustes e fontes escolhidas**:

- Câmbio: SGS 1 (R$/US$, diária) mensalizado pela média do mês.
- Reservas: Ipeadata BM12_RES12 — o SGS 3543 é anual e o 3546/3548 não batiam; validado: **nov/2026 = 359.797 US$ mi**.
- Balança comercial FOB: Ipeadata BPAG12_BCX12/BCM12/BC12 (espelho mensal); validado — out/2026: X 37.887 / M 29.399,2 / saldo 8.487,8 US$ mi.
