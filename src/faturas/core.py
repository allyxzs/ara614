"""Núcleo do ARA 614 — cobrança, lembretes e conciliação, 100% local.

Valores monetários são sempre centavos inteiros. Multa de 2% e juros de
1% ao mês (pro-rata die, mês de 30 dias) sobre faturas abertas vencidas.
Nenhuma função aqui acessa a rede; o envio externo opcional vive na CLI e
só acontece com URL indicada explicitamente pelo usuário.
"""
from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

REFERENCIA_DEMO = date(2026, 12, 15)
MULTA = Decimal("0.02")
JUROS_MES = Decimal("0.01")
MARCOS_LEMBRETE = (-3, 0, 3, 7)  # dias em relação ao vencimento


def mascara_email(email: str) -> str:
    email = (email or "").strip()
    if "@" not in email:
        return "••••" if email else ""
    local, dominio = email.split("@", 1)
    visivel = local[:1] if local else ""
    return f"{visivel}••••@{dominio}"


def mascara_cartao(final: str) -> str:
    digitos = re.sub(r"\D", "", final or "")
    return f"••••{digitos[-4:]}" if digitos else ""


def mascara_segredo(segredo: str) -> str:
    segredo = segredo or ""
    return f"••••{segredo[-4:]}" if len(segredo) > 4 else "••••"


def reais(centavos: int) -> str:
    sinal = "-" if centavos < 0 else ""
    inteiro, resto = divmod(abs(centavos), 100)
    texto = f"{inteiro:,}".replace(",", ".")
    return f"{sinal}R$ {texto},{resto:02d}"


@dataclass
class Fatura:
    fatura: str
    cliente: str
    emissao: date
    vencimento: date
    valor_centavos: int
    status: str  # aberta | paga
    pagamento: date | None = None
    email: str = ""
    cartao_final: str = ""

    def dias_atraso(self, referencia: date) -> int:
        if self.status != "aberta":
            return 0
        return max(0, (referencia - self.vencimento).days)

    def encargos(self, referencia: date) -> tuple[int, int]:
        """(multa, juros) em centavos; zero se paga ou ainda não vencida."""
        dias = self.dias_atraso(referencia)
        if dias == 0:
            return (0, 0)
        valor = Decimal(self.valor_centavos)
        multa = int((valor * MULTA).quantize(Decimal("1"), ROUND_HALF_UP))
        juros = int((valor * JUROS_MES * dias / 30).quantize(Decimal("1"), ROUND_HALF_UP))
        return (multa, juros)

    def valor_atualizado(self, referencia: date) -> int:
        multa, juros = self.encargos(referencia)
        return self.valor_centavos + multa + juros

    def situacao(self, referencia: date) -> str:
        if self.status == "paga":
            return "paga"
        if referencia > self.vencimento:
            return "vencida"
        if referencia == self.vencimento:
            return "vence_hoje"
        return "a_vencer"

    def como_dict(self, referencia: date) -> dict:
        multa, juros = self.encargos(referencia)
        return {
            "fatura": self.fatura,
            "cliente": self.cliente,
            "emissao": self.emissao.isoformat(),
            "vencimento": self.vencimento.isoformat(),
            "valor_centavos": self.valor_centavos,
            "valor": reais(self.valor_centavos),
            "status": self.status,
            "situacao": self.situacao(referencia),
            "dias_atraso": self.dias_atraso(referencia),
            "multa_centavos": multa,
            "juros_centavos": juros,
            "valor_atualizado_centavos": self.valor_atualizado(referencia),
            "valor_atualizado": reais(self.valor_atualizado(referencia)),
            "email_mascarado": mascara_email(self.email),
            "cartao_mascarado": mascara_cartao(self.cartao_final),
        }


@dataclass
class Pagamento:
    pagamento: str
    fatura: str
    valor_centavos: int
    data: date
    metodo: str = ""
    cartao_final: str = ""


def _data(texto: str, campo: str, linha: int) -> date:
    try:
        return date.fromisoformat((texto or "").strip())
    except ValueError:
        raise ValueError(f"linha {linha}: {campo} inválida: {texto!r} (use AAAA-MM-DD)") from None


def _centavos(texto: str, linha: int) -> int:
    try:
        valor = int((texto or "").strip())
    except ValueError:
        raise ValueError(f"linha {linha}: valor_centavos deve ser inteiro: {texto!r}") from None
    if valor <= 0:
        raise ValueError(f"linha {linha}: valor_centavos deve ser positivo")
    return valor


def ler_faturas(texto_csv: str) -> list[Fatura]:
    leitor = csv.DictReader(io.StringIO(texto_csv.strip()))
    obrigatorias = {"fatura", "cliente", "emissao", "vencimento", "valor_centavos", "status"}
    if not leitor.fieldnames or not obrigatorias.issubset({c.strip() for c in leitor.fieldnames}):
        raise ValueError("CSV de faturas precisa das colunas: " + ", ".join(sorted(obrigatorias)))
    faturas: list[Fatura] = []
    vistos: set[str] = set()
    for numero, linha in enumerate(leitor, start=2):
        codigo = (linha.get("fatura") or "").strip()
        if not codigo:
            continue
        if codigo in vistos:
            raise ValueError(f"linha {numero}: fatura duplicada: {codigo}")
        vistos.add(codigo)
        status = (linha.get("status") or "").strip().lower()
        if status not in ("aberta", "paga"):
            raise ValueError(f"linha {numero}: status deve ser aberta ou paga: {status!r}")
        emissao = _data(linha.get("emissao", ""), "emissao", numero)
        vencimento = _data(linha.get("vencimento", ""), "vencimento", numero)
        if vencimento < emissao:
            raise ValueError(f"linha {numero}: vencimento anterior à emissão")
        pagamento_txt = (linha.get("pagamento") or "").strip()
        faturas.append(Fatura(
            fatura=codigo,
            cliente=(linha.get("cliente") or "").strip(),
            emissao=emissao,
            vencimento=vencimento,
            valor_centavos=_centavos(linha.get("valor_centavos", ""), numero),
            status=status,
            pagamento=_data(pagamento_txt, "pagamento", numero) if pagamento_txt else None,
            email=(linha.get("email") or "").strip(),
            cartao_final=(linha.get("cartao_final") or "").strip(),
        ))
    if not faturas:
        raise ValueError("nenhuma fatura encontrada no CSV")
    return faturas


def ler_pagamentos(texto_csv: str) -> list[Pagamento]:
    if not texto_csv.strip():
        return []
    leitor = csv.DictReader(io.StringIO(texto_csv.strip()))
    obrigatorias = {"pagamento", "fatura", "valor_centavos", "data"}
    if not leitor.fieldnames or not obrigatorias.issubset({c.strip() for c in leitor.fieldnames}):
        raise ValueError("CSV de pagamentos precisa das colunas: " + ", ".join(sorted(obrigatorias)))
    pagamentos = []
    for numero, linha in enumerate(leitor, start=2):
        codigo = (linha.get("pagamento") or "").strip()
        if not codigo:
            continue
        pagamentos.append(Pagamento(
            pagamento=codigo,
            fatura=(linha.get("fatura") or "").strip(),
            valor_centavos=_centavos(linha.get("valor_centavos", ""), numero),
            data=_data(linha.get("data", ""), "data", numero),
            metodo=(linha.get("metodo") or "").strip(),
            cartao_final=(linha.get("cartao_final") or "").strip(),
        ))
    return pagamentos


def lembretes(faturas: list[Fatura], referencia: date) -> list[dict]:
    """Agenda de lembretes das faturas abertas: -3, 0, +3 e +7 dias do vencimento."""
    agenda = []
    for fatura in faturas:
        if fatura.status != "aberta":
            continue
        for marco in MARCOS_LEMBRETE:
            quando = fatura.vencimento + timedelta(days=marco)
            if quando < referencia:
                estado = "devido"
            elif quando == referencia:
                estado = "hoje"
            else:
                estado = "programado"
            agenda.append({
                "fatura": fatura.fatura,
                "cliente": fatura.cliente,
                "data": quando.isoformat(),
                "marco_dias": marco,
                "estado": estado,
                "email_mascarado": mascara_email(fatura.email),
                "valor_atualizado": reais(fatura.valor_atualizado(referencia)),
            })
    agenda.sort(key=lambda item: (item["data"], item["fatura"], item["marco_dias"]))
    return agenda


def conciliar(faturas: list[Fatura], pagamentos: list[Pagamento]) -> dict:
    por_codigo = {f.fatura: f for f in faturas}
    ja_conciliadas: set[str] = set()
    itens = []
    contagem = {"conciliado": 0, "divergente": 0, "orfao": 0, "duplicado": 0}
    for pag in pagamentos:
        fatura = por_codigo.get(pag.fatura)
        if fatura is None:
            resultado, diferenca = "orfao", pag.valor_centavos
        elif pag.fatura in ja_conciliadas:
            resultado, diferenca = "duplicado", pag.valor_centavos - fatura.valor_centavos
        elif pag.valor_centavos == fatura.valor_centavos:
            resultado, diferenca = "conciliado", 0
            ja_conciliadas.add(pag.fatura)
        else:
            resultado = "divergente"
            diferenca = pag.valor_centavos - fatura.valor_centavos
            ja_conciliadas.add(pag.fatura)
        contagem[resultado] += 1
        itens.append({
            "pagamento": pag.pagamento,
            "fatura": pag.fatura,
            "data": pag.data.isoformat(),
            "metodo": pag.metodo,
            "valor_centavos": pag.valor_centavos,
            "valor": reais(pag.valor_centavos),
            "diferenca_centavos": diferenca,
            "resultado": resultado,
            "cartao_mascarado": mascara_cartao(pag.cartao_final),
        })
    sem_comprovante = [f.fatura for f in faturas
                       if f.status == "paga" and f.fatura not in ja_conciliadas]
    total = len(pagamentos)
    return {
        "itens": itens,
        "contagem": contagem,
        "total_pagamentos": total,
        "taxa_conciliacao_pct": round(100 * contagem["conciliado"] / total, 1) if total else 0.0,
        "pagas_sem_comprovante": sem_comprovante,
    }


def analisar(faturas: list[Fatura], pagamentos: list[Pagamento], referencia: date) -> dict:
    abertas = [f for f in faturas if f.status == "aberta"]
    pagas = [f for f in faturas if f.status == "paga"]
    vencidas = [f for f in abertas if referencia > f.vencimento]
    vence_hoje = [f for f in abertas if referencia == f.vencimento]
    a_vencer = [f for f in abertas if referencia < f.vencimento]
    encargos = sum(sum(f.encargos(referencia)) for f in abertas)
    agenda = lembretes(faturas, referencia)
    proximos = [i for i in agenda if i["estado"] == "programado"]
    return {
        "referencia": referencia.isoformat(),
        "total_faturas": len(faturas),
        "total_centavos": sum(f.valor_centavos for f in faturas),
        "recebido_centavos": sum(f.valor_centavos for f in pagas),
        "em_aberto_centavos": sum(f.valor_centavos for f in abertas),
        "encargos_centavos": encargos,
        "em_aberto_atualizado_centavos": sum(f.valor_atualizado(referencia) for f in abertas),
        "vencidas": len(vencidas),
        "vencidas_centavos": sum(f.valor_centavos for f in vencidas),
        "vence_hoje": len(vence_hoje),
        "a_vencer": len(a_vencer),
        "a_vencer_centavos": sum(f.valor_centavos for f in a_vencer),
        "lembretes_devidos": sum(1 for i in agenda if i["estado"] in ("devido", "hoje")),
        "lembretes_proximos_7d": sum(
            1 for i in proximos
            if date.fromisoformat(i["data"]) <= referencia + timedelta(days=7)),
        "proximo_lembrete": proximos[0] if proximos else None,
        "faturas": [f.como_dict(referencia) for f in
                    sorted(faturas, key=lambda f: (f.vencimento, f.fatura))],
        "lembretes": agenda,
        "conciliacao": conciliar(faturas, pagamentos),
    }


def grafico_svg(resultado: dict) -> str:
    """Gráfico determinístico (byte a byte) gerado pelo próprio agente."""
    barras = [
        ("Recebido", resultado["recebido_centavos"], "#2e7d4f"),
        ("A vencer", resultado["a_vencer_centavos"], "#c99700"),
        ("Vence hoje", sum(f["valor_centavos"] for f in resultado["faturas"]
                           if f["situacao"] == "vence_hoje"), "#d2691e"),
        ("Vencidas", resultado["vencidas_centavos"], "#b03a2e"),
        ("Encargos", resultado["encargos_centavos"], "#5b4a8a"),
    ]
    maior = max(v for _, v, _ in barras) or 1
    linhas = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="720" height="360" viewBox="0 0 720 360">',
        '<rect width="720" height="360" fill="#f7f0dd"/>',
        '<text x="36" y="42" font-family="monospace" font-size="21" fill="#3a2a18">'
        'ARA 614 · Faturas Automáticas — fita da registradora</text>',
        f'<text x="36" y="66" font-family="monospace" font-size="13" fill="#6b5636">'
        f'referência {resultado["referencia"]} · {resultado["total_faturas"]} faturas · '
        f'total {reais(resultado["total_centavos"])}</text>',
    ]
    for indice, (rotulo, valor, cor) in enumerate(barras):
        y = 96 + indice * 48
        largura = max(2, round(430 * valor / maior))
        linhas.append(f'<text x="36" y="{y + 16}" font-family="monospace" font-size="14" '
                      f'fill="#3a2a18">{rotulo}</text>')
        linhas.append(f'<rect x="160" y="{y}" width="{largura}" height="24" fill="{cor}"/>')
        linhas.append(f'<text x="{168 + largura}" y="{y + 16}" font-family="monospace" '
                      f'font-size="14" fill="#3a2a18">{reais(valor)}</text>')
    linhas.append('<text x="36" y="344" font-family="monospace" font-size="12" fill="#6b5636">'
                  'simulação local com dados de exemplo · nenhum envio real</text>')
    linhas.append("</svg>")
    return "\n".join(linhas) + "\n"
