"""Gera assets/print.png e assets/demo.gif (820x460) com PIL.

Desenha a caixa registradora antiga com a fita de papel saindo, usando os
valores reais da demo. A animação faz a fita crescer linha a linha.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parents[1]
LARG, ALT = 820, 460
LINHAS_FITA = [
    "F-1001 Padaria   1.535,00",
    "F-1005 Prisma    1.004,50",
    "F-1003 Oficina     845,00",
    "F-1004 Horizonte 2.100,00",
    "F-1007 Girassol  1.750,00",
    "-------------------------",
    "EM ABERTO R$     7.234,50",
    "lembretes devidos: 10",
    "conciliacao: 40,0%",
]


def fonte(tamanho, negrito=False):
    candidatos = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if negrito
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf" if negrito
        else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    ]
    for caminho in candidatos:
        if Path(caminho).exists():
            return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default()


def cena(quadro=12, total_quadros=12):
    img = Image.new("RGB", (LARG, ALT), (43, 29, 18))
    d = ImageDraw.Draw(img)
    for x in range(0, LARG, 48):  # tábuas do balcão
        d.line([(x, 0), (x, ALT)], fill=(51, 36, 22), width=2)
    d.rectangle([0, 392, LARG, ALT], fill=(62, 42, 24))
    d.line([(0, 392), (LARG, 392)], fill=(201, 162, 77), width=3)
    # corpo da registradora
    d.rounded_rectangle([70, 92, 520, 398], radius=28, fill=(92, 66, 20),
                        outline=(46, 32, 8), width=6)
    d.rounded_rectangle([70, 92, 520, 150], radius=28, fill=(122, 90, 34))
    d.rectangle([70, 128, 520, 152], fill=(122, 90, 34))
    d.rounded_rectangle([150, 104, 440, 146], radius=10, fill=(61, 44, 13),
                        outline=(201, 162, 77), width=2)
    d.text((295, 112), "FATURAS AUTOMÁTICAS", font=fonte(19, True),
           fill=(247, 231, 187), anchor="ma")
    d.text((295, 134), "ARA 614", font=fonte(11), fill=(217, 189, 122), anchor="ma")
    # janela do total (conta até o valor da demo)
    fracao = quadro / total_quadros
    total = round(723450 * fracao)
    texto_total = f"R$ {total // 100:,}".replace(",", ".") + f",{total % 100:02d}"
    d.rounded_rectangle([150, 166, 440, 226], radius=8, fill=(247, 240, 221),
                        outline=(138, 109, 47), width=5)
    d.text((295, 172), "EM ABERTO ATUALIZADO", font=fonte(11), fill=(107, 86, 54), anchor="ma")
    d.text((295, 190), texto_total, font=fonte(30, True), fill=(58, 42, 24), anchor="ma")
    # teclas redondas
    rotulos = ["TOTAL", "RECEB.", "ABERTO", "VENC.", "ENCAR.",
               "F-1001", "F-1003", "F-1004", "F-1005", "F-1007"]
    for i, rotulo in enumerate(rotulos):
        cx, cy = 128 + (i % 5) * 84, 272 + (i // 5) * 74
        apertada = (quadro - 1) % 10 == i
        d.ellipse([cx - 32, cy - 32 + (4 if apertada else 0),
                   cx + 32, cy + 32 + (4 if apertada else 0)],
                  fill=(232, 217, 174), outline=(46, 32, 8), width=3)
        d.text((cx, cy - 8 + (4 if apertada else 0)), rotulo, font=fonte(11, True),
               fill=(74, 53, 15), anchor="ma")
    # manivela girando
    import math
    ang = quadro * math.pi / 3
    cx, cy = 532, 316
    d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=(201, 162, 77),
              outline=(46, 32, 8), width=3)
    px, py = cx + 36 * math.cos(ang), cy + 36 * math.sin(ang)
    d.line([(cx, cy), (px, py)], fill=(201, 162, 77), width=9)
    d.ellipse([px - 13, py - 13, px + 13, py + 13], fill=(176, 58, 46),
              outline=(46, 32, 8), width=3)
    # fita de papel crescendo
    visiveis = max(1, round(len(LINHAS_FITA) * fracao))
    altura_fita = 64 + visiveis * 24
    d.polygon([(596, 66), (788, 56), (788, 56 + altura_fita), (596, 66 + altura_fita)],
              fill=(253, 250, 240), outline=(185, 166, 120))
    d.text((692, 74), "*** FITA ***", font=fonte(14, True), fill=(58, 42, 24), anchor="ma")
    d.text((692, 94), "15/12/2026 · local", font=fonte(11), fill=(107, 86, 54), anchor="ma")
    for i, linha in enumerate(LINHAS_FITA[:visiveis]):
        cor = (176, 58, 46) if i == 6 else (58, 42, 24)
        d.text((608, 118 + i * 24), linha, font=fonte(11, i == 6), fill=cor)
    d.text((36, 420), "cobrança · lembrete · conciliação — sem sair da máquina",
           font=fonte(15), fill=(203, 178, 122))
    return img


def main():
    assets = RAIZ / "assets"
    assets.mkdir(exist_ok=True)
    cena(12, 12).save(assets / "print.png")
    quadros = [cena(i, 12) for i in range(1, 13)]
    quadros[0].save(assets / "demo.gif", save_all=True, append_images=quadros[1:],
                    duration=180, loop=0)
    print("assets/print.png e assets/demo.gif gerados (820x460, 12 quadros)")


if __name__ == "__main__":
    main()
