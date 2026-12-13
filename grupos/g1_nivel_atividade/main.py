# -*- coding: utf-8 -*-
# **Tarefa (V.R.) — PIB trimestral por setor (principal)**
# Script interativo com `input()` (perguntas no terminal) e saída em texto com cores; a tabela só aparecia no console.
# **Ajuste**: consulta inalterada (SIDRA 1846, v585 — setores + componentes da demanda), agora reproduzível sem interação: `python -m conju baixar` grava `pib_setores_demanda.csv`.


import funcoes


def main():
    print("Carregando todos os períodos disponíveis do PIB via SIDRA/IBGE...")
    try:
        df_pib = funcoes.carregar_dados_pib()
    except Exception as erro:
        print(f"Erro ao carregar dados do SIDRA: {erro}")
        return

    while True:
        print("\n" + "=" * 73)
        print("                       MENU DE TABELAS DO PIB (IBGE)")
        print("=" * 73)
        print("1 - Tabela por Trimestre (tabela_pib)")
        print("2 - Tabela Soma por Ano (soma_ano)")
        print("3 - Tabela Soma de 4 em 4 Trimestres (soma_4t)")
        print("4 - Tabela Diferença 1º Semestre Recente vs Anteriores (diferenca_semestres)")
        print("5 - Tabela Comparação de Trimestres Escolhidos (comparar_trimestres)")
        print("0 - Sair")
        print("=" * 73)

        escolha = input("Digite o número da tabela que deseja ver: ").strip()

        if escolha == '1':
            print("\n--- TABELA POR TRIMESTRE ---")
            print(funcoes.tabela_pib(df_pib))
        elif escolha == '2':
            print("\n--- TABELA SOMA POR ANO ---")
            print(funcoes.soma_ano(df_pib))
        elif escolha == '3':
            print("\n--- TABELA SOMA DE 4 EM 4 TRIMESTRES ---")
            print(funcoes.soma_4t(df_pib))
        elif escolha == '4':
            print("\n--- TABELA DIFERENÇA DE SEMESTRES ---")
            print(funcoes.diferenca_semestres(df_pib))
        elif escolha == '5':
            print("\n--- TABELA COMPARAÇÃO DE TRIMESTRES ---")
            print(funcoes.comparar_trimestres(df_pib))
        elif escolha == '0':
            print("Saindo...")
            break
        else:
            print("Opção inválida! Escolha de 0 a 5.")


if __name__ == '__main__':
    main()