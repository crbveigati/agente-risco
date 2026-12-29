#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gestor de Risco e Lote · calculadora determinística (só biblioteca padrão do Python 3.8+).

Carlos Veiga · @ocarlosveiga · Prompt responde. Agente trabalha.

Uso rápido:
  python scripts/lote.py 10000 1 30 EURUSD
  python scripts/lote.py --capital 10000 --risco 1 --stop 30 --par USDJPY --moeda-conta BRL
  python scripts/lote.py --capital 5000 --risco 1 --stop 25 --par EURUSD --abertas "GBPUSD:1"
  python scripts/lote.py --exemplo
  python scripts/lote.py --teste

Todas as contas usam Decimal (sem erro de arredondamento de ponto flutuante).
O lote é sempre arredondado PARA BAIXO no passo da corretora, para o risco nunca passar do planejado.
Nenhuma cotação é inventada: quando falta um preço de conversão, o script busca na fonte pública
(Yahoo Finance) e, se não conseguir, pede o preço para você informar.
"""
import argparse
import json
import math
import os
import sys
from datetime import datetime, timezone
from decimal import Decimal, ROUND_FLOOR, ROUND_HALF_UP, InvalidOperation, getcontext

getcontext().prec = 28

try:
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo("America/Sao_Paulo")
except Exception:  # pragma: no cover
    TZ = None

RODAPE = "Conteúdo educacional. Não é recomendação individual de investimento."
ASSINATURA = "Carlos Veiga · @ocarlosveiga · Prompt responde. Agente trabalha."

CONTRATOS = {  # unidades por 1 lote padrão
    "padrao": Decimal(100000),
    "mini": Decimal(10000),
    "micro": Decimal(1000),
}
CONTRATO_OURO_OZ = Decimal(100)  # 1 lote padrão de XAUUSD = 100 onças (padrão da maioria das corretoras)

MOEDAS = {
    "USD", "EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "NZD", "BRL", "MXN", "ZAR",
    "XAU", "SEK", "NOK", "DKK", "PLN", "TRY", "CNH", "SGD", "HKD", "CZK", "HUF",
}

# Grupos de correlação aproximada (leitura educacional, não estatística calculada).
GRUPO_USD = {
    "EURUSD": -1, "GBPUSD": -1, "AUDUSD": -1, "NZDUSD": -1, "XAUUSD": -1,
    "USDJPY": +1, "USDCHF": +1, "USDCAD": +1, "USDMXN": +1, "USDZAR": +1, "DXY": +1,
}


class ErroLote(Exception):
    pass


def D(x, nome="valor"):
    if isinstance(x, Decimal):
        return x
    s = str(x).strip().replace(" ", "")
    if "," in s and "." in s:
        # 1.234,56 (BR) ou 1,234.56 (US)
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    s = s.replace("%", "").replace("R$", "").replace("$", "")
    try:
        return Decimal(s)
    except InvalidOperation:
        raise ErroLote(f"Não entendi o {nome}: '{x}'. Use números como 10000, 1,5 ou 1.5.")


def agora_brt():
    dt = datetime.now(timezone.utc)
    if TZ:
        dt = dt.astimezone(TZ)
    return dt.strftime("%d/%m/%Y %H:%M") + " (horário de Brasília)"


def fmt(x, casas=2, sinal=False):
    if x is None:
        return "não calculado"
    q = Decimal(1).scaleb(-casas)
    v = Decimal(x).quantize(q, rounding=ROUND_HALF_UP)
    s = f"{v:,.{casas}f}"
    s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    if sinal and v > 0:
        s = "+" + s
    return s


def normaliza_par(par):
    p = (par or "").upper().replace("/", "").replace("-", "").replace("_", "").strip()
    apelidos = {"OURO": "XAUUSD", "GOLD": "XAUUSD", "XAU": "XAUUSD", "EURO": "EURUSD", "CABLE": "GBPUSD"}
    p = apelidos.get(p, p)
    if len(p) != 6 or not p.isalpha():
        raise ErroLote(f"Par inválido: '{par}'. Use o formato EURUSD, USD/JPY, GBPUSD, XAUUSD...")
    base, cot = p[:3], p[3:]
    if base not in MOEDAS or cot not in MOEDAS:
        raise ErroLote(f"Moeda não reconhecida no par '{par}'.")
    if base == cot:
        raise ErroLote(f"Par inválido: '{par}'.")
    return p, base, cot


def tamanho_pip(par, cot, pip_manual=None):
    if pip_manual is not None:
        return D(pip_manual, "tamanho do pip")
    if par == "XAUUSD":
        return Decimal("0.01")  # convenção usada aqui: 1 pip do ouro = US$ 0,01
    if cot == "JPY":
        return Decimal("0.01")
    return Decimal("0.0001")


# ---------------------------------------------------------------- preços
def busca_preco_yahoo(base, cot):
    """Retorna (preço Decimal, descrição da fonte, horário BRT) de 1 base em cot, ou None."""
    import urllib.request
    tentativas = []
    if base == cot:
        return Decimal(1), "mesma moeda", agora_brt()
    tentativas.append((f"{base}{cot}=X", False))
    tentativas.append((f"{cot}{base}=X", True))
    for simbolo, inverter in tentativas:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{simbolo}?interval=1d&range=5d"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as r:
                d = json.load(r)
            meta = d["chart"]["result"][0]["meta"]
            preco = meta.get("regularMarketPrice")
            if preco is None:
                continue
            preco = Decimal(str(preco))
            if inverter:
                preco = Decimal(1) / preco
            ts = meta.get("regularMarketTime")
            quando = ""
            if ts:
                dt = datetime.fromtimestamp(ts, timezone.utc)
                if TZ:
                    dt = dt.astimezone(TZ)
                quando = dt.strftime("%d/%m/%Y %H:%M") + " BRT"
            return preco, f"Yahoo Finance ({simbolo}){' invertido' if inverter else ''}", quando
        except Exception:
            continue
    return None


class Precos:
    def __init__(self, manuais=None, par=None, preco_par=None, offline=False):
        self.cache = {}
        self.fontes = []
        self.offline = offline
        for item in manuais or []:
            if "=" not in item:
                raise ErroLote(f"Preço manual inválido: '{item}'. Use MOEDA/MOEDA=valor, ex.: USD/BRL=5,65")
            k, v = item.split("=", 1)
            k = k.upper().replace("/", "").strip()
            if len(k) != 6:
                raise ErroLote(f"Preço manual inválido: '{item}'.")
            self.cache[(k[:3], k[3:])] = (D(v, "preço manual"), "informado por você", "")
        if par and preco_par is not None:
            self.cache[(par[:3], par[3:])] = (D(preco_par, "preço do par"), "informado por você", "")

    def taxa(self, de, para):
        """Quantas unidades de 'para' vale 1 unidade de 'de'."""
        if de == para:
            return Decimal(1)
        if (de, para) in self.cache:
            p, fonte, quando = self.cache[(de, para)]
            self._registra(de, para, p, fonte, quando)
            return p
        if (para, de) in self.cache:
            p, fonte, quando = self.cache[(para, de)]
            v = Decimal(1) / p
            self._registra(de, para, v, fonte + " (invertido)", quando)
            return v
        # cruzamento via USD
        if de != "USD" and para != "USD":
            a = self._direto(de, "USD")
            b = self._direto("USD", para)
            if a is not None and b is not None:
                return a * b
        v = self._direto(de, para)
        if v is None:
            raise ErroLote(
                f"Preciso da cotação {de}/{para} para converter o valor do pip para a moeda da conta e não consegui buscar. "
                f"Informe com --preco-conversao {de}/{para}=VALOR (ou rode com internet)."
            )
        return v

    def _direto(self, de, para):
        if (de, para) in self.cache:
            p, fonte, quando = self.cache[(de, para)]
            self._registra(de, para, p, fonte, quando)
            return p
        if (para, de) in self.cache:
            p, fonte, quando = self.cache[(para, de)]
            v = Decimal(1) / p
            self._registra(de, para, v, fonte + " (invertido)", quando)
            return v
        if self.offline:
            return None
        r = busca_preco_yahoo(de, para)
        if r is None:
            return None
        p, fonte, quando = r
        self.cache[(de, para)] = (p, fonte, quando)
        self._registra(de, para, p, fonte, quando)
        return p

    def _registra(self, de, para, p, fonte, quando):
        casas = 6 if p < Decimal("0.1") else (3 if "JPY" in (de, para) else (4 if p < 100 else 2))
        linha = f"{de}/{para} = {fmt(p, casas)} · {fonte}" + (f" · {quando}" if quando else "")
        if linha not in self.fontes:
            self.fontes.append(linha)


# ---------------------------------------------------------------- cálculo
def calcular(capital, risco_pct, stop_pips, par, moeda_conta="USD", direcao=None,
             preco_par=None, conversao=None, alavancagem=None, pip_manual=None,
             passo=Decimal("0.01"), limite_pct=None, abertas=None, alvo_pips=None,
             contrato_ouro=CONTRATO_OURO_OZ, offline=False, precos=None):
    capital = D(capital, "capital")
    risco_pct = D(risco_pct, "risco %")
    stop_pips = D(stop_pips, "stop em pips")
    if capital <= 0:
        raise ErroLote("O capital precisa ser maior que zero.")
    if risco_pct <= 0 or risco_pct > 100:
        raise ErroLote("O risco % precisa estar entre 0 e 100.")
    if stop_pips <= 0:
        raise ErroLote("O stop em pips precisa ser maior que zero.")
    par, base, cot = normaliza_par(par)
    moeda_conta = (moeda_conta or "USD").upper().strip()
    if moeda_conta not in MOEDAS:
        raise ErroLote(f"Moeda da conta não reconhecida: {moeda_conta}")
    passo = D(passo, "passo do lote")
    pip = tamanho_pip(par, cot, pip_manual)
    contrato = D(contrato_ouro, "contrato do ouro") if par == "XAUUSD" else CONTRATOS["padrao"]

    precos = precos or Precos(conversao, par, preco_par, offline=offline)

    valor_risco = capital * risco_pct / Decimal(100)
    pip_valor_cot = contrato * pip  # em moeda cotada, por lote padrão
    pip_valor_conta = pip_valor_cot * precos.taxa(cot, moeda_conta)

    lote_exato = valor_risco / (stop_pips * pip_valor_conta)
    passos = lote_exato / passo
    passos_perto = passos.quantize(Decimal("1e-12"), rounding=ROUND_HALF_UP)  # evita 0,2999999 por dízima
    lote = passos_perto.to_integral_value(rounding=ROUND_FLOOR) * passo
    unidades = lote * contrato
    risco_real = lote * stop_pips * pip_valor_conta
    risco_real_pct = risco_real / capital * Decimal(100)

    res = {
        "par": par, "base": base, "cotada": cot, "moeda_conta": moeda_conta,
        "capital": capital, "risco_pct": risco_pct, "valor_risco": valor_risco,
        "stop_pips": stop_pips, "pip": pip, "contrato": contrato,
        "pip_valor_cotada": pip_valor_cot, "pip_valor_conta": pip_valor_conta,
        "lote_exato": lote_exato, "lote": lote, "unidades": unidades,
        "lotes_mini": unidades / CONTRATOS["mini"] if par != "XAUUSD" else None,
        "lotes_micro": unidades / CONTRATOS["micro"] if par != "XAUUSD" else None,
        "risco_real": risco_real, "risco_real_pct": risco_real_pct,
        "passo": passo, "alertas": [], "direcao": (direcao or "").lower() or None,
    }

    if lote == 0:
        minimo = passo * stop_pips * pip_valor_conta
        res["alertas"].append(
            f"O lote calculado ({fmt(lote_exato, 4)}) é menor que o passo mínimo ({fmt(passo, 2)} lote). "
            f"Com {fmt(passo, 2)} lote, o risco seria {fmt(minimo)} {moeda_conta} "
            f"({fmt(minimo / capital * 100)}% do capital). Reduza o stop, aumente o risco aceito conscientemente ou não opere."
        )

    # margem
    if alavancagem is not None:
        alav = D(alavancagem, "alavancagem")
        if alav <= 0:
            raise ErroLote("A alavancagem precisa ser maior que zero.")
        nocional_base = unidades  # unidades da moeda base (ou onças)
        nocional_conta = nocional_base * precos.taxa(base, moeda_conta)
        res["alavancagem"] = alav
        res["nocional_conta"] = nocional_conta
        res["margem"] = nocional_conta / alav
        res["margem_pct_capital"] = res["margem"] / capital * Decimal(100)
    else:
        res["alavancagem"] = None
        res["margem"] = None

    # alvo / risco-retorno
    if alvo_pips is not None:
        alvo = D(alvo_pips, "alvo em pips")
        if alvo <= 0:
            raise ErroLote("O alvo em pips precisa ser maior que zero.")
        res["alvo_pips"] = alvo
        res["ganho_alvo"] = lote * alvo * pip_valor_conta
        res["rr"] = alvo / stop_pips

    # limite pessoal
    if limite_pct is not None:
        lim = D(limite_pct, "limite de risco %")
        res["limite_pct"] = lim
        if risco_pct > lim:
            res["alertas"].append(
                f"ALERTA: o risco pedido ({fmt(risco_pct)}%) passa do seu limite definido ({fmt(lim)}%). "
                f"No limite, o valor em risco seria {fmt(capital * lim / 100)} {moeda_conta}."
            )

    # posições abertas / correlação
    if abertas:
        res["correlacao"] = analisar_abertas(abertas, par, res["direcao"], capital, valor_risco, moeda_conta, limite_pct)
        res["alertas"].extend(res["correlacao"]["alertas"])

    res["fontes"] = list(precos.fontes)
    return res


def _parse_aberta(txt):
    """Formato: PAR:RISCO[%][:direcao]  ex.: GBPUSD:1  GBPUSD:1%  GBPUSD:0,5:venda"""
    partes = [p.strip() for p in txt.replace(" ", "").split(":") if p.strip()]
    if len(partes) < 2:
        raise ErroLote(f"Posição aberta inválida: '{txt}'. Use PAR:RISCO%, ex.: GBPUSD:1")
    par, _, _ = normaliza_par(partes[0])
    risco = D(partes[1], "risco da posição aberta")
    direcao = partes[2].lower() if len(partes) > 2 else None
    return par, risco, direcao


def _exposicao_usd(par, direcao):
    if direcao not in ("compra", "venda", "comprado", "vendido", "buy", "sell", "long", "short"):
        return None
    sinal_dir = +1 if direcao in ("compra", "comprado", "buy", "long") else -1
    g = GRUPO_USD.get(par)
    if g is None:
        return None
    # exposição ao USD: comprar EURUSD = vender USD
    # par XXXUSD (g = -1): comprar = apostar contra o dólar (-1); par USDXXX (g = +1): comprar = apostar no dólar (+1)
    return -sinal_dir if g == -1 else sinal_dir


def analisar_abertas(abertas, par_novo, dir_novo, capital, valor_risco_novo, moeda_conta, limite_pct):
    itens = []
    soma = Decimal(0)
    alertas = []
    exp_novo = _exposicao_usd(par_novo, dir_novo) if dir_novo else None
    for txt in abertas:
        par, risco, direcao = _parse_aberta(txt)
        soma += risco
        rel = "sem leitura de direção"
        if par == par_novo:
            rel = "mesmo par: risco somado direto"
        elif par in GRUPO_USD and par_novo in GRUPO_USD:
            en = _exposicao_usd(par, direcao) if direcao else None
            if en is not None and exp_novo is not None:
                rel = "mesma aposta no dólar (risco somado)" if en == exp_novo else "aposta oposta no dólar (riscos se compensam em parte)"
            else:
                mesmo_grupo = GRUPO_USD[par] == GRUPO_USD[par_novo]
                rel = ("provável mesma exposição ao dólar se a direção for a usual do grupo"
                       if mesmo_grupo else "grupos opostos contra o dólar; informe a direção para confirmar")
        else:
            rel = "correlação não avaliada"
        itens.append({"par": par, "risco_pct": risco, "direcao": direcao, "relacao": rel})
    total = soma + (valor_risco_novo / capital * Decimal(100))
    for it in itens:
        if "mesma aposta" in it["relacao"] or "mesmo par" in it["relacao"]:
            alertas.append(f"{it['par']} aberto e {par_novo} novo: {it['relacao']}.")
    lim = D(limite_pct, "limite") if limite_pct is not None else None
    if lim is not None and total > lim:
        alertas.append(f"ALERTA: risco somado das posições ({fmt(total)}%) passa do seu limite ({fmt(lim)}%).")
    if total > Decimal(5):
        alertas.append(f"Atenção: risco somado de {fmt(total)}% do capital em posições simultâneas.")
    return {"itens": itens, "risco_aberto_pct": soma, "risco_total_pct": total, "alertas": alertas}


# ---------------------------------------------------------------- saída
def relatorio_md(r, exemplo=False):
    mc = r["moeda_conta"]
    L = []
    titulo = "# 🧮 Gestor de Risco e Lote · /lote"
    if exemplo:
        titulo += " · EXEMPLO"
    L.append(titulo)
    L.append("")
    L.append(f"*{ASSINATURA}*")
    L.append("")
    if exemplo:
        L.append("> **EXEMPLO** com números fictícios para demonstração. Não são dados de mercado.")
        L.append("")
    L.append(f"Calculado em {agora_brt()}.")
    L.append("")
    L.append("## Entradas")
    L.append("")
    L.append("| Item | Valor |")
    L.append("|---|---|")
    L.append(f"| Capital | {fmt(r['capital'])} {mc} |")
    L.append(f"| Risco por trade | {fmt(r['risco_pct'])}% |")
    L.append(f"| Stop | {fmt(r['stop_pips'], 1)} pips |")
    L.append(f"| Par | {r['par']} |")
    L.append(f"| Moeda da conta | {mc} |")
    if r.get("direcao"):
        L.append(f"| Direção | {r['direcao']} |")
    L.append("")
    L.append("## Resultado")
    L.append("")
    L.append("| Item | Valor |")
    L.append("|---|---|")
    L.append(f"| Valor em risco | **{fmt(r['valor_risco'])} {mc}** |")
    L.append(f"| Tamanho do pip ({r['par']}) | {fmt(r['pip'], 4 if r['pip'] < Decimal('0.01') else 2)} |")
    L.append(f"| Valor do pip por lote padrão | {fmt(r['pip_valor_conta'], 4)} {mc} |")
    L.append(f"| Lote exato | {fmt(r['lote_exato'], 4)} |")
    L.append(f"| **Lote a usar (arredondado para baixo, passo {fmt(r['passo'], 2)})** | **{fmt(r['lote'], 2)} lote padrão** |")
    unidade_nome = "onças" if r["par"] == "XAUUSD" else "unidades"
    L.append(f"| Em {unidade_nome} | {fmt(r['unidades'], 0)} |")
    if r["lotes_mini"] is not None:
        L.append(f"| Em lotes mini (10.000) | {fmt(r['lotes_mini'], 2)} |")
        L.append(f"| Em lotes micro (1.000) | {fmt(r['lotes_micro'], 2)} |")
    L.append(f"| Risco real com o lote arredondado | {fmt(r['risco_real'])} {mc} ({fmt(r['risco_real_pct'])}%) |")
    if r.get("margem") is not None:
        L.append(f"| Margem estimada (alavancagem 1:{fmt(r['alavancagem'], 0)}) | {fmt(r['margem'])} {mc} ({fmt(r['margem_pct_capital'])}% do capital) |")
    else:
        L.append("| Margem estimada | informe a alavancagem da conta com --alavancagem |")
    if r.get("rr") is not None:
        L.append(f"| Alvo | {fmt(r['alvo_pips'], 1)} pips → ganho {fmt(r['ganho_alvo'])} {mc} |")
        L.append(f"| Relação risco-retorno | 1 : {fmt(r['rr'], 2)} |")
    L.append("")
    L.append("## Conta feita")
    L.append("")
    L.append(f"- Valor em risco = {fmt(r['capital'])} × {fmt(r['risco_pct'])}% = **{fmt(r['valor_risco'])} {mc}**")
    L.append(f"- Lote = valor em risco ÷ (stop × valor do pip por lote) = {fmt(r['valor_risco'])} ÷ ({fmt(r['stop_pips'], 1)} × {fmt(r['pip_valor_conta'], 4)}) = **{fmt(r['lote_exato'], 4)}**")
    L.append(f"- Arredondado para baixo no passo {fmt(r['passo'], 2)} = **{fmt(r['lote'], 2)}**")
    L.append("")
    if r.get("correlacao"):
        c = r["correlacao"]
        L.append("## Posições já abertas e risco somado")
        L.append("")
        L.append("| Par aberto | Risco | Direção | Relação com o novo trade |")
        L.append("|---|---|---|---|")
        for it in c["itens"]:
            L.append(f"| {it['par']} | {fmt(it['risco_pct'])}% | {it['direcao'] or 'não informada'} | {it['relacao']} |")
        L.append("")
        L.append(f"Risco já aberto: {fmt(c['risco_aberto_pct'])}% · Risco somado com o novo trade: **{fmt(c['risco_total_pct'])}%** do capital.")
        L.append("")
        L.append("*A leitura de correlação é aproximada e educacional: pares com o dólar do mesmo lado tendem a andar juntos.*")
        L.append("")
    if r["alertas"]:
        L.append("## Alertas")
        L.append("")
        for a in r["alertas"]:
            L.append(f"- ⚠️ {a}")
        L.append("")
    L.append("## Fontes")
    L.append("")
    if r["fontes"]:
        for f in r["fontes"]:
            L.append(f"- {f}")
    else:
        L.append("- Nenhuma conversão de moeda foi necessária.")
    L.append("- Tamanho do contrato: 1 lote padrão = 100.000 unidades" + (" (ouro: 100 onças)" if r["par"] == "XAUUSD" else "") + ". Confira o contrato e o passo mínimo na sua corretora.")
    L.append("")
    L.append("## O que observar a seguir")
    L.append("")
    L.append("1. O stop em pips cabe na volatilidade normal do par (ATR), ou está curto demais?")
    L.append("2. Se este trade der stop, quanto do capital sobra e quantas perdas seguidas a conta aguenta?")
    L.append("3. Existe outra posição aberta apostando na mesma direção do dólar?")
    L.append("")
    L.append("---")
    L.append("")
    L.append(RODAPE)
    L.append("")
    L.append(f"**{ASSINATURA}**")
    return "\n".join(L) + "\n"


def resultado_json(r):
    def conv(o):
        if isinstance(o, Decimal):
            return float(o)
        if isinstance(o, dict):
            return {k: conv(v) for k, v in o.items()}
        if isinstance(o, list):
            return [conv(v) for v in o]
        return o
    return json.dumps(conv(r), ensure_ascii=False, indent=2)


# ---------------------------------------------------------------- testes
def testes():
    falhas = []
    total = 0

    def checa(nome, obtido, esperado):
        nonlocal total
        total += 1
        ok = obtido == esperado
        print(("OK   " if ok else "FALHA") + f" {nome}: obtido {obtido}, esperado {esperado}")
        if not ok:
            falhas.append(nome)

    def perto(nome, obtido, esperado, tol=Decimal("0.0001")):
        nonlocal total
        total += 1
        ok = abs(Decimal(obtido) - Decimal(esperado)) <= tol
        print(("OK   " if ok else "FALHA") + f" {nome}: obtido {obtido}, esperado {esperado}")
        if not ok:
            falhas.append(nome)

    P = lambda: Precos(offline=True)

    # 1. EURUSD, conta USD: pip = 10 USD. 10.000 × 1% = 100; 100 / (30 × 10) = 0,3333 → 0,33
    r = calcular(10000, 1, 30, "EURUSD", precos=P())
    checa("EURUSD lote", r["lote"], Decimal("0.33"))
    perto("EURUSD valor pip", r["pip_valor_conta"], 10)
    checa("EURUSD valor risco", r["valor_risco"], Decimal("100"))
    perto("EURUSD risco real", r["risco_real"], Decimal("99"))

    # 2. USDJPY, conta USD, preço 150: pip = 1000 JPY / 150 = 6,6667 USD. 100 / (50 × 6,6667) = 0,30
    r = calcular(10000, 1, 50, "USDJPY", preco_par=150, precos=Precos(par="USDJPY", preco_par=150, offline=True))
    perto("USDJPY valor pip", r["pip_valor_conta"], Decimal(1000) / Decimal(150))
    checa("USDJPY lote", r["lote"], Decimal("0.30"))

    # 3. GBPJPY, conta USD, GBPJPY 190 e USDJPY 150 → pip 1000 JPY = 6,6667 USD
    pr = Precos(["USD/JPY=150"], offline=True)
    r = calcular(10000, 1, 40, "GBPJPY", precos=pr)
    perto("GBPJPY valor pip", r["pip_valor_conta"], Decimal(1000) / Decimal(150))
    # 100 / (40 × 6,66667) = 0,375 → 0,37
    checa("GBPJPY lote", r["lote"], Decimal("0.37"))

    # 4. EURUSD, conta BRL, USD/BRL 5,00 → pip = 50 BRL. Capital 50.000 × 1% = 500; 500/(25×50) = 0,40
    r = calcular(50000, 1, 25, "EURUSD", moeda_conta="BRL", precos=Precos(["USD/BRL=5,00"], offline=True))
    perto("EURUSD/BRL valor pip", r["pip_valor_conta"], 50)
    checa("EURUSD/BRL lote", r["lote"], Decimal("0.40"))

    # 5. EURGBP, conta USD: pip = 10 GBP × GBPUSD 1,25 = 12,5 USD. 100/(20×12,5) = 0,40
    r = calcular(10000, 1, 20, "EURGBP", precos=Precos(["GBP/USD=1.25"], offline=True))
    perto("EURGBP valor pip", r["pip_valor_conta"], Decimal("12.5"))
    checa("EURGBP lote", r["lote"], Decimal("0.40"))

    # 6. XAUUSD: contrato 100 oz, pip 0,01 → 1 USD por pip por lote. 100/(500 pips × 1) = 0,20
    r = calcular(10000, 1, 500, "XAUUSD", precos=P())
    perto("XAUUSD valor pip", r["pip_valor_conta"], 1)
    checa("XAUUSD lote", r["lote"], Decimal("0.20"))

    # 7. margem: 0,33 lote EURUSD a 1,10, 1:100 → nocional 33.000 × 1,10 = 36.300 → margem 363
    r = calcular(10000, 1, 30, "EURUSD", alavancagem=100, precos=Precos(par="EURUSD", preco_par="1.10", offline=True))
    perto("margem EURUSD", r["margem"], 363)

    # 8. margem USDJPY: nocional em USD = unidades (base USD). 0,30 × 100.000 / 100 = 300
    r = calcular(10000, 1, 50, "USDJPY", alavancagem=100, precos=Precos(par="USDJPY", preco_par=150, offline=True))
    perto("margem USDJPY", r["margem"], 300)

    # 9. limite pessoal
    r = calcular(10000, 3, 30, "EURUSD", limite_pct=2, precos=P())
    checa("alerta limite", any("passa do seu limite" in a for a in r["alertas"]), True)

    # 10. lote abaixo do mínimo
    r = calcular(100, 1, 50, "EURUSD", precos=P())
    checa("lote zero", r["lote"], Decimal("0.00"))
    checa("alerta mínimo", any("menor que o passo mínimo" in a for a in r["alertas"]), True)

    # 11. alvo e risco-retorno
    r = calcular(10000, 1, 30, "EURUSD", alvo_pips=60, precos=P())
    perto("RR", r["rr"], 2)
    perto("ganho alvo", r["ganho_alvo"], 198)

    # 12. correlação: GBPUSD aberto 1% + EURUSD novo 1% = 2%
    r = calcular(10000, 1, 30, "EURUSD", direcao="compra", abertas=["GBPUSD:1:compra"], limite_pct=2, precos=P())
    perto("risco somado", r["correlacao"]["risco_total_pct"], 2)
    checa("mesma aposta", "mesma aposta" in r["correlacao"]["itens"][0]["relacao"], True)
    r = calcular(10000, 1, 30, "EURUSD", direcao="compra", abertas=["USDJPY:1:compra"], precos=P())
    checa("aposta oposta", "oposta" in r["correlacao"]["itens"][0]["relacao"], True)

    # 13. formatos brasileiros
    r = calcular("10.000,00", "0,5", "30", "eur/usd", precos=P())
    checa("formato BR lote", r["lote"], Decimal("0.16"))  # 50 / 300 = 0,1667

    # 14. entradas inválidas
    for args in [(0, 1, 30, "EURUSD"), (1000, 0, 30, "EURUSD"), (1000, 1, 0, "EURUSD"), (1000, 1, 30, "EUR"), (1000, 1, 30, "ABCDEF")]:
        total += 1
        try:
            calcular(*args, precos=P())
            print(f"FALHA entrada inválida aceita: {args}")
            falhas.append(str(args))
        except ErroLote:
            print(f"OK    entrada inválida recusada: {args}")

    # 15. sem preço de conversão e offline → erro claro, nunca inventa
    total += 1
    try:
        calcular(10000, 1, 50, "USDJPY", precos=P())
        print("FALHA inventou conversão")
        falhas.append("conversao")
    except ErroLote as e:
        print(f"OK    sem conversão → erro claro: {e}")

    print()
    print(f"{total - len(falhas)}/{total} testes passaram." if not falhas else f"FALHAS: {falhas}")
    return 0 if not falhas else 1


# ---------------------------------------------------------------- CLI
def main(argv=None):
    ap = argparse.ArgumentParser(description="Gestor de Risco e Lote (/lote) · cálculo determinístico")
    ap.add_argument("posicionais", nargs="*", help="capital risco%% stop_pips par")
    ap.add_argument("--capital")
    ap.add_argument("--risco", help="risco por trade em %%")
    ap.add_argument("--stop", help="stop em pips")
    ap.add_argument("--par")
    ap.add_argument("--moeda-conta", default="USD")
    ap.add_argument("--direcao", choices=["compra", "venda"])
    ap.add_argument("--preco-par", help="preço atual do par (necessário para margem em alguns casos)")
    ap.add_argument("--preco-conversao", action="append", default=[], help="MOEDA/MOEDA=valor (pode repetir)")
    ap.add_argument("--alavancagem", help="ex.: 100 para 1:100")
    ap.add_argument("--pip", help="tamanho do pip, se a sua corretora usar outro")
    ap.add_argument("--passo", default="0.01", help="passo mínimo do lote (padrão 0,01)")
    ap.add_argument("--limite", help="seu limite máximo de risco em %%")
    ap.add_argument("--abertas", action="append", default=[], help="posição aberta PAR:RISCO%%[:direcao]")
    ap.add_argument("--alvo", help="alvo em pips (calcula risco-retorno)")
    ap.add_argument("--contrato-ouro", default=str(CONTRATO_OURO_OZ))
    ap.add_argument("--offline", action="store_true", help="não busca preços na internet")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--salvar", action="store_true", help="salva em relatorios/")
    ap.add_argument("--exemplo", action="store_true")
    ap.add_argument("--teste", action="store_true")
    a = ap.parse_args(argv)

    if a.teste:
        return testes()

    if a.exemplo:
        r = calcular(10000, 1, 30, "EURUSD", alavancagem=100, alvo_pips=60, limite_pct=2,
                     precos=Precos(par="EURUSD", preco_par="1.1000", offline=True))
        print(relatorio_md(r, exemplo=True))
        return 0

    pos = list(a.posicionais)
    capital = a.capital or (pos.pop(0) if pos else None)
    risco = a.risco or (pos.pop(0) if pos else None)
    stop = a.stop or (pos.pop(0) if pos else None)
    par = a.par or (pos.pop(0) if pos else None)
    faltando = [n for n, v in [("capital", capital), ("risco %", risco), ("stop em pips", stop), ("par", par)] if v in (None, "")]
    if faltando:
        print("Faltam dados: " + ", ".join(faltando) + ".")
        print("Exemplo: python scripts/lote.py 10000 1 30 EURUSD")
        return 2
    try:
        r = calcular(capital, risco, stop, par, moeda_conta=a.moeda_conta, direcao=a.direcao,
                     preco_par=a.preco_par, conversao=a.preco_conversao, alavancagem=a.alavancagem,
                     pip_manual=a.pip, passo=a.passo, limite_pct=a.limite, abertas=a.abertas,
                     alvo_pips=a.alvo, contrato_ouro=a.contrato_ouro, offline=a.offline)
    except ErroLote as e:
        print(f"Não calculei: {e}")
        return 1
    if a.json:
        print(resultado_json(r))
    else:
        md = relatorio_md(r)
        print(md)
        if a.salvar:
            os.makedirs("relatorios", exist_ok=True)
            nome = f"relatorios/lote-{r['par']}-{datetime.now().strftime('%Y%m%d-%H%M')}.md"
            with open(nome, "w", encoding="utf-8") as f:
                f.write(md)
            print(f"Salvo em {nome}")
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    sys.exit(main())
