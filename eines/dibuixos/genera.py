"""Genera els dibuixos del web.

    python3 eines/dibuixos/genera.py    ->  docs/assets/images/*.svg

Els SVG es desen al repositori: el web no carrega cap script ni cap CDN.
Per canviar un dibuix, edita aquest fitxer i torna'l a executar; no retoquis
els SVG a mà. L'estil (estil.py) és el mateix a tots els mòduls.
"""
from estil import *


def servidor():
    d = Dibuix("servidor-per-dins", 470, "Un servidor de bases de dades per dins",
        "Cada connexió té un procés. Tots comparteixen la memòria. En confirmar, el canvi s'escriu primer al registre i respon; més tard, el punt de control porta les pàgines als fitxers de dades.")
    for i in range(3): d.pc(74, 112 + i * 62, BLAU); d.linia([(104, 112 + i * 62), (176, 112 + i * 62)], BLAU, 2.6, doble=True); d.caixa(180, 92 + i * 62, 122, 40, BLAU_C, BLAU, 7, 1.6); d.text(241, 117 + i * 62, f"procés {i+1}", 14, BLAU, pes=700); d.linia([(304, 112 + i * 62), (348, 112 + i * 62)], BLAU, 2.6, doble=True)
    d.zona(352, 76, 420, 180, "Memòria compartida", "t"); d.bloc(458, 176, 180, 110, "Pàgines", "files que es", "fan servir ara", c="t", ple=True); d.bloc(672, 176, 170, 110, "Registre", "canvis pendents", "d'escriure", c="v", ple=True)
    d.disc(458, 346, 120, 64, "o"); d.text(458, 394, "Dades i índexs", 15, pes=700); d.disc(672, 346, 120, 64, "v"); d.text(672, 394, "Registre (WAL)", 15, pes=700)
    d.linia([(672, 234), (672, 308)], VERMELL, 3.4, fletxa=True); d.numero(652, 284, 1, VERMELL); d.text(690, 280, "en confirmar", 13, VERMELL, "start", 600); d.linia([(458, 234), (458, 308)], TARONJA, 3, "6 4", True); d.numero(438, 284, 2, TARONJA); d.text(476, 280, "més tard", 13, TARONJA, "start", 600)
    d.caixa(28, 300, 300, 96, GRIS_C, VORA, 8); d.text(44, 326, "Si se'n va el corrent després de l'1", 14, anc="start", pes=700); d.text(44, 348, "i abans del 2, en arrencar es refà", 14, anc="start"); d.text(44, 370, "el canvi des del registre.", 14, anc="start")
    d.nota(412, "Cada connexió costa memòria encara que no faci res: amb moltes, es posa un agrupador al davant.")
    return d


def rols():
    d = Dibuix("rols", 410, "Els permisos es donen a la feina, no a la persona",
        "La Berta i en Hugo tenen el rol taulell, que llegeix socis i crea préstecs. La Ivet té el rol gestio, que inclou taulell i a més modifica llibres.")
    for y, n in ((104, "berta"), (182, "hugo"), (272, "ivet")): d.persona(70, y, BLAU); d.text(70, y + 36, n, 14, pes=700, mono=True)
    d.bloc(330, 142, 190, 78, "taulell", "rol, sense contrasenya", c="l", mono=True); d.bloc(330, 272, 190, 78, "gestio", "rol, sense contrasenya", c="o", mono=True)
    d.linia([(98, 104), (232, 132)], BLAU, 2.6, fletxa=True); d.linia([(98, 182), (232, 154)], BLAU, 2.6, fletxa=True); d.linia([(98, 272), (232, 272)], BLAU, 2.6, fletxa=True); d.linia([(330, 232), (330, 184)], TARONJA, 3, fletxa=True); d.text(342, 213, "inclou taulell", 13, TARONJA, "start", 600)
    for y, t, s, c in ((104, "SELECT soci", "llegir socis", "l"), (172, "INSERT prestec", "crear préstecs", "l"), (272, "UPDATE llibre", "modificar llibres", "o")): d.caixa(540, y - 27, 232, 54, C[c][1], C[c][0], 8, 1.6); d.text(656, y - 4, t, 14, C[c][0], pes=700, mono=True); d.text(656, y + 16, s, 13); d.linia([(428, 272 if y > 200 else 142), (536, y)], C[c][0], 2.6, fletxa=True)
    d.nota(328, "En Hugo passa a gestió: GRANT gestio TO hugo. No s'ha de repassar cap taula.", "Plega la Berta: s'elimina el compte i els permisos del rol no canvien. Abans, mira si és propietària d'objectes.")
    return d


def millorar():
    d = Dibuix("on-guanyar", 440, "Per on es comença quan va lenta",
        "El mètode és mesurar, trobar la consulta que més pesa, veure'n el pla, canviar una sola cosa i tornar a mesurar. El guany més gran acostuma a ser a la consulta i als índexs, i el més petit al sistema operatiu.")
    xs = d.cadena(100, (("b", "Mesurar", "què tarda?"), ("b", "Trobar", "la que més pesa"), ("l", "Mirar el pla", "EXPLAIN"), ("o", "Canviar", "una sola cosa"), ("t", "Mesurar", "ha millorat?")), 62, 28, 772, 24)
    d.linia([(xs[4], 133), (xs[4], 156), (xs[1], 156), (xs[1], 135)], SUAU, 2.4, "6 4", True); d.text(400, 174, "si no n'hi ha prou, una altra volta", 13, SUAU)
    d.text(28, 206, "On hi sol haver més a guanyar", 15, TEAL, "start", 700)
    for i, (t, w, s, c) in enumerate((("Consulta i aplicació", 430, "200 consultes en un bucle → una composició", "t"), ("Índexs", 370, "de llegir-ho tot a llegir unes pàgines", "t"), ("Esquema", 270, "tipus, particions", "b"), ("Paràmetres", 170, "memòria cau", "l"), ("Sistema operatiu", 80, "intercanvi, muntatge", "g"))):
        y = 218 + i * 32; d.text(28, y + 18, t, 14, anc="start", pes=600); d.caixa(186, y, w, 24, C[c][1], C[c][0], 4, 1.6)
        d.text(198 if w > 300 else 196 + w, y + 17, s, 13, TINTA if w > 300 else SUAU, "start")
    d.nota(386, "Les barres són una orientació, no una mesura. Comprar maquinari sovint només amaga el problema.")
    return d


def dues_fases():
    d = Dibuix("dues-fases", 440, "Confirmar a dos llocs alhora",
        "El coordinador demana als nodes que es preparin. Quan tots dos responen que sí, els ordena confirmar. Si el coordinador cau entre les dues fases, els nodes queden esperant amb els bloquejos posats.")
    for x, n, c in ((130, "Node Girona", TARONJA), (400, "Coordinador", TEAL), (670, "Node Lleida", TARONJA)): d.servidor(x, 92, c); d.text(x, 136, n, 15, pes=700); d.linia([(x, 146), (x, 352)], VORA, 2, "5 5")
    d.caixa(28, 156, 744, 84, BLAU_C, BLAU, 8, 1.4); d.caixa(28, 262, 744, 84, TEAL_C, TEAL, 8, 1.4)
    for y, a, b, c, f in ((180, "prepara't", "preparat", BLAU, "Fase 1"), (286, "confirma", "fet", TEAL, "Fase 2")):
        d.text(42, y - 4, f, 14, c, "start", 700)
        for x in (130, 670):
            s = 1 if x < 400 else -1; d.linia([(398 if x < 400 else 402, y), (x + 4 * s, y)], c, 2.8, fletxa=True); d.etiqueta((x + 400) / 2, y - 1, a, c, FONS, 14); d.linia([(x + 4 * s, y + 38), (400 - 4 * s, y + 38)], TARONJA, 2.8, fletxa=True); d.etiqueta((x + 400) / 2, y + 37, b, TARONJA, FONS, 14)
    d.text(400, 256, "Si el coordinador cau aquí, els nodes esperen amb els bloquejos posats", 13, VERMELL, pes=700)
    d.nota(362, "Un sol «no» a la fase 1 i tothom desfà. Després de dir «preparat», un node ja no pot canviar d'opinió.", "Una transacció preparada que ningú no tanca s'ha de buscar i resoldre a mà.")
    return d


def replica():
    d = Dibuix("replicacio", 450, "Un escriu, els altres copien",
        "El primari rep les escriptures i envia el registre a dues rèpliques, que serveixen lectures amb un petit retard. Si el primari cau, s'aïlla, s'ascendeix una rèplica i es redirigeixen les aplicacions.")
    d.pc(80, 150, BLAU); d.text(80, 194, "Aplicació", 15, pes=700); d.servidor(330, 150, TEAL); d.text(330, 194, "Primari", 15, TEAL, pes=700); d.text(330, 213, "escriu i llegeix", 13, SUAU)
    d.linia([(114, 150), (296, 150)], TEAL, 3.2, fletxa=True); d.text(205, 138, "escriptures", 13, TEAL, pes=600)
    for y, n in ((100, "Rèplica 1"), (214, "Rèplica 2")): d.servidor(610, y, LILA); d.text(646, y - 2, n, 15, LILA, "start", 700); d.text(646, y + 17, "només lectura", 13, SUAU, "start"); d.linia([(366, 150 + (y - 150) * .25), (576, y)], LILA, 3, "7 4", True)
    d.text(470, 102, "registre (WAL)", 13, LILA, pes=600); d.linia([(80, 202), (80, 252), (610, 252), (610, 244)], BLAU, 2.6, fletxa=True); d.text(344, 244, "informes i consultes pesades", 13, BLAU, pes=600)
    d.text(28, 286, "Quan cau el primari", 15, VERMELL, "start", 700); d.cadena(324, (("v", "1 · Detectar", "és ell o la xarxa?"), ("v", "2 · Aïllar", "que no torni"), ("t", "3 · Ascendir", "la més avançada"), ("b", "4 · Redirigir", "aplicacions"), ("g", "5 · Refer", "el vell, de rèplica")), 54, 28, 772, 20)
    d.nota(364, "Sense el pas 2 hi pot haver dos primaris escrivint alhora. Una lectura feta a la rèplica pot arribar tard:", "el que s'acaba de desar es llegeix del primari. I una rèplica no és una còpia: també repeteix el DELETE.")
    return d


desa(servidor, rols, millorar, dues_fases, replica)
