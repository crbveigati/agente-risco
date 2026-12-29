# Presente LOTE · O Calculador de Lote · @ocarlosveiga

**Prompt responde. Agente trabalha.**

Este é o seu presente: o agente **lote** para o Claude Code. Ele calcula o valor em risco, o tamanho do lote (padrão, mini e micro), a margem estimada, o risco-retorno, o risco somado em pares correlacionados e avisa quando o risco passa do seu limite. A conta é feita por um script determinístico, sem erro de arredondamento.

Comando: `/lote`.

## O que você precisa
- Computador Windows ou Mac.
- **Claude Code instalado** e uma conta paga do Claude (Pro ou superior), ou Claude Console com créditos.
- Internet.

## Como instalar e rodar em 3 passos
1. **Descompacte o zip.** Você vai ver a pasta `presente-lote`, com este `README.md` e a pasta oculta `.claude`. No Windows, para ver a `.claude`, marque **Exibir > Mostrar > Itens ocultos** no Explorador de Arquivos. No Mac, aperte **Cmd + Shift + .** no Finder.
2. **Abra o terminal dentro da pasta `presente-lote`** (no Windows 11: botão direito num espaço vazio da pasta > **Abrir no Terminal**) e digite:
   ```
   claude
   ```
   Se pedir login, entre na sua conta. Se aparecer "Not logged in", digite `/login`.
3. **Rode o agente:**
   ```
   /lote 10000 1 30 EURUSD
   ```
   Para ver o exemplo pronto, com dados de amostra:
   ```
   /lote exemplo
   ```
   Quando ele pedir permissão para buscar na internet, rodar scripts ou criar arquivos, libere.

Outro jeito de rodar: `/lote 50000 1 25 EURUSD --moeda-conta BRL`.

O agente mostra o relatório no terminal e salva em `relatorios/` em Markdown e HTML. Abra o `.html` com dois cliques para ver no navegador. Os números mudam com o mercado e com a data. Quando um dado não é encontrado, o agente escreve `não encontrado` e não inventa.

## Script de apoio
- `scripts/lote.py` · calculadora determinística. Para conferir: `python scripts/lote.py --teste`

Precisa de Python 3. Se não tiver, o agente busca os dados pela internet e faz a conta mostrando a fórmula.

A instalação do Claude Code está explicada em `INSTALACAO.md`.

O time completo tem 12 agentes de Forex e macro.

> Conteúdo educacional. Não é recomendação individual de investimento.

**Carlos Veiga · @ocarlosveiga · Prompt responde. Agente trabalha.**

## Licença

MIT. Veja LICENSE.
