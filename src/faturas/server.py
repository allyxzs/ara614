"""Servidor local do ARA 614 — somente 127.0.0.1:6140, sem rede externa."""
from __future__ import annotations

import json
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .core import REFERENCIA_DEMO, analisar, ler_faturas, ler_pagamentos
from .web import PAGINA

PORTA = 6140
RAIZ = Path(__file__).resolve().parents[2]


def resultado_demo() -> dict:
    faturas = ler_faturas((RAIZ / "exemplo" / "faturas.csv").read_text(encoding="utf-8"))
    pagamentos = ler_pagamentos((RAIZ / "exemplo" / "pagamentos.csv").read_text(encoding="utf-8"))
    return analisar(faturas, pagamentos, REFERENCIA_DEMO)


class Manipulador(BaseHTTPRequestHandler):
    def _json(self, dados: dict, status: int = 200) -> None:
        corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self) -> None:  # noqa: N802
        if self.path in ("/", "/index.html"):
            corpo = PAGINA.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)
        elif self.path == "/api/health":
            self._json({"status": "ok", "agente": "ara614", "porta": PORTA})
        elif self.path == "/api/demo":
            self._json(resultado_demo())
        else:
            self._json({"erro": "rota não encontrada"}, 404)

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/api/analisar":
            self._json({"erro": "rota não encontrada"}, 404)
            return
        try:
            tamanho = int(self.headers.get("Content-Length", "0"))
            pedido = json.loads(self.rfile.read(tamanho) or b"{}")
            referencia = date.fromisoformat(pedido.get("referencia") or REFERENCIA_DEMO.isoformat())
            faturas = ler_faturas(pedido.get("faturas_csv", ""))
            pagamentos = ler_pagamentos(pedido.get("pagamentos_csv", ""))
            self._json(analisar(faturas, pagamentos, referencia))
        except (ValueError, json.JSONDecodeError) as erro:
            self._json({"erro": str(erro)}, 400)

    def log_message(self, *args) -> None:  # silêncio: nada de log com dados
        pass


def servir(porta: int = PORTA) -> None:
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), Manipulador)
    print(f"ARA 614 em http://127.0.0.1:{porta} (Ctrl+C para parar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()
