# 0377 · Administració de sistemes gestors de bases de dades (ASIX1)

**🌐 Web dels apunts: <https://diegogonzalez48.github.io/0377-Administracio-SGBD/>**

Apunts de teoria del mòdul **0377 (MP10) Administració de sistemes gestors de bases de dades** del CFGS ASIX, perfil professional en ciberseguretat, 1r curs,
organitzats per resultats d'aprenentatge (RA1–RA6) i activitats (A1–A6), amb PostgreSQL 18 i MariaDB 11.8 LTS sobre Ubuntu 26.04.

Els apunts tenen dues parts: la [Teoria del currículum](docs/teoria/index.md), amb els títols oficials dels cinc blocs de continguts, i la guia del laboratori:

| Activitat | Tema | RA |
| --- | --- | --- |
| [Laboratori i normes](docs/laboratori.md) | Servidor `bd01`, registre de canvis i normes | — |
| [A1](docs/a1-installacio.md) | Instal·lació de l'SGBD | RA1 |
| [A2](docs/a2-configuracio.md) | Configuració i connexions segures | RA2 |
| [A3](docs/a3-control-acces.md) | Control d'accés | RA3 |
| [A4](docs/a4-rendiment.md) | Rendiment i alertes | RA5 |
| [A5](docs/a5-automatitzacio.md) | Automatització i disparadors | RA4 |
| [A6](docs/a6-distribuides.md) | Bases distribuïdes i replicació | RA6 |
| [Annex](docs/annex-historic.md) | De l'antic MP10 a 2026-27 | — |

## Web

El web es genera amb [Zensical](https://zensical.org/) (successor de Material for MkDocs, que llegeix el mateix
`mkdocs.yml`) i es publica a GitHub Pages automàticament amb cada `push` a `main`.

Per activar-ho la primera vegada: **Settings → Pages → Build and deployment → Source: GitHub Actions**.

## Treballar en local

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install --require-hashes -r requirements.txt
zensical serve          # http://127.0.0.1:8000
```

Les pàgines són fitxers Markdown a `docs/`; el menú es defineix a `mkdocs.yml`.

## Provar el SQL dels apunts

Un comentari abans de cada bloc (`<!-- prova: pg ma -->`) diu en quins motors ha de funcionar o amb quin error ha de fallar. Amb el laboratori de
[SQL-Segur](https://github.com/diegogonzalez48/SQL-Segur) clonat al costat i els clients `psql` i `mariadb` instal·lats:

```bash
python3 eines/prova.py ../SQL-Segur/exemples/base            # comprova
python3 eines/prova.py --escriu ../SQL-Segur/exemples/base   # i torna a escriure els resultats mostrats
```

Crea i esborra una base que es diu `prova` a cada motor, i els rols que cada pàgina declara a `<!-- rols: … -->`: **no el passis en un servidor que tingui rols amb aquests noms**. Les ordres de connexió es canvien amb les variables `PG` i `MA`.

Les ordres del sistema, el TLS, les alertes, el temporitzador i la replicació (A1, A2, A4–A6) no entren en aquesta prova automàtica: s'han de provar al laboratori.

## Manteniment

El web és estàtic: el risc és a la cadena de construcció (Python, Zensical i les actions), no al servidor.
Aquest repositori comparteix la plantilla de manteniment amb MP07, MP08, MP14, C037, C038, 0374, 0371, 0372 i 0378.

| Component | Versió fixada | Fi de suport |
| --- | --- | --- |
| PostgreSQL (contingut) | 18 | 14/11/2030 |
| MariaDB (contingut) | 11.8 LTS | 4/6/2028 |
| Zensical (generador) | 0.1.8 (beta, MIT) | sense data; manté `mkdocs.yml` |
| Python (CI) | 3.14 | 31/10/2030 |
| Runner de GitHub Actions | `ubuntu-26.04` | 29/05/2031 |
| Actions (checkout, setup-python, pages) | fixades per SHA | Node 24: 30/04/2028 |

**Automàtic**

- Dependabot obre cada dilluns una PR agrupada si hi ha versions noves (amb 7 dies d'espera).
- El workflow *Auditoria de seguretat* passa `pip-audit` (PyPI i OSV) a cada *push*, PR i l'1 de cada mes, i revisa els enllaços externs.
- El workflow *SQL dels apunts* executa el codi de les pàgines a PostgreSQL 18 i MariaDB 11.8, a cada canvi i l'1 de cada mes.
- Cal tenir actives les alertes de Dependabot i el *secret scanning* amb *push protection* a *Settings → Advanced Security*.

**Revisions manuals**: cada setembre, fusionar les PR pendents i revisar aquesta taula; abans de l'octubre de
2030, passar a Python 3.15; abans del maig de 2031, canviar el runner a la següent LTS d'Ubuntu.

### Actualitzar les dependències a mà

```bash
pip install pip-tools
pip-compile --generate-hashes --strip-extras --allow-unsafe -o requirements.txt requirements.in
pip-compile --generate-hashes --strip-extras --allow-unsafe -o .github/audit/requirements.txt .github/audit/requirements.in
```

Els dibuixos són a `docs/assets/images/` i es generen amb `python3 eines/dibuixos/genera.py` (només biblioteca estàndard). No es retoquen a mà.

Contingut: [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.ca). Els textos oficials del currículum són de la Generalitat de Catalunya.
