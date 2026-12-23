# 4. Optimització del rendiment: monitoratge i optimització

<!-- base: biblioteca -->

!!! abstract "Resultat d'aprenentatge"
    **RA5.** Optimitza el rendiment del sistema aplicant tècniques de monitoratge i realitzant adaptacions.

    A la pràctica: [Guia del laboratori · A4](../a4-rendiment.md).

## 4.1 Eines de monitoratge disponibles en el sistema gestor

**Monitorar** és mesurar de manera contínua per saber què és normal i detectar què no ho és. Sense una **línia base** (els valors d'un dia qualsevol), no se sap si 300 connexions són moltes.

| Tipus d'eina | PostgreSQL | MariaDB | Altres |
| --- | --- | --- | --- |
| Activitat actual | `pg_stat_activity`, `pg_locks` | `SHOW PROCESSLIST`, `INNODB_TRX` | `sys.dm_exec_requests` (SQL Server) |
| Estadístiques acumulades | `pg_stat_database`, `pg_stat_user_tables` | `SHOW GLOBAL STATUS`, `sys` | `V$SYSSTAT` (Oracle) |
| Consultes més costoses | `pg_stat_statements` | *Slow query log*, `performance_schema` | *Query Store* (SQL Server), AWR (Oracle) |
| Pla d'execució | `EXPLAIN`, `auto_explain` | `EXPLAIN`, `ANALYZE` | `EXPLAIN PLAN` |
| Tauler gràfic | pgAdmin | DBeaver | SSMS, *Enterprise Manager* |

I del **sistema**: `top`, `vmstat`, `iostat`, `ss`, `df`. Un motor pot anar lent perquè un altre procés ocupa el disc.

Les plataformes externes (**Zabbix**, **Prometheus** amb Grafana, serveis del núvol) recullen mètriques de tots els servidors, en guarden l'historial i avisen. L'eina del motor diu què passa **ara**; la plataforma,
des de quan.

### Mirar també costa

Registrar totes les consultes pot alentir el servidor i omplir el disc. Es mostreja, o es registra només el que passa d'un llindar.

## 4.2 Elements i paràmetres susceptibles de monitoratge

| Element | Mètrica | Senyal d'alarma |
| --- | --- | --- |
| **Disponibilitat** | Respon a una consulta simple? | No |
| **Connexions** | Actives, inactives, % del màxim | > 80 % |
| **Temps de resposta** | Mitjana i **percentil 95** | Puja respecte a la línia base |
| **Càrrega** | Transaccions per segon | Pic o caiguda sobtada |
| **Bloquejos** | Sessions que esperen, interbloquejos | Esperes de segons |
| **Transaccions llargues** | La més antiga oberta | Minuts |
| **Memòria cau** | % de lectures servides des de la RAM | Baixa de cop |
| **Disc** | Latència, cua, espai lliure | < 20 % lliure |
| **Creixement** | Mida per setmana | Canvi de tendència |
| **Replicació** | Endarreriment | Segons, si abans eren mil·lisegons |
| **Còpies** | Hores des de l'última correcta | Més d'un cicle |
| **Errors** | Per minut, connexions rebutjades | Pic: avaria o atac |

La mitjana enganya: si 90 consultes triguen 10 ms i 10 en triguen 4 s, la mitjana és de 409 ms i no descriu ningú. El **percentil 95** és el temps que només supera el 5 % dels casos: aquí, 4 s. Això sí que mostra el
problema.

Les quatre preguntes davant d'un servidor lent: **CPU, memòria, disc o espera** (bloquejos i xarxa)? Cadascuna té solucions diferents.

## 4.3 Optimització

### El mètode

1. Definir l'objectiu: «la cerca, en menys de 200 ms».
2. **Mesurar** i trobar la causa principal.
3. Canviar **una** cosa.
4. Tornar a mesurar amb les mateixes condicions.
5. Quedar-s'ho o desfer-ho, i documentar-ho.

### On hi ha més a guanyar

| Nivell | Guany típic | Exemple |
| --- | --- | --- |
| Consulta i aplicació | El més gran | 200 consultes en un bucle → una composició |
| Índexs | Molt gran | De llegir-ho tot a llegir unes pàgines |
| Esquema | Gran | Tipus, particions, desnormalitzar un total |
| Paràmetres del gestor | Mitjà | Memòria cau |
| Sistema operatiu | Petit | Intercanvi, muntatge |
| Maquinari | Depèn | Car, i sovint amaga el problema |

### Com treballa l'optimitzador

SQL diu **què**, no **com**. L'optimitzador genera plans, n'estima el **cost** amb les **estadístiques** i tria el més barat. Si les estadístiques són velles, tria malament.

| Operació | Què fa | Bona quan |
| --- | --- | --- |
| Lectura seqüencial | Tota la taula | Petita, o cal gran part de les files |
| Lectura per índex | Va a les files | Poques files |
| *Nested loop* | Per cada fila d'una, busca a l'altra | Poques files i índex |
| *Hash join* | Taula *hash* d'una i recorre l'altra | Moltes files, igualtat |
| *Merge join* | Recorre dues entrades ordenades | Ja ordenades |

<!-- prova: pg -->
```sql title="PostgreSQL"
EXPLAIN (COSTS OFF)
SELECT s.nom, COUNT(*) FROM prestecs p JOIN socis s ON s.id = p.soci_id GROUP BY s.nom;
```

El pla es llegeix de dins cap enfora: el més sagnat s'executa primer. Amb `EXPLAIN ANALYZE`, es compara `rows` estimat i real: si s'allunyen molt, falla l'estimació.

### Escriure consultes que es puguin optimitzar

| Lent | Millor | Per què |
| --- | --- | --- |
| `WHERE EXTRACT(YEAR FROM sortida) = 2026` | `WHERE sortida >= '2026-01-01' AND sortida < '2027-01-01'` | La funció amaga la columna a l'índex |
| `SELECT *` | Les columnes que calen | Menys dades; permet llegir només l'índex |
| `LIKE '%xarxa%'` | Cerca de text o trigrames | L'arbre no serveix |
| `OFFSET 100000` | `WHERE id > últim` | Compta i llença 100.000 files |
| `NOT IN (subconsulta)` | `NOT EXISTS` | Nuls i rendiment |

### Estructura

- **Tipus** justos i correctes.
- **Partició** de taules enormes: per rang (dates), llista o *hash*. El motor descarta les particions que no calen, i esborrar-ne una és immediat.
- **Desnormalitzar** un total o un resum, sabent que algú l'ha de mantenir al dia.
- **Arxivar** el que ja no es consulta.

### Recursos

| Recurs | Ajust |
| --- | --- |
| RAM | Memòria cau del motor, memòria per ordenar, límit de connexions |
| Disc | Dades i registre en discos separats, SSD, punts de control espaiats |
| CPU | Paral·lelisme, menys connexions actives |
| Connexions | Agrupador |

La memòria total ha de cabre a la RAM: *memòria cau + (connexions × memòria per connexió) + sistema*. Si no hi cap, l'intercanvi ho atura tot.

### Manteniment

Els motors amb **MVCC** conserven versions velles de les files. PostgreSQL les recull amb `VACUUM`; InnoDB, amb el procés de purga. Una transacció oberta durant hores n'impedeix la neteja, i la taula s'infla.

## 4.4 Eines i sentències per a la gestió d'índexs

Un **índex** és una estructura ordenada que porta dels valors a les files, com l'índex alfabètic d'un llibre.

### Avantatges i inconvenients

| A favor | En contra |
| --- | --- |
| Cerques i composicions ràpides | Ocupa disc i RAM |
| Evita ordenacions | Alenteix `INSERT`, `UPDATE` i `DELETE` |
| Garanteix unicitat | S'ha de mantenir |

### Tipus

| Tipus | Per a |
| --- | --- |
| **Arbre B** (per defecte) | `=`, `<`, `>`, `BETWEEN`, `ORDER BY`, `LIKE 'abc%'` |
| **Hash** | Només `=` |
| **GIN** (PostgreSQL) | Text, `JSONB`, llistes |
| **GiST**, R-tree | Geometria, rangs |
| **BRIN** (PostgreSQL) | Taules enormes en ordre natural, com registres per data |
| **FULLTEXT** (MariaDB) | Cerca de text |

| Segons l'organització | Significat |
| --- | --- |
| **Agrupat** (*clustered*) | La taula està desada en l'ordre de l'índex. A InnoDB, la clau primària |
| **No agrupat** | A part, i apunta a les files |
| **Compost** | Diverses columnes; compta l'ordre |
| **Únic** | No admet repetits |
| **Parcial** | Només unes files |
| **De cobertura** | Conté tot el que demana la consulta |

### Sentències

<!-- prova: pg ma -->
```sql
CREATE INDEX prestecs_soci ON prestecs (soci_id, sortida);
CREATE UNIQUE INDEX llibres_titol_any ON llibres (titol, any_pub);
```

=== "PostgreSQL"

    <!-- prova: pg -->
    ```sql
    CREATE INDEX prestecs_pendents ON prestecs (sortida) WHERE retorn IS NULL;   -- parcial
    CREATE INDEX socis_correu_min ON socis (lower(correu));                      -- expressió
    CREATE INDEX llibres_cat ON llibres (categoria) INCLUDE (titol);             -- cobertura
    REINDEX INDEX prestecs_soci;
    ANALYZE prestecs;
    DROP INDEX prestecs_soci;
    ```

=== "MariaDB"

    <!-- prova: ma -->
    ```sql
    SHOW INDEX FROM prestecs;
    ALTER TABLE llibres ALTER INDEX llibres_titol_any IGNORED;       -- prova què passaria sense
    ALTER TABLE llibres ALTER INDEX llibres_titol_any NOT IGNORED;
    ANALYZE TABLE prestecs;
    DROP INDEX llibres_titol_any ON llibres;
    ```

### Índexs i vistes

Una vista normal no té dades i no s'indexa: s'aprofiten els índexs de les taules. Sí que es poden indexar les **vistes materialitzades** (PostgreSQL, Oracle) i les **vistes indexades** (SQL Server).

<!-- prova: pg -->
```sql title="PostgreSQL"
CREATE MATERIALIZED VIEW prestecs_per_llibre AS
SELECT llibre_id, COUNT(*) AS vegades FROM prestecs GROUP BY llibre_id;
CREATE UNIQUE INDEX prestecs_per_llibre_pk ON prestecs_per_llibre (llibre_id);
REFRESH MATERIALIZED VIEW prestecs_per_llibre;
SELECT * FROM prestecs_per_llibre ORDER BY vegades DESC, llibre_id LIMIT 2;
```

<!-- sortida -->
```text title="Resultat"
 llibre_id | vegades
-----------+---------
         2 |       3
         1 |       1
(2 rows)
```

### Què indexar

Claus foranes (PostgreSQL no ho fa sol; InnoDB, sí), columnes de `WHERE` i `JOIN` freqüents que triïn **poques** files (alta **selectivitat**), i columnes d'ordenació. Després, esborrar els que ningú fa servir i els
redundants: `(a)` sobra si hi ha `(a, b)`.

## 4.5 Eines per a la creació d'alertes de rendiment

Una **alerta** avisa quan una mètrica passa d'un **llindar** durant un **temps**.

| Part | Exemple |
| --- | --- |
| Mètrica | Connexions actives / màxim |
| Condició | > 80 % |
| Durada | 5 minuts seguits, per ignorar pics |
| Gravetat | Avís; crítica a partir del 95 % |
| Destinatari i canal | Guàrdia, per missatge |
| **Acció** | Enllaç al procediment |
| Recuperació | < 70 %: es tanca sola |

La diferència entre 80 i 70 és la **histèresi**: evita que salti i es tanqui cada minut.

| Eina | Com |
| --- | --- |
| **Zabbix** | Agent amb connectors per a bases de dades, *triggers* i accions |
| **Prometheus + Alertmanager** | Un *exporter* per motor i regles |
| **SQL Server Agent** | Alertes pròpies del motor |
| Núvol | CloudWatch, Azure Monitor |
| Mínima | Un guió planificat que avisa si una consulta passa d'un valor |

Tres maneres de definir un llindar: fix (disc al 80 %), respecte a la línia base (el doble del normal) o per tendència («el disc s'omplirà en quatre dies»).

### Bones alertes

- Cada alerta demana **una acció**. Si no, és un gràfic.
- Poques. La **fatiga d'alertes** fa que s'ignorin totes.
- També per **absència**: la còpia no s'ha fet, l'agent no respon.
- Es **proven**, provocant la condició.
- El compte que mira no ha de poder modificar res.

## Complements

### El sistema operatiu

| Ajust | Efecte |
| --- | --- |
| **Intercanvi** (`vm.swappiness` baix) | La memòria cau del motor es queda a la RAM |
| **Sobreassignació** (`vm.overcommit_memory`) | Evita que el nucli mati el motor quan falta memòria |
| **Pàgines enormes** (*huge pages*) | Menys feina per a la CPU amb molta memòria |
| **Límits** de fitxers i processos | Moltes taules i connexions |
| **Sistema de fitxers** | ext4 o XFS; sense data d'accés (`noatime`) |
| **Planificador de disc** | Un de senzill (`none`, `mq-deadline`) en SSD |
| Windows | Pla d'energia d'alt rendiment, excloure les dades de l'antivirus, mida d'assignació de 64 KB |

Es documenten i es mesuren com qualsevol altre canvi. Desactivar l'escriptura segura al disc (`fsync = off`) accelera i **pot destruir la base** en un tall: mai amb dades que importin.

### Rendiment i seguretat

Una consulta cara a l'abast de tothom és una porta a la **denegació de servei**. Límits de temps i de files, paginació i un màxim de connexions per compte protegeixen del mal ús i dels atacs.

## Preguntes de repàs

??? question "Per què la mitjana del temps de resposta pot enganyar?"
    Perquè amaga els casos dolents entre molts de bons. El percentil 95 els mostra.

??? question "Tens `(cognom, nom)` indexat. Serveix per buscar per `nom`?"
    No: l'índex està ordenat primer per cognom.

??? question "Quan és millor llegir la taula sencera?"
    Quan és petita o quan la consulta necessita una part gran de les files.

??? question "Què és la línia base?"
    Els valors normals del sistema, mesurats abans que hi hagi problemes, per poder comparar.

??? question "Què li falta a l'alerta «CPU al 90 %»?"
    Durada, destinatari i què s'ha de fer. Pot ser un pic normal.
