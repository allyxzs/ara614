import json
import sys
import threading
import unittest
import urllib.request
from datetime import date
from http.server import ThreadingHTTPServer
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from faturas.cli import main  # noqa: E402
from faturas.core import (analisar, conciliar, grafico_svg, lembretes,  # noqa: E402
                          ler_faturas, ler_pagamentos, mascara_cartao,
                          mascara_email, mascara_segredo, reais)
from faturas.server import Manipulador, resultado_demo  # noqa: E402

REF = date(2026, 12, 15)
FATURAS = (RAIZ / "exemplo" / "faturas.csv").read_text(encoding="utf-8")
PAGAMENTOS = (RAIZ / "exemplo" / "pagamentos.csv").read_text(encoding="utf-8")


class TestNucleo(unittest.TestCase):
    def setUp(self):
        self.faturas = ler_faturas(FATURAS)
        self.pagamentos = ler_pagamentos(PAGAMENTOS)
        self.resultado = analisar(self.faturas, self.pagamentos, REF)

    def test_demo_valores(self):
        r = self.resultado
        self.assertEqual(r["total_faturas"], 8)
        self.assertEqual(r["total_centavos"], 1353500)
        self.assertEqual(r["recebido_centavos"], 636000)
        self.assertEqual(r["em_aberto_centavos"], 717500)
        self.assertEqual(r["encargos_centavos"], 5950)
        self.assertEqual(r["em_aberto_atualizado_centavos"], 723450)
        self.assertEqual((r["vencidas"], r["vence_hoje"], r["a_vencer"]), (2, 1, 2))

    def test_encargos_multa_e_juros(self):
        por_codigo = {f.fatura: f for f in self.faturas}
        self.assertEqual(por_codigo["F-1001"].encargos(REF), (3000, 500))   # 10 dias
        self.assertEqual(por_codigo["F-1005"].encargos(REF), (1960, 490))   # 15 dias
        self.assertEqual(por_codigo["F-1003"].encargos(REF), (0, 0))        # vence hoje
        self.assertEqual(por_codigo["F-1002"].encargos(REF), (0, 0))        # paga

    def test_lembretes(self):
        agenda = lembretes(self.faturas, REF)
        self.assertEqual(len(agenda), 20)  # 5 abertas × 4 marcos
        self.assertEqual(self.resultado["lembretes_devidos"], 10)
        self.assertEqual(self.resultado["lembretes_proximos_7d"], 6)
        self.assertEqual(self.resultado["proximo_lembrete"]["data"], "2026-12-17")
        self.assertEqual(self.resultado["proximo_lembrete"]["fatura"], "F-1004")

    def test_conciliacao(self):
        conc = conciliar(self.faturas, self.pagamentos)
        self.assertEqual(conc["contagem"],
                         {"conciliado": 2, "divergente": 1, "orfao": 1, "duplicado": 1})
        self.assertEqual(conc["taxa_conciliacao_pct"], 40.0)
        divergente = [i for i in conc["itens"] if i["resultado"] == "divergente"][0]
        self.assertEqual(divergente["diferenca_centavos"], -5000)

    def test_mascaras(self):
        self.assertEqual(mascara_email("contato@padaria.example"), "c••••@padaria.example")
        self.assertEqual(mascara_cartao("1234"), "••••1234")
        self.assertEqual(mascara_segredo("segredo-total-9876"), "••••9876")
        texto = json.dumps(self.resultado, ensure_ascii=False)
        self.assertNotIn("contato@padaria.example", texto)

    def test_reais(self):
        self.assertEqual(reais(1353500), "R$ 13.535,00")
        self.assertEqual(reais(-5000), "-R$ 50,00")
        self.assertEqual(reais(5), "R$ 0,05")

    def test_validacoes(self):
        with self.assertRaises(ValueError):
            ler_faturas("fatura,cliente\nF-1,X\n")
        with self.assertRaises(ValueError):
            ler_faturas(FATURAS + FATURAS.splitlines()[1] + "\n")  # duplicada
        with self.assertRaises(ValueError):
            ler_faturas(FATURAS.replace("150000", "-1"))
        with self.assertRaises(ValueError):
            ler_faturas(FATURAS.replace("aberta", "cancelada", 1))

    def test_grafico_deterministico(self):
        svg1, svg2 = grafico_svg(self.resultado), grafico_svg(resultado_demo())
        self.assertEqual(svg1, svg2)
        self.assertIn("R$ 6.360,00", svg1)


class TestCliServidor(unittest.TestCase):
    def test_cli_demo_e_envio_sem_url(self):
        self.assertEqual(main(["demo"]), 0)
        self.assertEqual(main(["lembretes"]), 0)
        self.assertEqual(main(["conciliar"]), 0)
        self.assertEqual(main(["enviar-lembretes"]), 2)  # sem URL: nada sai

    def test_servidor(self):
        servidor = ThreadingHTTPServer(("127.0.0.1", 0), Manipulador)
        porta = servidor.server_address[1]
        fio = threading.Thread(target=servidor.serve_forever, daemon=True)
        fio.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/health") as resp:
                self.assertEqual(json.load(resp)["agente"], "ara614")
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/demo") as resp:
                self.assertEqual(json.load(resp)["total_centavos"], 1353500)
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/") as resp:
                pagina = resp.read().decode("utf-8")
            self.assertIn("Faturas Automáticas", pagina)
            pedido = urllib.request.Request(
                f"http://127.0.0.1:{porta}/api/analisar",
                data=json.dumps({"faturas_csv": FATURAS, "pagamentos_csv": PAGAMENTOS,
                                 "referencia": "2026-12-15"}).encode(),
                headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(pedido) as resp:
                self.assertEqual(json.load(resp)["encargos_centavos"], 5950)
        finally:
            servidor.shutdown()
            servidor.server_close()


if __name__ == "__main__":
    unittest.main()
