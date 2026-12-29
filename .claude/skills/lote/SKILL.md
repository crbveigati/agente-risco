---
name: lote
description: Gestor de Risco e Lote · valor em risco, lote padrão/mini/micro, margem, risco-retorno e correlação, com cálculo determinístico. Use quando pedirem /lote ou essa leitura.
argument-hint: "[capital] [risco %] [stop pips] [par] | exemplo"
---

# /lote

Carlos Veiga · @ocarlosveiga · Prompt responde. Agente trabalha.

Entrada recebida: $ARGUMENTS

Execute o agente **lote** do time Forex (presente LOTE).

1. Se a entrada for `exemplo`, mostre `exemplos/lote-exemplo.md` e pare.
2. Delegue ao subagente `lote` (ferramenta de subagente/Task), passando a entrada recebida exatamente como veio. Se não puder delegar, leia `.claude/agents/lote.md` e siga você mesmo as instruções dele.
3. Garanta as regras do `CLAUDE.md`: todo número com fonte e horário de Brasília, `não encontrado` quando faltar dado, nunca chutar cotação, relatório salvo em `relatorios/` em Markdown e HTML.
4. Mostre o resultado do agente no chat, terminando com "O que observar a seguir" em 3 perguntas, a linha **Conteúdo educacional. Não é recomendação individual de investimento.** e a assinatura **Carlos Veiga · @ocarlosveiga · Prompt responde. Agente trabalha.**

Exemplo para testar: `/lote 10000 1 30 EURUSD`
