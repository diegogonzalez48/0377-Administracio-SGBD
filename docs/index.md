# 0377 · Administració de sistemes gestors de bases de dades

Apunts de teoria del mòdul **0377 (MP10) Administració de sistemes gestors de bases de dades** del CFGS **Administració de Sistemes Informàtics en Xarxa
(ASIX)**, perfil professional en ciberseguretat, 1r curs. Curs 2026-27.

!!! info "Què és aquest mòdul"
    A 0372 has fet servir una base de dades que ja estava engegada. A 0377 ets qui l'engega: **instal·les** el servidor, l'obres només a qui cal, decideixes
    **qui pot veure què**, el fas anar de pressa, n'**automatitzes** les tasques i el prepares perquè un node pugui caure. Els apunts s'organitzen per
    resultats d'aprenentatge (RA), sense unitats formatives.

| Camp | Valor |
| --- | --- |
| Durada | 33 h al centre (2 h/setmana, setmanes 15–31) + 33 h d'estada a l'empresa |
| Entorn | Màquina virtual `bd01` amb Ubuntu 26.04 LTS, PostgreSQL 18 (principal) i MariaDB 11.8 LTS (comparació) |
| Abans has de saber | Crear taules i fer consultes ([0372](https://diegogonzalez48.github.io/0372-Gestio-bases-dades/), A1–A4) |
| Referència | RD 1629/2009 (títol ASIX), RD 500/2024 i currículum de Catalunya, perfil de ciberseguretat (promocions 2024-2026 i posteriors) |

!!! note "Calendari provisional"
    Les setmanes són una proposta i poden canviar segons l'horari i el calendari de l'estada.

## Resultats d'aprenentatge

| RA | Enunciat | Activitat | Pes |
| --- | --- | --- | --- |
| RA1 | Implanta sistemes gestors de bases de dades analitzant les característiques i ajustant-se als requeriments del sistema. | A1 | 18 % |
| RA2 | Configura el sistema gestor de bases de dades interpretant-ne les especificacions tècniques i els requisits d'explotació. | A2 | 12 % |
| RA3 | Implanta mètodes de control d'accés utilitzant assistents, eines gràfiques i comandes del llenguatge del sistema gestor. | A3 | 18 % |
| RA4 | Automatitza tasques d'administració del gestor descrivint-les i utilitzant guions de sentències. | A5 | 18 % |
| RA5 | Optimitza el rendiment del sistema aplicant tècniques de monitoratge i realitzant adaptacions. | A4 | 18 % |
| RA6 | Aplica criteris de disponibilitat analitzant-los i ajustant la configuració del sistema gestor. | A6 | 16 % |

## Activitats i calendari

| Setmanes | Activitat | RA | Hores |
| --- | --- | --- | --- |
| 15–17 | [A1 · Instal·lació de l'SGBD](a1-installacio.md) | RA1 | 6 |
| 18–19 | [A2 · Configuració i connexions segures](a2-configuracio.md) | RA2 | 4 |
| 20–22 | [A3 · Control d'accés](a3-control-acces.md) (Pe1) | RA3 | 6 |
| 23–25 | [A4 · Rendiment i alertes](a4-rendiment.md) | RA5 | 6 |
| 26–28 | [A5 · Automatització i disparadors](a5-automatitzacio.md) | RA4 | 6 |
| 29–31 | [A6 · Bases distribuïdes i replicació](a6-distribuides.md) (Pe2) | RA6 | 5 |

L'A4 treballa el RA5 i l'A5, el RA4: els guions necessiten l'A8 de 0372, que es fa a les setmanes 26 i 27.

## Com s'avalua

Cada RA es qualifica de 0 a 10 i se supera amb un 5. Amb tots els RA superats:

**QMP = 0,9 · (0,18 · RA1 + 0,12 · RA2 + 0,18 · RA3 + 0,18 · RA4 + 0,18 · RA5 + 0,16 · RA6) + 0,1 · Estada**

| Instrument | Què és | Quan |
| --- | --- | --- |
| **Pt1–Pt6** · Pràctiques amb informe tècnic i registre de canvis | 55 % de cada RA | A cada activitat |
| **Pe1–Pe2** · Proves individuals teoricopràctiques | 25 % del RA | Setmanes 22 i 31 |
| **Q1–Q6** · Qüestionaris a Moodle | 10 % del RA | Al final de cada activitat |
| **G** · Graella d'observació | 10 % | A totes les sessions |

Una configuració sense la prova que demostra que funciona no es dona per feta.

## Com fer servir aquests apunts

- **[Teoria del currículum](teoria/index.md)**: els continguts oficials del mòdul, amb els mateixos títols i la mateixa numeració, explicats de manera
  general. És la referència per estudiar i preparar les proves.
- **Guia del laboratori** (les pàgines A1–A6): com es fa amb el servidor de l'aula, activitat per activitat.

Cada pàgina de la guia té les pràctiques que es lliuren, l'explicació amb ordres reals, la comprovació, preguntes d'autoavaluació i els criteris
d'avaluació. Els criteris marcats amb un asterisc (*) estan contextualitzats o afegits a la programació.

!!! tip "Convencions"
    - A la guia, l'empresa fictícia `empresa.lab`; a la teoria, una biblioteca. Totes les persones i les dades són inventades.
    - `$` és el terminal; `empresa=#`, `psql`; `MariaDB [empresa]>`, el client de MariaDB.
    - `********` vol dir «una contrasenya teva», llarga i diferent a cada compte. No l'escriguis tal com surt.
    - Els resultats mostrats són de PostgreSQL 18, si no es diu el contrari.
    - L'ús d'IA generativa es permet per entendre ordres i errors, però s'ha de declarar a l'informe i cal provar cada ordre. No hi enganxis mai
      dades personals ni contrasenyes.

!!! note "Llicència i autoria"
    Material docent de Diego González (curs 2026-27), amb llicència [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.ca). Les marques són dels seus propietaris. Els textos oficials del currículum (resultats d'aprenentatge, criteris i títols dels continguts) són de la Generalitat de Catalunya.
