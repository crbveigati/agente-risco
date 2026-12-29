# 🧮 Gestor de Risco e Lote · /lote · EXEMPLO

*Carlos Veiga · @ocarlosveiga · Prompt responde. Agente trabalha.*

> **EXEMPLO** com números fictícios para demonstração. Não são dados de mercado.

Calculado em 25/12/2026 15:55 (horário de Brasília).

## Entradas

| Item | Valor |
|---|---|
| Capital | 10.000,00 USD |
| Risco por trade | 1,00% |
| Stop | 30,0 pips |
| Par | EURUSD |
| Moeda da conta | USD |

## Resultado

| Item | Valor |
|---|---|
| Valor em risco | **100,00 USD** |
| Tamanho do pip (EURUSD) | 0,0001 |
| Valor do pip por lote padrão | 10,0000 USD |
| Lote exato | 0,3333 |
| **Lote a usar (arredondado para baixo, passo 0,01)** | **0,33 lote padrão** |
| Em unidades | 33.000 |
| Em lotes mini (10.000) | 3,30 |
| Em lotes micro (1.000) | 33,00 |
| Risco real com o lote arredondado | 99,00 USD (0,99%) |
| Margem estimada (alavancagem 1:100) | 363,00 USD (3,63% do capital) |
| Alvo | 60,0 pips → ganho 198,00 USD |
| Relação risco-retorno | 1 : 2,00 |

## Conta feita

- Valor em risco = 10.000,00 × 1,00% = **100,00 USD**
- Lote = valor em risco ÷ (stop × valor do pip por lote) = 100,00 ÷ (30,0 × 10,0000) = **0,3333**
- Arredondado para baixo no passo 0,01 = **0,33**

## Fontes

- EUR/USD = 1,1000 · informado por você
- Tamanho do contrato: 1 lote padrão = 100.000 unidades. Confira o contrato e o passo mínimo na sua corretora.

## O que observar a seguir

1. O stop em pips cabe na volatilidade normal do par (ATR), ou está curto demais?
2. Se este trade der stop, quanto do capital sobra e quantas perdas seguidas a conta aguenta?
3. Existe outra posição aberta apostando na mesma direção do dólar?

---

Conteúdo educacional. Não é recomendação individual de investimento.

**Carlos Veiga · @ocarlosveiga · Prompt responde. Agente trabalha.**

