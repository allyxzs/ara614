"""CLI do ARA 614 — Faturas Automáticas."""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
from datetime import date
from pathlib import Path

from . import __version__
from .core import (REFERENCIA_DEMO, analisar, grafico_svg, lembretes,
                   ler_faturas, ler_pagamentos, mascara_segredo, reais)
from .server import PORTA, resultado_demo, servir

RAIZ = Path(__file__).resolve().parents[2]


def _ler(caminho: str) -> str:
    return Path(caminho).read_text(encoding="utf-8")


def _referencia(texto: str | None) -> date:
    return date.fromisoformat(texto) if texto else REFERENCIA_DEMO


def _imprimir_resumo(resultado: dict) -> None:
    print(f"ARA 614 · Faturas Automáticas — referência {resultado['referencia']} "
          "(simulação local, sem envio real)")
    print(f"faturas: {resultado['total_faturas']} · total {reais(resultado['total_centavos'])}")
    print(f"recebido: {reais(resultado['recebido_centavos'])} · "
          f"em aberto: {reais(resultado['em_aberto_centavos'])} · "
          f"encargos: {reais(resultado['encargos_centavos'])} · "
          f"em aberto atualizado: {reais(resultado['em_aberto_atualizado_centavos'])}")
    print(f"vencidas: {resultado['vencidas']} ({reais(resultado['vencidas_centavos'])}) · "
          f"vence hoje: {resultado['vence_hoje']} · "
          f"a vencer: {resultado['a_vencer']} ({reais(resultado['a_vencer_centavos'])})")
    proximo = resultado["proximo_lembrete"]
    print(f"lembretes devidos: {resultado['lembretes_devidos']} · "
          f"próximos 7 dias: {resultado['lembretes_proximos_7d']} · "
          f"próximo: {proximo['data'] + ' ' + proximo['fatura'] if proximo else '—'}")
    conc = resultado["conciliacao"]
    print(f"conciliação: {conc['contagem']['conciliado']}/{conc['total_pagamentos']} "
          f"({conc['taxa_conciliacao_pct']}%) · divergentes {conc['contagem']['divergente']} · "
          f"órfãos {conc['contagem']['orfao']} · duplicados {conc['contagem']['duplicado']}")
    for fatura in resultado["faturas"]:
        print(f"  {fatura['fatura']} {fatura['cliente']}: {fatura['valor_atualizado']} "
              f"venc. {fatura['vencimento']} [{fatura['situacao']}] {fatura['email_mascarado']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ara614",
        description="ARA 614 Faturas Automáticas — cobrança, lembrete e conciliação locais.")
    parser.add_argument("--version", action="version", version=f"ara614 {__version__}")
    sub = parser.add_subparsers(dest="comando")
    sub.add_parser("demo", help="demonstração determinística offline com exemplo/")
    grafico = sub.add_parser("grafico", help="gera assets/grafico.svg (ou o arquivo dado)")
    grafico.add_argument("arquivo", nargs="?", default=str(RAIZ / "assets" / "grafico.svg"))
    serve = sub.add_parser("serve", help=f"interface web em 127.0.0.1:{PORTA}")
    serve.add_argument("--porta", type=int, default=PORTA)
    for nome, ajuda in (("analisar", "analisa CSVs de faturas e pagamentos"),
                        ("lembretes", "agenda de lembretes (-3/0/+3/+7 dias)"),
                        ("conciliar", "concilia pagamentos com faturas")):
        cmd = sub.add_parser(nome, help=ajuda)
        cmd.add_argument("--faturas", default=str(RAIZ / "exemplo" / "faturas.csv"))
        cmd.add_argument("--pagamentos", default=str(RAIZ / "exemplo" / "pagamentos.csv"))
        cmd.add_argument("--referencia", default=None, help="AAAA-MM-DD (padrão: demo)")
        cmd.add_argument("--json", action="store_true", help="saída JSON")
    enviar = sub.add_parser(
        "enviar-lembretes",
        help="envia os lembretes devidos para uma URL indicada por você (nunca na demo)")
    enviar.add_argument("--url", default=None,
                        help="URL do seu webhook; sem ela, nada é enviado")
    enviar.add_argument("--token-env", default=None,
                        help="nome da variável de ambiente com o token (mascarado na saída)")
    enviar.add_argument("--faturas", default=str(RAIZ / "exemplo" / "faturas.csv"))
    enviar.add_argument("--referencia", default=None)

    args = parser.parse_args(argv)
    comando = args.comando or "demo"
    try:
        if comando == "demo":
            _imprimir_resumo(resultado_demo())
        elif comando == "grafico":
            destino = Path(args.arquivo)
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(grafico_svg(resultado_demo()), encoding="utf-8")
            print(f"gráfico escrito em {destino}")
        elif comando == "serve":
            servir(args.porta)
        elif comando in ("analisar", "lembretes", "conciliar"):
            referencia = _referencia(args.referencia)
            faturas = ler_faturas(_ler(args.faturas))
            pagamentos = ler_pagamentos(_ler(args.pagamentos)) if args.pagamentos else []
            resultado = analisar(faturas, pagamentos, referencia)
            if args.json:
                print(json.dumps(resultado, ensure_ascii=False, indent=2))
            elif comando == "analisar":
                _imprimir_resumo(resultado)
            elif comando == "lembretes":
                for item in lembretes(faturas, referencia):
                    print(f"{item['data']} [{item['estado']}] {item['fatura']} "
                          f"{item['cliente']} {item['valor_atualizado']} {item['email_mascarado']}")
            else:
                for item in resultado["conciliacao"]["itens"]:
                    print(f"{item['pagamento']} → {item['fatura']}: {item['resultado']} "
                          f"{item['valor']} (dif. {reais(item['diferenca_centavos'])}) "
                          f"{item['cartao_mascarado']}")
        elif comando == "enviar-lembretes":
            if not args.url:
                print("nada enviado: informe --url com o webhook do seu serviço. "
                      "A demo e os testes nunca acessam a rede.", file=sys.stderr)
                return 2
            referencia = _referencia(args.referencia)
            faturas = ler_faturas(_ler(args.faturas))
            devidos = [i for i in lembretes(faturas, referencia)
                       if i["estado"] in ("devido", "hoje")]
            token = os.environ.get(args.token_env, "") if args.token_env else ""
            corpo = json.dumps({"lembretes": devidos}, ensure_ascii=False).encode("utf-8")
            pedido = urllib.request.Request(
                args.url, data=corpo, method="POST",
                headers={"Content-Type": "application/json",
                         **({"Authorization": f"Bearer {token}"} if token else {})})
            with urllib.request.urlopen(pedido, timeout=15) as resposta:
                print(f"{len(devidos)} lembrete(s) enviados para a URL indicada "
                      f"(HTTP {resposta.status}; token {mascara_segredo(token) if token else 'ausente'})")
    except (ValueError, OSError) as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
