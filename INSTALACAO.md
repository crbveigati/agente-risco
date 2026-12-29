# Instalação · Presente LOTE · O Calculador de Lote · @ocarlosveiga

**Prompt responde. Agente trabalha.**

Guia para quem nunca usou o Claude Code. Leva uns 10 minutos.

## O que você precisa
- Computador Windows 10/11 ou Mac.
- Uma conta paga do Claude (Pro ou superior) ou Claude Console com créditos.
- Internet.

## 1. Instalar o Claude Code

**Windows**
1. Abra o **PowerShell** (menu Iniciar, digite PowerShell).
2. Cole e aperte Enter:
   ```
   irm https://claude.ai/install.ps1 | iex
   ```
3. Feche e abra o PowerShell de novo. Digite `claude --version` para conferir.

**Mac**
1. Abra o **Terminal** (Cmd + Espaço, digite Terminal).
2. Cole e aperte Enter:
   ```
   curl -fsSL https://claude.ai/install.sh | bash
   ```
3. Digite `claude --version` para conferir.

Se o instalador mudar, siga a página oficial: https://code.claude.com/docs.

## 2. (Opcional, recomendado) Instalar o Python
Os scripts de apoio deixam as contas de lote, indicadores, diário e backtest exatas.
- **Windows:** baixe em https://www.python.org/downloads/ e, na instalação, marque **Add python.exe to PATH**. Depois teste com `python --version` (ou `py -3 --version`).
- **Mac:** o Python 3 costuma já vir instalado. Teste com `python3 --version`. Se não tiver, instale pelo site acima.

## 3. Descompactar o pacote
1. Clique com o botão direito no zip → **Extrair tudo** (Windows) ou dê dois cliques (Mac).
2. Você verá a pasta `presente-lote`, com `README.md`, `CLAUDE.md` e a pasta oculta `.claude`.
   - Windows: para ver a `.claude`, marque **Exibir > Mostrar > Itens ocultos** no Explorador de Arquivos.
   - Mac: aperte **Cmd + Shift + .** no Finder.

## 4. Abrir o Claude Code na pasta
- **Windows 11:** abra a pasta, clique com o botão direito num espaço vazio → **Abrir no Terminal**.
- **Windows 10:** abra a pasta, clique na barra de endereço, digite `powershell` e aperte Enter.
- **Mac:** abra o Terminal e digite `cd ` (com espaço), arraste a pasta para a janela e aperte Enter.

Depois digite:
```
claude
```
Se pedir login, entre na sua conta. Se aparecer "Not logged in", digite `/login`.

## 5. Rodar um agente
```
/lote 10000 1 30 EURUSD
```
Para ver primeiro o exemplo:
```
/lote exemplo
```
Quando ele pedir permissão para buscar na internet, rodar um script ou criar arquivos, escolha permitir.

Os relatórios ficam na pasta `relatorios/`. Abra o `.html` com dois cliques para ver no navegador.

## Problemas comuns
| Problema | O que fazer |
|---|---|
| `claude` não é reconhecido | Feche e abra o terminal. Se continuar, reinstale pelo passo 1. |
| O comando `/lote` não aparece | Confira se o terminal está dentro da pasta `presente-lote` e se a pasta `.claude` foi extraída. |
| `python` não é reconhecido | Use `py -3` no Windows ou `python3` no Mac, ou instale o Python (passo 2). |
| Um dado aparece como `não encontrado` | A fonte pública pode estar fora do ar ou bloqueada. Rode de novo mais tarde. O agente não inventa número. |

Para usar em outro projeto, copie a pasta `.claude` e as pastas `scripts`, `modelos` e `exemplos` (se existirem) para esse projeto, junto com o `CLAUDE.md`.

> Conteúdo educacional. Não é recomendação individual de investimento.

**Carlos Veiga · @ocarlosveiga · Prompt responde. Agente trabalha.**
