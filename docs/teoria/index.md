# Teoria del currículum

Aquesta secció desenvolupa els **continguts oficials** del mòdul 0377 *Administració de sistemes gestors de bases de dades* (currículum del CFGS ASIX, perfil
professional en ciberseguretat). Hi trobaràs els mateixos títols i la mateixa numeració que el currículum, explicats de manera general.

- **Teoria del currículum** (aquesta secció): conceptes, arquitectura i SQL d'administració, amb les diferències entre els SGBD més habituals. Serveix per
  estudiar i per preparar les proves.
- **Guia del laboratori** (secció següent del menú): com es fa tot això al servidor de l'aula, activitat per activitat.

Cada pàgina indica el resultat d'aprenentatge (RA) que treballa. Al final hi ha un apartat de **complements** per als criteris d'avaluació que no surten a la
llista de continguts; un **aprofundiment** amb proves i mesures reals; **exercicis resolts**, i unes preguntes per repassar.

| Bloc de continguts | Resultat d'aprenentatge | Guia del laboratori |
| --- | --- | --- |
| [1. Instal·lació i configuració d'un SGBD](1-installacio.md) | RA1 i RA2 | [A1](../a1-installacio.md), [A2](../a2-configuracio.md) |
| [2. Accés a la informació](2-acces.md) | RA3 | [A3](../a3-control-acces.md) |
| [3. Automatització de tasques: construcció de guions d'administració](3-automatitzacio.md) | RA4 | [A5](../a5-automatitzacio.md) |
| [4. Optimització del rendiment: monitoratge i optimització](4-optimitzacio.md) | RA5 | [A4](../a4-rendiment.md) |
| [5. Aplicació de criteris de disponibilitat a bases de dades distribuïdes i replicades](5-distribuides.md) | RA6 | [A6](../a6-distribuides.md) |

El currículum té cinc blocs per a sis RA: el primer bloc cobreix la instal·lació (RA1) i la configuració (RA2).

## La base dels exemples

Els exemples fan servir la mateixa **biblioteca** inventada de la teoria de 0372:
[`exemples/biblioteca.sql`](https://github.com/diegogonzalez48/0377-Administracio-SGBD/blob/main/exemples/biblioteca.sql).

| Taula | Files | Columnes |
| --- | --- | --- |
| `autors` | 4 | `id`, `nom`, `pais` |
| `llibres` | 7 | `id`, `titol`, `categoria`, `any_pub`, `preu` |
| `autories` | 8 | `llibre_id`, `autor_id` |
| `socis` | 4 | `id`, `nom`, `correu`, `alta`, `porta_id` |
| `prestecs` | 6 | `id`, `llibre_id`, `soci_id`, `sortida`, `retorn` |

## Convencions

- Els blocs sense motor al títol són **SQL estàndard** o funcionen igual a PostgreSQL i a MariaDB. Quan canvien, s'indica.
- `********` vol dir «una contrasenya teva».
- El currículum diu *mestre* i *esclau*; la documentació actual, **primari** i **rèplica**. Aquí es fan servir tots dos.
