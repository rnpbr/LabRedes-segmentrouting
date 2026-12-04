#!/usr/bin/env python3
"""Gera as figuras do lab pce-dynamic-path (variantes clara e escura).

    python3 gerar-figuras.py            # reescreve os .svg deste diretorio

Mesma paleta das figuras do lab bgp-lu: cada token tem um valor claro e um
escuro, e cada figura e escrita duas vezes (<nome>.svg e <nome>-escuro.svg).
"""
import math
import sys
from pathlib import Path

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent

PAL = {
    "canvas": ("#ffffff", "#0b1820"),
    "card": ("#ffffff", "#14262f"),
    "border": ("#dde8ec", "#1d3542"),
    "panel": ("#f4f8fa", "#10222c"),
    "panel_stroke": ("#c6dae2", "#254554"),
    "rule": ("#d4e1e7", "#2c4857"),
    "faint": ("#e4edf0", "#1c333f"),
    "ink": ("#0e2430", "#e8f2f6"),
    "ink2": ("#55707c", "#9db4be"),
    "ink3": ("#8ba2ad", "#6d8896"),
    "green": ("#0a7f5c", "#42cf9a"),
    "amber": ("#a2660a", "#f0b352"),
    "red": ("#bd2f56", "#ff7592"),
    "blue": ("#2b6a93", "#75b8e8"),
    "purple": ("#5f45bd", "#ac95f8"),
}
SANS = "Inter,'Segoe UI',system-ui,-apple-system,'Helvetica Neue',Arial,sans-serif"
MONO = "'JetBrains Mono','DejaVu Sans Mono',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class SVG:
    def __init__(self, w, h, title, desc):
        self.w, self.h, self.items = w, h, []
        self.title, self.desc = title, desc

    def add(self, s):
        self.items.append(s)

    def text(self, x, y, t, size=12, color="ink2", weight=None, anchor="start", mono=False, ls=None, opacity=None):
        a = f' font-weight="{weight}"' if weight else ""
        a += f' text-anchor="{anchor}"' if anchor != "start" else ""
        a += f' letter-spacing="{ls}"' if ls is not None else ""
        a += f' opacity="{opacity}"' if opacity is not None else ""
        fam = MONO if mono else SANS
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-size="{size}" fill="{{{color}}}"{a}>{esc(t)}</text>')

    def rect(self, x, y, w, h, rx=10, fill="card", stroke="rule", sw=1, dash=None, opacity=None):
        a = f' stroke-dasharray="{dash}"' if dash else ""
        a += f' opacity="{opacity}"' if opacity is not None else ""
        st = f' stroke="{{{stroke}}}" stroke-width="{sw}"' if stroke else ""
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{{{fill}}}"{st}{a}/>')

    def line(self, x1, y1, x2, y2, color="ink2", sw=2, dash=None, opacity=None, cap="round", marker=None):
        a = f' stroke-dasharray="{dash}"' if dash else ""
        a += f' opacity="{opacity}"' if opacity is not None else ""
        a += f' marker-end="url(#{marker})"' if marker else ""
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{{{color}}}" stroke-width="{sw}" stroke-linecap="{cap}"{a}/>')

    def path(self, d, color="ink2", sw=2, dash=None, opacity=None, marker=None, fill="none"):
        a = f' stroke-dasharray="{dash}"' if dash else ""
        a += f' opacity="{opacity}"' if opacity is not None else ""
        a += f' marker-end="url(#{marker})"' if marker else ""
        f = "none" if fill == "none" else f"{{{fill}}}"
        self.add(f'<path d="{d}" fill="{f}" stroke="{{{color}}}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"{a}/>')

    def pill(self, cx, cy, t, color="ink2", size=11, weight="700", mono=False, pad=9, fill="card"):
        w = len(t) * size * (0.62 if mono else 0.58) + 2 * pad
        h = size + 11
        self.rect(cx - w / 2, cy - h / 2, w, h, rx=h / 2, fill=fill, stroke=color, sw=1.4)
        self.text(cx, cy + size * 0.36, t, size=size, color=color, weight=weight, anchor="middle", mono=mono)
        return w

    def header(self, kicker, title, right):
        self.text(48, 44, kicker, size=10.5, color="ink3", weight="700", ls="1.7")
        self.text(48, 76, title, size=24, color="ink", weight="700", ls="-0.4")
        self.text(self.w - 48, 76, right, size=12.5, color="ink2", anchor="end")

    def render(self, dark):
        idx = 1 if dark else 0
        defs = []
        for name in ("ink2", "green", "red", "purple", "blue", "amber"):
            c = PAL[name][idx]
            defs.append(
                f'<marker id="seta-{name}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
                f'<path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>')
        body = "\n".join(self.items)
        for k, v in PAL.items():
            body = body.replace("{" + k + "}", v[idx])
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" '
            f'role="img" aria-labelledby="titulo descricao" font-family="{SANS}">\n'
            f'<title id="titulo">{esc(self.title)}</title>\n<desc id="descricao">{esc(self.desc)}</desc>\n'
            f'<defs>{"".join(defs)}</defs>\n'
            f'<rect width="{self.w}" height="{self.h}" rx="18" fill="{PAL["canvas"][idx]}" stroke="{PAL["border"][idx]}"/>\n'
            f'{body}\n</svg>\n')

    def save(self, base):
        (OUT / f"{base}.svg").write_text(self.render(False), encoding="utf-8")
        (OUT / f"{base}-escuro.svg").write_text(self.render(True), encoding="utf-8")


def node(s, cx, cy, name, city, lo, label, tag=None, tag_color="ink2", w=196):
    h = 74
    s.rect(cx - w / 2, cy - h / 2, w, h, rx=14, fill="card", stroke="panel_stroke", sw=1.6)
    s.text(cx, cy - 12, name, size=15, color="ink", weight="700", anchor="middle")
    s.text(cx, cy + 6, city, size=11, color="ink2", anchor="middle")
    s.text(cx, cy + 25, f"{lo} · {label}", size=11, color="ink2", anchor="middle", mono=True)
    if tag:
        s.pill(cx, cy - h / 2 - 2, tag, color=tag_color, size=10)


def edge_pt(a, b, r_a, r_b):
    (x1, y1), (x2, y2) = a, b
    d = math.hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / d, (y2 - y1) / d
    return x1 + ux * r_a, y1 + uy * r_a, x2 - ux * r_b, y2 - uy * r_b


# ---------------------------------------------------------------- figura 1
def topologia():
    s = SVG(1600, 930, "Topologia do laboratório SR-TE com PCE",
            "Os cinco PoPs do lab explicit-policy: CE, SP, BA, MG e RJ. O caminho IGP CE-SP-RJ tem custo 20 e 40 ms; "
            "o caminho CE-BA-MG-RJ tem custo 38 e 26 ms. Um sexto XRd, no papel de SR-PCE, fica atrás de pop-sp, "
            "recebe a topologia por BGP-LS e fala PCEP com os headends pop-ce e pop-rj. Uma universidade em cada ponta.")
    s.header("FIGURA 1 · SR-TE COM PCE", "Topologia e planos de controle",
             "mesmos cinco PoPs do explicit-policy · um controlador · duas universidades")

    P = {"ce": (930, 290), "sp": (640, 500), "ba": (1220, 500), "rj": (930, 720), "mg": (1220, 720)}
    # area OSPF
    s.rect(500, 200, 860, 600, rx=22, fill="panel", stroke="panel_stroke", sw=1.5, dash="8 7")
    s.text(1340, 228, "OSPFv2 · área 0 · AS 65000", size=12, color="ink2", weight="700", anchor="end")
    s.text(1340, 246, "SRGB 16000–23999 · label = 16000 + índice", size=10.5, color="ink3", anchor="end")

    links = [("ce", "sp", "amber", "10 · 30 ms"), ("sp", "rj", "amber", "10 · 10 ms"),
             ("ce", "ba", "green", "20 · 8 ms"), ("ba", "mg", "green", "8 · 8 ms"), ("mg", "rj", "green", "10 · 10 ms")]
    for a, b, c, lab in links:
        x1, y1, x2, y2 = edge_pt(P[a], P[b], 0, 0)
        s.line(x1, y1, x2, y2, color=c, sw=5, dash=None if c == "green" else "10 7")
    for a, b, c, lab in links:
        (x1, y1), (x2, y2) = P[a], P[b]
        s.pill((x1 + x2) / 2, (y1 + y2) / 2, lab, color=c, size=11.5, mono=True)

    node(s, *P["ce"], "pop-ce", "Fortaleza", "10.0.0.1", "16100", "headend · PCC", "purple")
    node(s, *P["sp"], "pop-sp", "São Paulo · hub IGP", "10.0.0.2", "16200", "alto-falante BGP-LS", "blue")
    node(s, *P["ba"], "pop-ba", "Salvador", "10.0.0.3", "16300")
    node(s, *P["mg"], "pop-mg", "Belo Horizonte", "10.0.0.4", "16350")
    node(s, *P["rj"], "pop-rj", "Rio de Janeiro", "10.0.0.5", "16400", "headend · PCC", "purple")

    # universidades
    for key, y, name, net in (("ce", 128, "univ-ce", "198.51.100.10/24"), ("rj", 868, "univ-rj", "203.0.113.10/24")):
        x = P[key][0]
        s.line(x, P[key][1] + (-37 if key == "ce" else 37), x, y + (24 if key == "ce" else -24), color="ink3", sw=2)
        s.rect(x - 92, y - 24, 184, 48, rx=12, fill="panel", stroke="panel_stroke", sw=1.2)
        s.text(x, y - 3, name, size=13, color="ink", weight="700", anchor="middle")
        s.text(x, y + 14, net, size=10.5, color="ink2", anchor="middle", mono=True)
    s.text(P["ce"][0] + 108, 132, "rota com cor 100 (baixa latência)", size=10.5, color="ink3")

    # controlador
    cx, cy = 190, 500
    s.rect(cx - 150, cy - 112, 300, 224, rx=18, fill="card", stroke="purple", sw=1.8)
    s.text(cx, cy - 80, "pce · XRd 7.10.2", size=15, color="ink", weight="700", anchor="middle")
    s.text(cx, cy - 61, "192.0.2.11 · em banda, atrás de pop-sp", size=10.5, color="ink2", anchor="middle")
    s.rect(cx - 128, cy - 44, 256, 62, rx=10, fill="panel", stroke="purple", sw=1)
    s.text(cx, cy - 22, "SR-PCE", size=12.5, color="purple", weight="700", anchor="middle")
    s.text(cx, cy - 4, "topologia · CSPF · PCEP :4189", size=10.5, color="ink2", anchor="middle", mono=True)
    s.rect(cx - 128, cy + 28, 256, 62, rx=10, fill="panel", stroke="blue", sw=1)
    s.text(cx, cy + 50, "BGP · link-state", size=12.5, color="blue", weight="700", anchor="middle")
    s.text(cx, cy + 68, "router bgp 65000 · sem IGP", size=10.5, color="ink2", anchor="middle", mono=True)
    s.line(cx, cy + 26, cx, cy + 21, color="blue", sw=1.8, marker="seta-blue")
    s.text(cx + 10, cy + 25, "NLRIs → topologia", size=9.5, color="blue", weight="700")

    # enlace fisico SP-PCE e sessao BGP-LS
    s.line(cx + 150, cy, P["sp"][0] - 98, cy, color="ink3", sw=3)
    s.text((cx + 150 + P["sp"][0] - 98) / 2, cy + 20, "192.0.2.10/31", size=10.5, color="ink3", anchor="middle", mono=True)
    s.pill((cx + 150 + P["sp"][0] - 98) / 2, cy - 22, "BGP-LS", color="blue", size=11)

    # sessoes PCEP (logicas)
    s.path(f"M {P['ce'][0]-98} {P['ce'][1]} C 560 290, 300 300, {cx} {cy-112}", color="purple", sw=2.4, dash="7 6")
    s.pill(470, 296, "PCEP", color="purple", size=11)
    s.path(f"M {P['rj'][0]-98} {P['rj'][1]} C 560 720, 300 720, {cx} {cy+112}", color="purple", sw=2.4, dash="7 6")
    s.pill(470, 704, "PCEP", color="purple", size=11)

    # legenda
    lx, ly = 48, 812
    s.rect(lx, ly - 30, 420, 112, rx=12, fill="panel", stroke="panel_stroke", sw=1)
    s.line(lx + 20, ly - 6, lx + 64, ly - 6, color="amber", sw=5, dash="10 7")
    s.text(lx + 76, ly - 2, "caminho IGP · CE–SP–RJ · custo 20 · 40 ms", size=11.5, color="ink2")
    s.line(lx + 20, ly + 18, lx + 64, ly + 18, color="green", sw=5)
    s.text(lx + 76, ly + 22, "menor atraso · CE–BA–MG–RJ · custo 38 · 26 ms", size=11.5, color="ink2")
    s.line(lx + 20, ly + 42, lx + 64, ly + 42, color="purple", sw=2.4, dash="7 6")
    s.text(lx + 76, ly + 46, "sessão lógica PCEP (em banda, via pop-sp)", size=11.5, color="ink2")
    s.text(lx + 20, ly + 70, "rótulos dos enlaces: custo OSPF · atraso anunciado", size=10.5, color="ink3")
    s.save("topology-pce-dynamic-path")


# ---------------------------------------------------------------- figura 2
def laco():
    s = SVG(1600, 600, "Laço de controle do circuito dinâmico",
            "Fluxo da informação no lab: o OSPF anuncia custo e atraso de cada enlace; pop-sp exporta o LSDB por BGP-LS; "
            "o XRd do PCE recebe os NLRIs por BGP; o SR-PCE monta a topologia e calcula o caminho com CSPF na métrica pedida; "
            "a policy chega ao headend por PCInitiate ou PCUpdate; a rota BGP com cor 100 é encaminhada pela policy. O pedido "
            "vem da configuração do PCE ou do próprio headend, por ODN. Quando a topologia ou o atraso mudam, o SR-PCE "
            "recalcula sozinho os caminhos dinâmicos e envia PCUpdate; listas explícitas não são recalculadas.")
    s.header("FIGURA 2 · DO ENLACE AO PACOTE", "Laço de controle",
             "topologia sobe por BGP-LS · caminho desce por PCEP")
    boxes = [
        ("1 · rede", "OSPF + PM", ["custo IGP e atraso", "por enlace (RFC 7471)"], "ink2"),
        ("2 · pop-sp", "BGP-LS", ["exporta o LSDB:", "nós, enlaces, SIDs"], "blue"),
        ("3 · pce", "BGP", ["recebe os NLRIs", "link-state"], "blue"),
        ("4 · pce", "SR-PCE", ["CSPF na métrica pedida", "(igp, te, latency)"], "purple"),
        ("5 · pop-ce", "PCEP", ["PCInitiate cria", "PCUpdate troca a lista"], "purple"),
        ("6 · serviço", "BGP cor 100", ["a rota da universidade", "cai na policy"], "green"),
    ]
    x0, y0, w, h, gap = 48, 210, 220, 150, 33
    centers = []
    for i, (kick, title, lines, c) in enumerate(boxes):
        x = x0 + i * (w + gap)
        s.rect(x, y0, w, h, rx=16, fill="card", stroke=c, sw=1.8)
        s.text(x + 18, y0 + 30, kick, size=10.5, color="ink3", weight="700", ls="1.2")
        s.text(x + 18, y0 + 62, title, size=19, color=c if c != "ink2" else "ink", weight="700")
        for j, l in enumerate(lines):
            s.text(x + 18, y0 + 94 + j * 19, l, size=12, color="ink2")
        centers.append((x, x + w))
        if i:
            s.line(centers[i - 1][1] + 4, y0 + h / 2, x - 6, y0 + h / 2, color="ink2", sw=2.2, marker="seta-ink2")

    # pedidos: configuracao do PCE (PCInitiate) ou ODN no headend (delegacao)
    px = centers[3][0] + w / 2
    s.rect(px - 128, 108, 256, 58, rx=12, fill="panel", stroke="purple", sw=1.2, dash="5 4")
    s.text(px, 132, "pce segment-routing traffic-eng", size=10.5, color="purple", weight="700", anchor="middle", mono=True)
    s.text(px, 151, "o operador pede: PCInitiate", size=11, color="ink2", anchor="middle")
    s.line(px, 168, px, y0 - 6, color="purple", sw=2.2, marker="seta-purple")
    ox = centers[4][0] + w / 2
    s.rect(ox - 112, 108, 224, 58, rx=12, fill="panel", stroke="purple", sw=1.2, dash="5 4")
    s.text(ox, 132, "on-demand color 100", size=10.5, color="purple", weight="700", anchor="middle", mono=True)
    s.text(ox, 151, "o headend pede: ODN, delegado", size=11, color="ink2", anchor="middle")
    s.line(ox, 168, ox, y0 - 6, color="purple", sw=2.2, marker="seta-purple")

    # realimentacao: o proprio PCE fecha o laco
    yb = 440
    lx = centers[0][0] + w / 2
    s.path(f"M {lx} {y0 + h + 4} L {lx} {yb} L {px} {yb} L {px} {y0 + h + 8}", color="green", sw=2.2, dash="7 6", marker="seta-green")
    s.rect(px + 30, yb - 34, 470, 68, rx=12, fill="card", stroke="green", sw=1.4)
    s.text(px + 48, yb - 9, "a topologia ou o atraso mudam", size=12.5, color="green", weight="700")
    s.text(px + 48, yb + 12, "o SR-PCE recalcula sozinho os caminhos dinâmicos que controla", size=11.5, color="ink2")
    s.text(px + 48, yb + 28, "e envia PCUpdate; uma lista explícita fica como está", size=11.5, color="ink2")

    s.text(48, 548, "O laço fecha dentro do controlador: o caminho dinâmico acompanha a rede sem um novo pedido.",
           size=12, color="ink2")
    s.text(48, 568, "Quem escreve uma lista explícita, no PCE ou no roteador, continua responsável por ela.", size=12, color="ink2")
    s.save("diagram-laco-controle")


# ---------------------------------------------------------------- figura 3
def caminho_velho():
    s = SVG(1600, 640, "Lista explícita depois do corte BA-MG",
            "Três momentos do circuito CE para RJ. Antes do corte, a lista explícita 16300 16350 16400 segue CE, BA, MG, RJ em "
            "26 ms. Depois do corte do enlace BA-MG, a mesma lista continua entregando pacotes, mas BA devolve o tráfego a CE, que "
            "segue por SP e RJ até MG e volta a RJ: 76 ms. Com caminho dinâmico, o SR-PCE recalcula sozinho e envia a lista 16400, "
            "que segue CE, SP, RJ em 40 ms.")
    s.header("FIGURA 3 · CIRCUITO CE → RJ", "A lista explícita não cai: ela piora",
             "Node-SIDs são segmentos soltos: cada um segue o IGP do momento")
    panels = [
        ("1 · antes do corte", "{16300 16350 16400}", "26 ms", "green",
         [("ce", "ba"), ("ba", "mg"), ("mg", "rj")], False),
        ("2 · corte BA–MG, lista explícita", "{16300 16350 16400}", "76 ms", "red",
         [("ce", "ba"), ("ba", "ce"), ("ce", "sp"), ("sp", "rj"), ("rj", "mg"), ("mg", "rj")], True),
        ("3 · corte, caminho dinâmico", "{16400}", "40 ms", "amber",
         [("ce", "sp"), ("sp", "rj")], True),
    ]
    pw, gap, top = 480, 28, 112
    for i, (title, stack, ms, c, hops, cut) in enumerate(panels):
        x0 = 48 + i * (pw + gap)
        s.rect(x0, top, pw, 470, rx=18, fill="panel", stroke="panel_stroke", sw=1.3)
        s.text(x0 + 22, top + 34, title, size=15, color="ink", weight="700")
        s.text(x0 + 22, top + 56, stack, size=12.5, color=c, weight="700", mono=True)
        s.pill(x0 + pw - 58, top + 40, ms, color=c, size=13)
        P = {"ce": (x0 + 240, top + 130), "sp": (x0 + 100, top + 250), "ba": (x0 + 380, top + 250),
             "rj": (x0 + 240, top + 370), "mg": (x0 + 380, top + 370)}
        for a, b in (("ce", "sp"), ("sp", "rj"), ("ce", "ba"), ("ba", "mg"), ("mg", "rj")):
            (x1, y1), (x2, y2) = P[a], P[b]
            if cut and {a, b} == {"ba", "mg"}:
                s.line(x1, y1, x2, y2, color="rule", sw=4, dash="3 6")
                mx, my = (x1 + x2) / 2, (y1 + y2) / 2
                s.line(mx - 11, my - 11, mx + 11, my + 11, color="red", sw=3.5)
                s.line(mx - 11, my + 11, mx + 11, my - 11, color="red", sw=3.5)
            else:
                s.line(x1, y1, x2, y2, color="rule", sw=4)
        # hops com deslocamento lateral para ida e volta
        seen = {}
        for k, (a, b) in enumerate(hops):
            (x1, y1), (x2, y2) = P[a], P[b]
            key = frozenset((a, b))
            n = seen.get(key, 0)
            seen[key] = n + 1
            d = math.hypot(x2 - x1, y2 - y1)
            nx, ny = -(y2 - y1) / d, (x2 - x1) / d
            off = 13 if n == 0 else -13
            if len([h for h in hops if frozenset(h) == key]) == 1:
                off = 0
            r = 30
            sx, sy = x1 + (x2 - x1) * r / d + nx * off, y1 + (y2 - y1) * r / d + ny * off
            ex, ey = x2 - (x2 - x1) * (r + 4) / d + nx * off, y2 - (y2 - y1) * (r + 4) / d + ny * off
            s.line(sx, sy, ex, ey, color=c, sw=3.2, marker=f"seta-{c}")
            s.text((sx + ex) / 2 + nx * 16, (sy + ey) / 2 + ny * 16 + 4, str(k + 1), size=11, color=c, weight="700", anchor="middle")
        for k, (x, y) in P.items():
            s.add(f'<circle cx="{x}" cy="{y}" r="26" fill="{{card}}" stroke="{{panel_stroke}}" stroke-width="1.6"/>')
            s.text(x, y + 5, k.upper(), size=13, color="ink", weight="700", anchor="middle")
    s.text(48, 612, "Saídas reais do traceroute de univ-ce em validacao.md. Atrasos somados a partir dos valores anunciados, não medidos.",
           size=11.5, color="ink3")
    s.save("diagram-caminho-velho")


topologia()
laco()
caminho_velho()
print("ok")
