# A6 · Bases distribuïdes i replicació

> **RA6.** Aplica criteris de disponibilitat analitzant-los i ajustant la configuració del sistema gestor.

!!! tip "Teoria general"
    Aquesta pàgina explica com es treballa al laboratori. La teoria completa, amb els títols del currículum, és a
    [5. Aplicació de criteris de disponibilitat](teoria/5-distribuides.md).

!!! abstract "A6 · Bases distribuïdes i replicació (5 h, setmanes 29–31)"
    - **Pt6** Una taula repartida entre dos nodes, una base integrada i una cadena de tres nodes, amb la prova de què passa quan cau cadascun.
    - **Q6** Qüestionari.
    - **Pe2** Prova individual dels RA4, RA5 i RA6 (setmana 31).

`empresa.lab` obre una seu a Girona. Vol que cada seu tingui les seves dades a prop, i que la caiguda d'un servidor no ho aturi tot. **Són dos problemes diferents:**

| | Fragmentar | Replicar |
| --- | --- | --- |
| Què hi ha a cada node | Un **tros** de les dades | Una **còpia** de tot |
| Per a què | Dades a prop, repartir volum | Continuar si un cau; repartir lectures |
| Si cau un node | Falta el seu tros | N'hi ha un altre |

## 1. Preparar els nodes

Per veure cada pas, treballem amb diversos clústers de PostgreSQL en una mateixa MV, cadascun amb el seu port:

```bash
$ sudo pg_createcluster 18 girona -p 5434 --start
$ pg_lsclusters
```

!!! warning "Només per aprendre"
    Diversos nodes en una mateixa màquina no donen cap disponibilitat: si cau la màquina, cauen tots. En producció, cada node va en un servidor diferent, i millor en un lloc
    diferent.

## 2. Una taula repartida entre dos nodes

Fragmentació **horitzontal**: les files de Girona, a Girona; les de Barcelona, aquí. Al node de Girona:

```sql title="Port 5434"
CREATE DATABASE girona;
\c girona
CREATE ROLE fdw_seu LOGIN;
\password fdw_seu
CREATE TABLE accessos_girona (
    id      INTEGER   NOT NULL,
    seu     TEXT      NOT NULL CHECK (seu = 'girona'),
    usuari  TEXT      NOT NULL,
    moment  TIMESTAMP NOT NULL
);
GRANT SELECT, INSERT ON accessos_girona TO fdw_seu;
```

Al node central, `postgres_fdw` fa que una taula d'un altre servidor sigui una **partició** d'una taula d'aquí:

```sql title="Port 5432"
CREATE DATABASE central;
\c central
CREATE EXTENSION postgres_fdw;
CREATE SERVER girona FOREIGN DATA WRAPPER postgres_fdw
    OPTIONS (host '127.0.0.1', port '5434', dbname 'girona');
CREATE USER MAPPING FOR postgres SERVER girona
    OPTIONS (user 'fdw_seu', password '********');

CREATE TABLE accessos (
    id      INTEGER   NOT NULL,
    seu     TEXT      NOT NULL,
    usuari  TEXT      NOT NULL,
    moment  TIMESTAMP NOT NULL
) PARTITION BY LIST (seu);
CREATE TABLE accessos_bcn PARTITION OF accessos FOR VALUES IN ('barcelona');
CREATE FOREIGN TABLE accessos_girona PARTITION OF accessos FOR VALUES IN ('girona') SERVER girona;
```

Qui fa servir `accessos` no sap on són les files. Això és la **transparència**:

```sql
INSERT INTO accessos VALUES (1, 'barcelona', 'anna', now()), (2, 'girona', 'nil', now());
SELECT seu, COUNT(*) FROM accessos GROUP BY seu;
```

Els dos nodes són PostgreSQL: és una base distribuïda **homogènia**.

### On es fa la feina?

```sql
EXPLAIN (VERBOSE, COSTS OFF) SELECT * FROM accessos WHERE seu = 'girona' AND usuari = 'u7';
```

```text
 Foreign Scan on public.accessos_girona accessos
   Output: accessos.id, accessos.seu, accessos.usuari, accessos.moment
   Remote SQL: SELECT id, seu, usuari, moment FROM public.accessos_girona WHERE ((seu = 'girona')) AND ((usuari = 'u7'))
```

Dues bones notícies: no ha tocat la partició de Barcelona, i el filtre ha **viatjat** a Girona (`Remote SQL`). Si el filtre sortís a `Filter:`, vindrien totes les files per la xarxa i es
triarien aquí.

## 3. Integrar una base que ja existia

El magatzem de Girona té una base feta fa anys, amb els seus noms. No es refà: s'**importa** la definició.

```sql title="Port 5434, base girona"
GRANT SELECT ON preexistent_magatzem TO fdw_seu;
```

```sql title="Port 5432, base central"
CREATE SCHEMA magatzem;
IMPORT FOREIGN SCHEMA public LIMIT TO (preexistent_magatzem) FROM SERVER girona INTO magatzem;
SELECT producte FROM magatzem.preexistent_magatzem WHERE unitats = 0;
```

Després, una vista que tradueixi els noms als de l'empresa. El que costa no és la connexió: és que «codi» vulgui dir el mateix als dos llocs.

!!! danger "🔒 La contrasenya de l'enllaç"
    `CREATE USER MAPPING` la desa al catàleg: la pot veure l'administrador, i surt a les còpies de `pg_dump`. Compte propi, amb els permisos justos i `sslmode 'verify-full'` entre màquines.
    A l'altre extrem, una línia a `pg_hba.conf` només per a aquest node.

## 4. Replicació en cadena

```text
 primari (5433) ──► replica1 (5435) ──► replica2 (5436)
  llegeix i escriu    només llegeix       només llegeix
```

En cadena, el primari només alimenta una rèplica. És útil si la segona és lluny. El preu: si cau la del mig, la del final es queda enrere.

```bash title="Un node primari nou"
$ sudo pg_createcluster 18 primari -p 5433 --start
$ sudo -u postgres createuser -p 5433 --replication --pwprompt replicador
```

Una línia a `/etc/postgresql/18/primari/pg_hba.conf`, i `reload`. La paraula `replication` no és una base: és el permís per copiar-ho **tot**.

```text
host  replication  replicador  127.0.0.1/32  scram-sha-256
```

Cada rèplica comença amb una còpia del node anterior:

```bash title="replica1 copia del primari"
$ sudo pg_createcluster 18 replica1 -p 5435
$ sudo rm -rf /var/lib/postgresql/18/replica1
$ sudo -u postgres pg_basebackup -h 127.0.0.1 -p 5433 -U replicador \
    -D /var/lib/postgresql/18/replica1 -R -X stream -C -S ranura1 -P
$ sudo pg_ctlcluster 18 replica1 start
```

| Opció | Què fa |
| --- | --- |
| `-R` | Crea `standby.signal` i escriu `primary_conninfo`: això és el que la fa rèplica |
| `-X stream` | Porta també el registre de transaccions generat mentre copia |
| `-C -S ranura1` | Crea una **ranura**: el primari guarda el que aquesta rèplica encara no ha llegit |

`replica2` és igual, copiant de la **5435** i amb una altra ranura. Afegeix la mateixa línia al `pg_hba.conf` de `replica1`.

```bash
$ pg_lsclusters
18  primari   5433 online           postgres /var/lib/postgresql/18/primari   …
18  replica1  5435 online,recovery  postgres /var/lib/postgresql/18/replica1  …
18  replica2  5436 online,recovery  postgres /var/lib/postgresql/18/replica2  …
```

```sql title="Al primari"
SELECT application_name, state, sync_state, replay_lag FROM pg_stat_replication;
```

```sql title="A una rèplica"
SELECT pg_is_in_recovery(), now() - pg_last_xact_replay_timestamp() AS endarreriment;
```

??? example "El mateix, amb contenidors"
    L'exemple `replicacio` de SQL-Segur munta els tres nodes en contenidors i passa sol les proves de l'apartat següent. Fes-lo servir per comparar o si vas just de temps:
    ```bash
    $ cd SQL-Segur/exemples/replicacio
    $ ./prova.sh
    ```

## 5. Què passa quan cau cada node

Abans d'aturar res, **escriu què et penses que passarà**. Després, comprova-ho:

| S'atura | Escriure | Llegir | Què observes |
| --- | --- | --- | --- |
| `replica2` | Sí | Sí | La seva ranura a `replica1` acumula |
| `replica1` | Sí | Sí, però `replica2` té dades velles | La ranura del primari diu `active = f`. En tornar, tot es posa al dia sol |
| `primari` | **No** | Sí, de les rèpliques | Cal **ascendir** una rèplica |

Una rèplica no deixa escriure: `ERROR:  cannot execute INSERT in a read-only transaction`.

```sql title="Mentre replica1 està aturada, al primari"
SELECT slot_name, active, wal_status,
       pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)) AS pendent
FROM pg_replication_slots;
```

`pendent` creix fins que la rèplica torna. Si no torna mai, omple el disc del primari: `max_slot_wal_keep_size` hi posa límit.

```sql title="Cau el primari: ascendeix replica1"
SELECT pg_promote();
SELECT pg_is_in_recovery();        -- ara, f: ja accepta escriptures
```

`replica2` continua seguint `replica1` sense tocar res.

!!! danger "🔒 Dos primaris alhora"
    Si el primari vell torna i les aplicacions hi escriuen, hi ha dues versions de la veritat i ningú les pot ajuntar bé (*split brain*). Abans d'ascendir, assegura't que l'altre està aturat
    **de debò**. Després, es torna a fer de zero com a rèplica, o amb `pg_rewind`.

I a la taula repartida, si cau Girona:

```text
ERROR:  could not connect to server "girona"
```

`SELECT … WHERE seu = 'barcelona'` continua funcionant; un total de tota l'empresa, no. Fragmentar **no** dona disponibilitat: caldria replicar cada fragment.

## 6. La versió de MariaDB

```sql title="Al mestre (log-bin i server-id=1)"
CREATE USER 'replica'@'10.10.10.32' IDENTIFIED BY '********' REQUIRE SSL;
GRANT REPLICATION SLAVE ON *.* TO 'replica'@'10.10.10.32';
```

```sql title="A l'esclau (server-id=2 i read-only), després de restaurar-hi una còpia"
CHANGE MASTER TO MASTER_HOST = '10.10.10.31', MASTER_USER = 'replica', MASTER_PASSWORD = '********',
    MASTER_USE_GTID = slave_pos, MASTER_SSL = 1;
START REPLICA;
SHOW REPLICA STATUS\G
```

Han de dir `Yes` les dues línies `…_Running`. Per encadenar-ne un altre, el del mig necessita `log-slave-updates`.

El currículum i les ordres antigues diuen *mestre* i *esclau*; avui es diu **primari** i **rèplica**.

## 7. Rèplica no és còpia

Fes `DROP TABLE` al primari i mira la rèplica: en menys d'un segon tampoc no hi és. La replicació protegeix d'un **servidor** que cau, no d'una **persona** que s'equivoca ni d'un
atacant. Les còpies de [0372, A9](https://diegogonzalez48.github.io/0372-Gestio-bases-dades/a9-copies/) continuen fent falta.

L'adreça que fan servir les aplicacions, l'ascens automàtic i el quòrum són de 0378 (alta disponibilitat).

## 8. Comprovació

**Pt6:** la taula repartida amb el pla que demostra on s'executa el filtre; la base integrada amb la vista de traducció; la cadena, amb `pg_stat_replication` als dos nodes que envien; la taula
de l'apartat 5 amb la teva predicció, el resultat i una explicació de les diferències; quant de temps ha estat el servei sense poder escriure quan ha caigut el primari.

## Autoavaluació

??? question "Tens tres rèpliques. Necessites còpies de seguretat?"
    Sí. Un esborrat es replica igual de bé que una dada bona.

??? question "En una cadena, cau `replica1`. `replica2` perd dades?"
    No en perd, però deixa de rebre'n. Quan `replica1` torna, es posa al dia.

??? question "Per què una ranura pot aturar el primari?"
    Perquè l'obliga a guardar el registre de transaccions fins que la rèplica el llegeixi. Si no torna, el disc s'omple.

??? question "La consulta entre seus triga molt. Què mires primer?"
    `EXPLAIN VERBOSE`: si el filtre és a `Remote SQL` o s'aplica aquí després de portar-ho tot.

## Criteris d'avaluació treballats

| Criteri | Apartat |
| --- | --- |
| 6a Reconeix la utilitat de les bases de dades distribuïdes. | Introducció, 2 |
| 6b Descriu les diferents polítiques de fragmentació de la informació. | 2 i [teoria, 5.4](teoria/5-distribuides.md) |
| 6c Implanta una base de dades distribuïda homogènia. | 2 |
| 6d Crea una base de dades distribuïda mitjançant la integració d'un conjunt de bases de dades preexistents. | 3 |
| 6e Configura un node mestre i d'altres esclaus, per replicar el primer. | 4, 6 |
| 6f Configura un sistema de replicació en cadena. | 4 |
| 6g Comprova l'efecte de l'aturada de diversos nodes sobre el sistema distribuït i replicat. | 5 |
