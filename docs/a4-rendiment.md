# A4 · Rendiment i alertes

<!-- base: empresa -->

> **RA5.** Optimitza el rendiment del sistema aplicant tècniques de monitoratge i realitzant adaptacions.

!!! tip "Teoria general"
    Aquesta pàgina explica com es treballa al laboratori. La teoria completa, amb els títols del currículum, és a
    [4. Optimització del rendiment](teoria/4-optimitzacio.md).

!!! abstract "A4 · Rendiment i alertes (6 h, setmanes 23–25)"
    - **Pt4** Diagnòstic d'un servidor lent, amb mesures d'abans i de després, i una alerta que salta quan toca.
    - **Q4** Qüestionari de rendiment. La prova **Pe2** (setmana 31) també avalua el RA5.

«L'aplicació va lenta.» No toquis res encara: **mesura → una causa → un canvi → torna a mesurar**.

## 1. Preparar dades de volum

Amb 12 files tot va de pressa. Omple una taula amb 200.000:

<!-- prova: pg -->
```sql title="PostgreSQL"
CREATE TABLE accessos_grans (
    id        INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    usuari    TEXT      NOT NULL,
    ip        TEXT      NOT NULL,
    moment    TIMESTAMP NOT NULL,
    resultat  TEXT      NOT NULL
);
INSERT INTO accessos_grans (usuari, ip, moment, resultat)
SELECT 'u' || (g % 400), '10.0.' || (g % 50) || '.' || (g % 250),
       TIMESTAMP '2026-01-01' + g * INTERVAL '2 min',
       CASE WHEN g % 20 = 0 THEN 'error' ELSE 'ok' END
FROM generate_series(1, 200000) AS g;
ANALYZE accessos_grans;
```

## 2. Trobar la consulta culpable

`pg_stat_statements` suma el temps de cada consulta. Cal carregar-la en arrencar:

```ini title="/etc/postgresql/18/main/conf.d/20-rendiment.conf (cal reiniciar)"
shared_preload_libraries = 'pg_stat_statements'
log_min_duration_statement = '250ms'
```

```sql title="A la base que vols mirar"
CREATE EXTENSION pg_stat_statements;
SELECT calls, round(mean_exec_time::numeric, 2) AS ms_mitjana, rows, left(query, 60) AS consulta
FROM pg_stat_statements
ORDER BY total_exec_time DESC
LIMIT 3;
```

```text title="Exemple de resultat"
 calls | ms_mitjana | rows |                      consulta
-------+------------+------+-----------------------------------------------------
     2 |      10.27 |    2 | SELECT COUNT(*) FROM accessos_grans WHERE usuari=$1
```

Ordena pel temps **total**, no per la mitjana: una consulta de 10 ms que es crida mil vegades per minut pesa més que un informe de 5 s al dia.

| Pregunta | PostgreSQL | MariaDB |
| --- | --- | --- |
| Quines gasten més? | `pg_stat_statements` | Registre de consultes lentes i `mariadb-dumpslow` |
| Què passa ara mateix? | `pg_stat_activity` | `SHOW FULL PROCESSLIST` |
| Qui bloqueja qui? | `pg_blocking_pids(pid)` | `SELECT * FROM information_schema.INNODB_TRX;` |
| Quines taules es llegeixen senceres? | `pg_stat_user_tables` (`seq_scan`) | `sys.schema_tables_with_full_table_scans` |
| Eina gràfica | Tauler de pgAdmin | DBeaver, *Session Manager* |

```ini title="MariaDB: /etc/mysql/mariadb.conf.d/90-empresa.cnf"
[mariadbd]
slow_query_log = ON
long_query_time = 0.25
```

## 3. Llegir el pla

<!-- prova: pg -->
```sql title="Abans"
EXPLAIN (COSTS OFF)
SELECT * FROM accessos_grans WHERE usuari = 'u17' AND moment >= '2026-09-01';
```

<!-- sortida -->
```text title="Resultat: llegeix la taula sencera"
                                                 QUERY PLAN
-------------------------------------------------------------------------------------------------------------
 Gather
   Workers Planned: 1
   ->  Parallel Seq Scan on accessos_grans
         Filter: ((moment >= '2026-09-01 00:00:00'::timestamp without time zone) AND (usuari = 'u17'::text))
(4 rows)
```

`EXPLAIN` calcula; `EXPLAIN ANALYZE` **executa** la consulta i dona temps reals. Amb un `UPDATE`, dins d'un `BEGIN … ROLLBACK`.

## 4. Posar l'índex

<!-- prova: pg -->
```sql
CREATE INDEX accessos_grans_usuari_moment ON accessos_grans (usuari, moment);
EXPLAIN (COSTS OFF)
SELECT * FROM accessos_grans WHERE usuari = 'u17' AND moment >= '2026-09-01';
```

<!-- sortida -->
```text title="Després"
                                                   QUERY PLAN
-----------------------------------------------------------------------------------------------------------------
 Bitmap Heap Scan on accessos_grans
   Recheck Cond: ((usuari = 'u17'::text) AND (moment >= '2026-09-01 00:00:00'::timestamp without time zone))
   ->  Bitmap Index Scan on accessos_grans_usuari_moment
         Index Cond: ((usuari = 'u17'::text) AND (moment >= '2026-09-01 00:00:00'::timestamp without time zone))
(4 rows)
```

L'ordre de les columnes importa: primer la que es compara amb `=`, després la del rang. Aquest índex també serveix per buscar per `usuari` sol, però no per
`moment` sol.

En una taula en ús, `CREATE INDEX CONCURRENTLY` no atura les escriptures. No pot anar dins d'una transacció.

=== "Índex parcial"

    <!-- prova: pg -->
    ```sql
    CREATE INDEX accessos_grans_errors ON accessos_grans (moment) WHERE resultat = 'error';
    SELECT pg_size_pretty(pg_relation_size('accessos_grans_errors')) AS parcial,
           pg_size_pretty(pg_relation_size('accessos_grans_usuari_moment')) AS complet;
    ```

    Només indexa el 5 % de les files: ocupa molt menys i s'actualitza menys.

=== "Sobre una expressió"

    <!-- prova: pg -->
    ```sql
    CREATE INDEX empleats_nom_minuscules ON empleats (lower(nom));
    ```

    `WHERE lower(nom) = '…'` no pot fer servir un índex normal sobre `nom`.

=== "Sobre una vista materialitzada"

    <!-- prova: pg -->
    ```sql
    CREATE MATERIALIZED VIEW resum_diari AS
    SELECT moment::date AS dia, COUNT(*) AS total, COUNT(*) FILTER (WHERE resultat = 'error') AS errors
    FROM accessos_grans
    GROUP BY moment::date;
    CREATE UNIQUE INDEX resum_diari_dia ON resum_diari (dia);
    REFRESH MATERIALIZED VIEW CONCURRENTLY resum_diari;
    ```

    Una vista normal no desa dades i **no es pot indexar**: s'indexen les taules de sota. La materialitzada sí, però només està al dia fins a l'últim
    `REFRESH`. MariaDB no en té: es fa amb una taula i una tasca programada.

### Quan no

| Situació | Per què |
| --- | --- |
| Taula petita | Llegir-la sencera és més ràpid |
| Columna amb pocs valors diferents (`resultat`) | Tria massa files; potser un de parcial |
| Taula on s'escriu molt i es llegeix poc | Cada índex s'actualitza a cada `INSERT` |
| `LIKE '%text'` | L'arbre es recorre des del principi del valor |

Els índexs que ningú fa servir també es busquen: `SELECT indexrelname, idx_scan FROM pg_stat_user_indexes ORDER BY idx_scan;`

## 5. Estructura i manteniment

- **Tipus**: una data en un `TEXT` ocupa més i no es pot comparar bé.
- **Particions**: una taula d'accessos partida per mesos permet esborrar un mes amb un `DROP`, en lloc d'un `DELETE` de milions de files.
- **Estadístiques**: si `EXPLAIN ANALYZE` diu `rows=10` i en surten 50.000, passa `ANALYZE`.
- **Neteja**: a PostgreSQL, un `UPDATE` deixa la versió vella. `autovacuum` ho recull; **no el desactivis**. Vigila `n_dead_tup` a `pg_stat_user_tables`.
- MariaDB: `ANALYZE TABLE` i, després d'esborrar molt, `OPTIMIZE TABLE`.

## 6. Memòria del gestor

| Paràmetre | Per a què | Punt de partida a `bd01` (2 GB) |
| --- | --- | --- |
| `shared_buffers` | Memòria cau del motor | 25 % de la RAM: `512MB` |
| `effective_cache_size` | Pista per al planificador; **no** reserva res | 50–75 %: `1200MB` |
| `work_mem` | Ordenar, **per operació i per connexió** | `4MB`–`16MB` |
| `maintenance_work_mem` | Crear índexs, `VACUUM` | `128MB` |
| `innodb_buffer_pool_size` (MariaDB) | Memòria cau | Fins al 70 % si el servidor és només per a això |

!!! warning "`work_mem` es multiplica"
    60 connexions × 2 ordenacions × 64 MB són 7,5 GB en un servidor de 2. Puja'l només per a qui li cal: `ALTER ROLE informes SET work_mem = '64MB';`

Encert de la memòria cau (per sobre del 99 % en una aplicació normal):

<!-- prova: pg -->
```sql
SELECT round(100.0 * blks_hit / nullif(blks_hit + blks_read, 0), 1) AS encert_pct
FROM pg_stat_database WHERE datname = current_database();
```

## 7. Sistema operatiu

Els valors per defecte d'Ubuntu són per a tota mena d'usos. En un servidor només de bases de dades:

| Ajust | Per defecte | Proposta | Per què |
| --- | --- | --- | --- |
| `vm.swappiness` | 60 | `10` o menys | Que no enviï al disc la memòria cau del motor |
| `vm.overcommit_memory` | 0 | `2`, calculant abans `vm.overcommit_ratio` | Que el nucli digui que no, en lloc de matar processos. **Prova-ho**: massa ajustat, no arrenca res |
| Fitxers oberts | El del servei | `LimitNOFILE=` a la unitat de systemd | MariaDB amb moltes taules |
| Disc de dades | `relatime` | `noatime` a `/etc/fstab` | Menys escriptures |
| *Huge pages* | No | A partir d'uns quants GB de `shared_buffers` | Aquí no cal |

```bash
$ echo 'vm.swappiness = 10' | sudo tee /etc/sysctl.d/60-basesdades.conf
$ sudo sysctl --system
$ cat /proc/sys/vm/swappiness
```

A `bd01`, amb 2 GB, l'efecte serà petit. El que s'avalua és que en sàpigues mesurar l'abans i el després (`vmstat 1`, `free -m`) i desfer-lo.

## 8. Una alerta amb Zabbix

Una mètrica sense llindar és un dibuix. Una alerta diu **què passa, a partir de quan i què s'ha de fer**.

| Mètrica | Avís | Què fer |
| --- | --- | --- |
| Connexions sobre el màxim | > 80 % durant 5 min | Mirar `pg_stat_activity`: qui en té tantes? |
| Consulta més llarga | > 300 s | Veure si està bloquejada; `pg_cancel_backend(pid)` |
| Disc de dades | > 80 % | Què ha crescut? Ampliar abans del 90 % |

L'agent d'Ubuntu 26.04 és la versió 7.0 i ve **sense** el connector de PostgreSQL. Dues línies pròpies ho resolen, i s'entén què mesuren. El rol només pot mirar estadístiques:

```sql title="A bd01, com a postgres"
CREATE ROLE zabbix LOGIN;
GRANT pg_monitor TO zabbix;
```

```bash
$ sudo apt install zabbix-agent2
```

```ini title="/etc/zabbix/zabbix_agent2.d/bd01.conf"
UserParameter=bd01.connexions.pct,psql -XAtd postgres -c "SELECT round(100.0 * count(*) / current_setting('max_connections')::int, 1) FROM pg_stat_activity WHERE backend_type = 'client backend'"
UserParameter=bd01.consulta.max,psql -XAtd postgres -c "SELECT coalesce(round(extract(epoch FROM max(now() - query_start))), 0) FROM pg_stat_activity WHERE state = 'active' AND backend_type = 'client backend' AND pid <> pg_backend_pid()"
```

L'agent s'executa com l'usuari de Linux `zabbix`, i `peer` el deixa entrar sense contrasenya. Cal una línia a `pg_hba.conf`, abans del `reject`:

```text
local      postgres  zabbix                      peer
```

```bash title="Prova-ho abans d'anar al servidor Zabbix"
$ sudo -u zabbix zabbix_agent2 -c /etc/zabbix/zabbix_agent2.conf -t bd01.consulta.max
bd01.consulta.max                             [s|6]
```

Al servidor Zabbix (`Server=` a la configuració de l'agent hi ha d'apuntar):

1. *Data collection → Hosts*: afegeix `bd01` i un *item* per clau, cada minut.
2. *Triggers*: `last(/bd01/bd01.consulta.max)>300`. Per provar-ho, posa 20 en lloc de 300.
3. Provoca-la: `SELECT pg_sleep(90);`. Ha de saltar i **ha de tornar a verd** sola.

Per a MariaDB, l'agent sí que porta el connector: `mysql.ping`, `mysql.get_status_variables`, amb un compte que només tingui `PROCESS` i `REPLICATION CLIENT`.

!!! note "Amb la versió del fabricant"
    El repositori de Zabbix té paquets més nous i el connector `zabbix-agent2-plugin-postgresql`, amb una plantilla feta. És el camí habitual en producció;
    comprova que la versió del connector admeti la del teu PostgreSQL.

## 9. Comprovació

**Pt4:** taula amb la consulta, el pla i el temps **d'abans i de després** (mitjana de cinc execucions, descartant la primera); un índex que hagis decidit **no** crear, i per què; memòria i
sistema operatiu, amb el valor antic i com es desfà; captura de l'alerta activa i de la resolta, amb la instrucció del que s'ha de fer; resum en anglès del capítol
de la documentació que hagis fet servir.

## Autoavaluació

??? question "Has creat un índex i `EXPLAIN` continua dient `Seq Scan`. Quatre motius?"
    La taula és petita, la consulta torna moltes files, hi ha una funció sobre la columna, o les estadístiques són velles.

??? question "Un índex sobre `(usuari, moment)` serveix per a `WHERE moment > …`?"
    En general, no: està ordenat primer per usuari.

??? question "Per què no poses `work_mem` a 256 MB per a tothom?"
    Perquè cada ordenació de cada connexió la pot reservar, i el servidor es quedaria sense memòria.

??? question "L'alerta de connexions salta cada matí a les 9 i no passa res. Què fas?"
    Ajustar el llindar o la durada. Una alerta que s'ignora sempre s'ignorarà el dia que sigui de veritat.

## Criteris d'avaluació treballats

| Criteri | Apartat |
| --- | --- |
| 5a Identifica les eines de monitoratge disponibles per al sistema gestor. | 2, 8 |
| 5b Descriu els avantatges i inconvenients de la creació d'índexs. | 4 |
| 5c Crea índexs en taules i vistes. | 4 |
| 5d Optimitza l'estructura de la base de dades. | 5 |
| 5e Optimitza els recursos del sistema gestor. | 6 |
| 5f Obté informació sobre el rendiment de les consultes per optimitzar-les. | 2, 3 |
| 5g Desenvolupa alertes de rendiment. | 8 |
| 5h Realitza modificacions en la configuració del sistema operatiu per millorar el rendiment del gestor. | 7 |
| 5i* Interpreta documentació professional en llengua anglesa. | 9 |
