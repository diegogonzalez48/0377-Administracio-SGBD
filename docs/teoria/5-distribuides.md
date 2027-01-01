# 5. Aplicació de criteris de disponibilitat a bases de dades distribuïdes i replicades

<!-- base: biblioteca -->

!!! abstract "Resultat d'aprenentatge"
    **RA6.** Aplica criteris de disponibilitat analitzant-los i ajustant la configuració del sistema gestor.

    A la pràctica: [Guia del laboratori · A6](../a6-distribuides.md).

## 5.1 Bases de dades distribuïdes

Una **base de dades distribuïda** (BDD) és un conjunt de bases relacionades lògicament i repartides entre diversos **nodes** connectats per una xarxa, que es fan servir com si fossin una de sola.

No ho són: una base centralitzada a la qual s'accedeix des de lluny, ni diverses bases sense relació.

### Transparència

| Transparència | L'usuari no ha de saber… |
| --- | --- |
| De **localització** | A quin node són les dades |
| De **fragmentació** | Que la taula està partida |
| De **replicació** | Que hi ha còpies |
| De **fallada** | Que un node ha caigut (fins on es pot) |

### Avantatges i inconvenients

| A favor | En contra |
| --- | --- |
| Dades a prop de qui les fa servir | Més complexa de dissenyar i administrar |
| Pot continuar si cau un node | Consistència més difícil |
| Creix afegint nodes | La xarxa és lenta i falla |
| Cada seu té autonomia | Més superfície d'atac |

### El teorema CAP

Quan la xarxa es parteix i els nodes no es veuen (**P**), un sistema ha de triar entre **consistència** (C: tothom veu el mateix) i **disponibilitat** (A: tothom rep resposta).

| Tria | Comportament amb la xarxa partida | Per a |
| --- | --- | --- |
| **CP** | La part sense majoria deixa d'acceptar escriptures | Diners, estoc |
| **AP** | Tots responen, potser amb dades velles; després es reconcilien | Xarxes socials, catàlegs |

Les particions passen: no es pot «triar CA» en una xarxa real. **Consistència eventual** vol dir que, si s'atura d'escriure, tots els nodes acabaran igual.

### Mesurar la disponibilitat

| Disponibilitat | Aturada a l'any |
| --- | --- |
| 99 % | 3,7 dies |
| 99,9 % | 8,8 hores |
| 99,99 % | 53 minuts |

**RPO**: quantes dades es poden perdre. **RTO**: quant de temps es pot estar aturat. Decideixen quina solució cal, i quant costa.

## 5.2 Tipus de SGBD distribuïts

| Criteri | Tipus | Descripció |
| --- | --- | --- |
| **Programari** | **Homogeni** | Tots els nodes tenen el mateix SGBD |
| | **Heterogeni** | SGBD diferents, amb passarel·les que tradueixen |
| **Autonomia** | Integrat | Un esquema global; els nodes no tenen vida pròpia |
| | **Federat** | Bases que ja existien, amb administració pròpia, que comparteixen una part |
| **Recursos** | *Shared-nothing* | Cada node té CPU, memòria i disc. El més habitual |
| | *Shared-disk* | Comparteixen el disc (Oracle RAC) |

**De dalt a baix** o **de baix a dalt**: la primera dissenya un esquema global i el reparteix; la segona **integra** bases preexistents. En integrar surten conflictes:

| Conflicte | Exemple |
| --- | --- |
| De nom | `soci` i `client` són el mateix; `codi` vol dir dues coses |
| De tipus | Un codi postal numèric i un de text |
| D'unitat | Preus amb IVA i sense |
| De clau | El soci 12 existeix a les dues bases |

Es resolen amb vistes de traducció i una taula de correspondències.

## 5.3 Components d'un SGBD distribuït

| Component | Funció |
| --- | --- |
| **Nodes** | Servidors amb un SGBD local |
| **Xarxa** | Els connecta; la seva latència ho condiciona tot |
| **Processador local** | Executa les consultes sobre les dades del node |
| **Processador distribuït** | Rep la consulta global, la divideix i n'ajunta els resultats |
| **Diccionari global** | On és cada fragment i cada còpia |
| **Gestor de transaccions distribuïdes** | Coordina que tots confirmin o cap |

| Esquema | Descriu |
| --- | --- |
| Global | Les taules com si no estiguessin repartides |
| De fragmentació | Com es parteixen |
| D'assignació | A quin node va cada fragment |
| Local | El que hi ha a cada node |

És l'ANSI/SPARC amb nivells afegits. A PostgreSQL, una taula partida amb particions foranes (`postgres_fdw`) n'és una versió senzilla: la taula mare és l'esquema global; `FOR VALUES`, el de fragmentació; `SERVER`,
el d'assignació.

## 5.4 Tècniques de fragmentació

**Fragmentar** és dividir una taula en trossos que es poden desar en nodes diferents. En anglès, sobretot si és horitzontal i automàtic, *sharding*.

| Tipus | Es parteix per | Es refà amb | Exemple |
| --- | --- | --- | --- |
| **Horitzontal** | Files (selecció) | `UNION ALL` | Els socis de cada biblioteca, a la seva |
| **Horitzontal derivada** | Files, segons una altra taula | `UNION ALL` | Els préstecs, on és el seu soci |
| **Vertical** | Columnes (projecció) | `JOIN` per la clau | Dades de contacte en un servidor protegit |
| **Mixta** | Totes dues | Combinació | Vertical, i una part per seu |

### Tres condicions

1. **Completesa**: cada dada és en algun fragment.
2. **Reconstrucció**: ajuntant-los surt la taula original.
3. **Disjunció**: cap fila és a dos fragments (en la vertical, només es repeteix la clau).

<!-- prova: pg ma -->
```sql title="Horitzontal: per antiguitat"
CREATE TABLE socis_2025 AS SELECT * FROM socis WHERE alta < '2026-01-01';
CREATE TABLE socis_2026 AS SELECT * FROM socis WHERE alta >= '2026-01-01';
CREATE VIEW socis_global AS SELECT * FROM socis_2025 UNION ALL SELECT * FROM socis_2026;
```

<!-- prova: pg ma -->
```sql title="Comprovar les tres condicions"
SELECT (SELECT COUNT(*) FROM socis) AS original,
       (SELECT COUNT(*) FROM socis_global) AS reconstruida,
       (SELECT COUNT(*) FROM socis_2025 a JOIN socis_2026 b ON b.id = a.id) AS repetides;
```

<!-- sortida -->
```text title="Resultat"
 original | reconstruida | repetides
----------+--------------+-----------
        4 |            4 |         0
(1 row)
```

<!-- prova: pg ma -->
```sql title="Vertical: el correu, a part"
CREATE TABLE socis_publics AS SELECT id, nom, alta FROM socis;
CREATE TABLE socis_contacte AS SELECT id, correu FROM socis;
SELECT p.id, p.nom, c.correu FROM socis_publics p JOIN socis_contacte c ON c.id = p.id ORDER BY p.id;
```

### Criteri de repartiment

| Criteri | A favor | En contra |
| --- | --- | --- |
| Per **rang** (dates, codis) | Consultes per rang ràpides | L'últim fragment rep tota la feina |
| Per **llista** (seu, país) | Dades a prop; compliment legal | Fragments desiguals |
| Per ***hash*** | Repartiment uniforme | Un rang toca tots els nodes |

La **clau de fragmentació** ha de sortir a la majoria de consultes. Si no, cada consulta va a tots els nodes.

## 5.5 Tècniques d'assignació

**Assignar** és decidir a quin node va cada fragment.

| Estratègia | Descripció | Lectures | Escriptures | Disponibilitat |
| --- | --- | --- | --- | --- |
| **Centralitzada** | Tot en un node | Lluny per a alguns | Simples | Baixa |
| **Particionada** | Cada fragment, en un sol node | Ràpides si són locals | Simples | Cau un, falta el seu tros |
| **Replicada del tot** | Tot, a tots | Sempre locals | Cares: a tots | Molt alta |
| **Replicada en part** | Uns fragments, en uns quants | Bones | Mitjanes | A mida |

Es decideix amb una taula: quin node **llegeix** i quin **escriu** cada fragment, amb quina freqüència i mida. Regla pràctica: el fragment va on més s'escriu, i se'n fan còpies on més es llegeix. També compten
l'espai, el cost, la llei (dades que no poden sortir de la UE) i la disponibilitat que es demana.

Les taules petites que gairebé no canvien (països, categories) se solen replicar a tots els nodes, i així les composicions són locals.

## 5.6 Consulta distribuïda

Una **consulta distribuïda** toca dades de més d'un node. Quatre fases:

1. **Descomposició**: anàlisi i simplificació sobre l'esquema global.
2. **Localització**: canviar cada taula pels seus fragments i descartar els que no poden tenir resultats.
3. **Optimització global**: ordre de les operacions i què viatja.
4. **Execució local** i ajuntar resultats.

Exemple amb `socis_global`: la condició `alta >= '2026-03-01'` permet descartar `socis_2025` sense mirar-lo, si el motor coneix la regla de repartiment.

| Mecanisme | SGBD |
| --- | --- |
| Taules foranes (estàndard SQL/MED) | PostgreSQL: `postgres_fdw`, i d'altres per a MySQL, Oracle, fitxers |
| Motors `SPIDER`, `CONNECT` | MariaDB |
| Enllaços (*database links*) | Oracle: `llibres@girona` |
| Servidors vinculats (*linked servers*) | SQL Server |

## 5.7 Transaccions distribuïdes

Una **transacció distribuïda** modifica dades de diversos nodes. Ha de continuar sent **atòmica**: o tots confirmen, o cap.

### Confirmació en dues fases (2PC)

[![El coordinador pregunta si tothom està preparat i, només si tots diuen que sí, ordena confirmar](../assets/images/dues-fases.svg){ width="800" loading=lazy }](../assets/images/dues-fases.svg)

Un node que ha dit «preparat» **ja no es pot fer enrere**: manté els bloquejos fins que li arriba la decisió. Si el coordinador cau entre les dues fases, els nodes queden esperant. És el punt feble de 2PC.

=== "PostgreSQL"

    ```sql title="Cal max_prepared_transactions > 0"
    BEGIN;
    UPDATE comptes SET saldo = saldo - 10 WHERE id = 1;
    PREPARE TRANSACTION 'traspas-17';
    -- quan tots han dit que sí:
    COMMIT PREPARED 'traspas-17';
    ```

=== "MariaDB (XA)"

    <!-- prova: ma -->
    ```sql
    XA START 'traspas-17';
    UPDATE llibres SET preu = preu + 1 WHERE id = 1;
    XA END 'traspas-17';
    XA PREPARE 'traspas-17';
    XA COMMIT 'traspas-17';
    ```

!!! warning "Transaccions preparades oblidades"
    Mantenen bloquejos i impedeixen la neteja, fins i tot després de reiniciar. Es vigilen amb `pg_prepared_xacts` o `XA RECOVER`.

### Alternatives

| Alternativa | Idea |
| --- | --- |
| **Consens** (Raft, Paxos) | Decideix la majoria; tolera que caigui una minoria. Ho fan servir els SGBD distribuïts moderns |
| **Saga** | Transaccions locals encadenades, amb una de compensació per a cada pas |
| Disseny | Que cada operació toqui un sol node |

La **concurrència** també es distribueix: hi pot haver interbloquejos entre nodes que cap no veu sencers. Se solen resoldre amb un temps màxim d'espera.

## 5.8 Optimització de consultes sobre bases de dades distribuïdes

En una base centralitzada el cost és el disc; aquí hi ha també la **xarxa**: *cost = processament local + nombre de missatges × latència + dades enviades / amplada de banda*.

| Tècnica | Què fa |
| --- | --- |
| **Enviar el filtre al node** (*pushdown*) | Viatgen 10 files i no 100.000 |
| **Només les columnes necessàries** | Menys bytes |
| **Agregar en origen** | Viatja la suma |
| **Eliminar fragments** | No consultar nodes que no hi tenen res |
| **Composicions locals** | Fragments relacionats, al mateix node |
| **Semicomposició** (*semijoin*) | Enviar primer les claus, i rebre només les files que hi casen |
| **Rèpliques locals** | De taules petites o resums |
| **Paral·lelisme** | Tots els nodes alhora |

Exemple: unir 1.000 socis d'aquí amb 1.000.000 de préstecs d'un altre node, dels quals només 2.000 són d'aquests socis.

| Estratègia | Files que viatgen |
| --- | --- |
| Portar tots els préstecs | 1.000.000 |
| Enviar els socis i portar el resultat | 1.000 + 2.000 |

El pla ho ensenya: a PostgreSQL, `EXPLAIN (VERBOSE)` mostra la línia `Remote SQL`. Les estadístiques de les taules remotes també s'han de recollir (`ANALYZE`).

## 5.9 Replicació

**Replicar** és mantenir còpies de les mateixes dades en diversos nodes, i que els canvis d'un arribin als altres.

### Per a què

Disponibilitat, repartir lectures, dades a prop, fer còpies de seguretat o informes sense molestar el primari, i migrar de versió amb poca aturada. **No** substitueix les còpies de seguretat: replica també els errors.

### Tipus

| Criteri | Opcions |
| --- | --- |
| **Quan** es confirma | **Asíncrona**: el primari no espera; es pot perdre el darrer instant. **Síncrona**: espera la rèplica; més lenta, i si no respon, s'atura |
| **Què** s'envia | **Física**: els canvis de les pàgines; còpia idèntica de tot. **Lògica**: canvis de files; permet triar taules i versions diferents |
| **Qui** escriu | Un **primari**, o **diversos** (*multi-master*), amb conflictes per resoldre |
| **Com** es demana | La rèplica estira (*pull*) o el primari empeny (*push*) |

A MariaDB, a més, el registre binari pot anar per **sentència**, per **fila** o **mixt**. Per fila és el més segur: una sentència amb `RAND()` donaria resultats diferents.

### Topologies

```text
 Estrella            Cadena                         Anell / multi-master
   P                  P ─► R1 ─► R2                   P1 ◄──► P2
  ╱│╲
 R1 R2 R3
```

| Topologia | A favor | En contra |
| --- | --- | --- |
| **Estrella** | Simple; les rèpliques són independents | El primari les alimenta totes |
| **Cadena** | Descarrega el primari; un sol enviament a una seu llunyana | Si cau una del mig, les de darrere s'aturen; més endarreriment |
| ***Multi-master*** | Es pot escriure a tot arreu | Conflictes i complexitat |

### Endarreriment

És el temps entre que un canvi es confirma al primari i es veu a la rèplica. Conseqüència: algú desa el seu perfil, la pàgina llegeix d'una rèplica i no hi veu el canvi. Es resol llegint del primari el que s'acaba
d'escriure.

### Quan cau el primari

[![Un primari que escriu i dues rèpliques que llegeixen, i els cinc passos quan el primari cau](../assets/images/replicacio.svg){ width="800" loading=lazy }](../assets/images/replicacio.svg)

1. **Detectar** que ha caigut, i no que falla la xarxa.
2. **Aïllar-lo** (*fencing*) perquè no torni a escriure.
3. **Ascendir** la rèplica més avançada.
4. **Redirigir** les aplicacions i les altres rèpliques.
5. **Refer** el node vell com a rèplica.

Sense el pas 2 hi pot haver dos primaris (*split brain*). Per decidir-ho automàticament cal **majoria** (*quòrum*), i per això els clústers tenen un nombre senar de nodes: amb tres, en pot caure un; amb dos, cap
no sap si l'altre ha mort o si és ell qui està aïllat.

| SGBD | Alta disponibilitat automàtica |
| --- | --- |
| PostgreSQL | Patroni, repmgr |
| MariaDB | Galera Cluster, MaxScale |
| SQL Server | *Always On* |
| Oracle | Data Guard |

## 5.10 Configuració del node mestre i dels nodes esclaus

Els passos són els mateixos a gairebé tots els motors:

| Pas | Al mestre (primari) | A l'esclau (rèplica) |
| --- | --- | --- |
| 1 | Activar el registre necessari i un identificador únic | Identificador diferent |
| 2 | Crear un compte **només per replicar** | |
| 3 | Permetre l'accés des de l'adreça de l'esclau, amb TLS | |
| 4 | Fer una còpia base, i saber en quin punt del registre s'ha fet | Restaurar-la |
| 5 | | Indicar qui és el mestre i des d'on continua |
| 6 | | Engegar en mode **només lectura** |
| 7 | Comprovar que hi està connectat | Comprovar l'endarreriment |

| Element | PostgreSQL | MariaDB |
| --- | --- | --- |
| Registre | WAL (`wal_level = replica`, per defecte) | `log-bin` |
| Identificador | No cal | `server-id` |
| Permís | Atribut `REPLICATION` | `REPLICATION SLAVE` |
| Còpia base | `pg_basebackup` | `mariadb-backup` |
| Punt de represa | Ranura o posició (LSN) | GTID |
| Indicar el mestre | `primary_conninfo` | `CHANGE MASTER TO` |
| Fer-lo esclau | Fitxer `standby.signal` | `START REPLICA` |
| Només lectura | Sempre | `read-only = 1` |
| Estat al mestre | `pg_stat_replication` | `SHOW REPLICA HOSTS` |
| Estat a l'esclau | `pg_stat_wal_receiver` | `SHOW REPLICA STATUS` |
| Ascendir | `pg_promote()` | `STOP REPLICA; RESET REPLICA ALL;` i treure `read-only` |

### En cadena

El node del mig és esclau del primer i mestre del tercer. A PostgreSQL funciona directament; a MariaDB cal `log-slave-updates`, perquè escrigui al seu registre el que rep.

### Problemes habituals

| Símptoma | Causa |
| --- | --- |
| L'esclau no connecta | Tallafocs, compte, TLS, regla d'accés |
| «El segment ja no existeix» | El mestre ha esborrat registre que l'esclau encara no tenia: falta una ranura o més retenció |
| El disc del mestre s'omple | Una ranura d'una rèplica que ja no existeix |
| L'endarreriment creix | Xarxa, disc lent a l'esclau, una consulta llarga que atura l'aplicació de canvis |
| L'esclau de MariaDB s'atura amb un error de clau | Algú hi ha escrit directament |

## Complements

### Provar l'aturada dels nodes

Un sistema redundant que no s'ha provat no se sap si ho és. Una prova té: predicció, aturada d'**un** node, observació (lectures, escriptures, endarreriment, temps fins a recuperar-se), tornada i conclusió.

| Què s'atura | Fragmentada sense còpies | Un primari i rèpliques |
| --- | --- | --- |
| Un node qualsevol | Es perd l'accés al seu fragment; la resta funciona | Si és una rèplica, gairebé res |
| El primari | — | No es pot escriure fins que se n'ascendeix una altra |
| La xarxa entre nodes | Fallen les consultes globals | Rèpliques endarrerides |

### Seguretat

Cada node i cada enllaç és una porta més. TLS amb certificat verificat, compte de replicació propi i limitat per adreça (ho veu **tot**), les mateixes mesures a les rèpliques que al primari, i registres de tots els nodes en
un lloc central.

## Aprofundiment

### Una rèplica de debò, i cinc proves

Dos servidors PostgreSQL, un primari i una rèplica. Tot el que segueix s'ha provocat i mesurat.

| Prova | Resultat |
| --- | --- |
| Llegir a la rèplica el que s'acaba d'escriure | Hi és en menys d'un mil·lisegon, amb la rèplica a la mateixa màquina |
| Escriure a la rèplica | `cannot execute INSERT in a read-only transaction` |
| Mil altes, rèplica **asíncrona** | 0,23 s |
| Mil altes, rèplica **síncrona** | **0,43 s**, i la rèplica és al mateix equip |
| Aturar la rèplica síncrona i fer una alta | L'alta **es queda esperant** (`wait_event = SyncRep`), sense cap error |

L'última fila és la que sorprèn: posar una rèplica per tenir més disponibilitat ha fet que, si cau, **el primari no pugui escriure**. Per això les configuracions síncrones porten dues rèpliques i en demanen una: `synchronous_standby_names = 'ANY 1 (girona, lleida)'`.

Cada confirmació síncrona hi suma el temps d'anada i tornada. Amb 0,1 ms dins del centre no es nota; amb 15 ms entre ciutats, una connexió no pot passar d'unes **66** confirmacions per segon.

### La ranura que omple el disc

S'atura la rèplica i s'insereixen 300 000 files:

```text
 slot_name | active | registre retingut
 girona    | f      | 224 MB
```

La ranura garanteix que el primari no esborri res que la rèplica encara no té. Si la rèplica torna, es posa al dia en segons. Si **no torna mai**, el registre creix fins a omplir el disc i s'atura el primari. Dues defenses: `max_slot_wal_keep_size` i una alerta sobre `active = f`.

### Dos primaris alhora

Es mata el primari. S'ascendeix la rèplica amb `pg_promote()`: **0,15 segons** i ja accepta escriptures. Llavors algú torna a engegar el servidor vell:

| | Vell | Nou |
| --- | --- | --- |
| Es considera primari? | Sí | Sí |
| Files | 303 003 | 303 003 |
| Última fila | «el vell també escriu» | «nou primari» |

El recompte és **idèntic** i les dades són diferents. Una comprovació per nombre de files diria que tot va bé. Cap dels dos no sap que existeix l'altre, i ajuntar-los després és feina manual, fila per fila.

Tornar el vell a la seva feina: `pg_rewind` el retrocedeix fins al punt on es van separar, però només si **abans** s'havien activat les sumes de verificació o `wal_log_hints`:

```text
pg_rewind: error: target server needs to use either data checksums or "wal_log_hints = on"
```

Si no, s'ha de fer una còpia base de zero. PostgreSQL 18 ja crea els clústers amb sumes de verificació activades.

### Enviar la pregunta, no les dades

Una taula de 200 000 préstecs en un altre servidor, amb `postgres_fdw`. Dues consultes que donen el mateix resultat:

| Condició | Què s'envia al node (`Remote SQL`) | Files que viatgen | Temps |
| --- | --- | --- | --- |
| `dia = '2026-03-01'` | `SELECT count(*), sum(import) … WHERE dia = '2026-03-01'` | **1** | 16 ms |
| `es_festiu(dia)`, una funció pròpia | `SELECT dia, import FROM prestecs` | **200 000** | 261 ms |

La funció només existeix aquí: el node remot no la pot executar, i per tant ho envia **tot**. Amb una línia de 100 Mbit/s entre seus, la diferència serien segons. Davant d'una consulta distribuïda lenta, la primera cosa que es mira és `Remote SQL`.

### Un compromís que sobreviu a la caiguda

Es prepara una transacció en dues fases i es mata el servidor abans de confirmar-la:

| Moment | `pg_prepared_xacts` | La fila es veu? |
| --- | --- | --- |
| Després de `PREPARE TRANSACTION` | `traspas-17` | No |
| Després de matar i engegar el servidor | `traspas-17` | No |
| Després de `COMMIT PREPARED` | — | **Sí** |

És el que promet «preparat»: ni una caiguda el fa enrere. I per això mateix, una transacció preparada que ningú tanca manté els bloquejos **per sempre**.

### Repartir per dispersió: què passa si creix

Es reparteixen 1 200 socis entre 3 nodes amb `id mod 3`, i després se n'afegeix un quart:

<!-- prova: pg ma -->
```sql title="Quants socis han de canviar de node?"
WITH RECURSIVE s AS (SELECT 1 AS id UNION ALL SELECT id + 1 FROM s WHERE id < 1200)
SELECT COUNT(*) AS socis, SUM(CASE WHEN MOD(id, 3) <> MOD(id, 4) THEN 1 ELSE 0 END) AS es_mouen
FROM s;
```

<!-- sortida -->
```text title="Resultat"
 socis | es_mouen
-------+----------
  1200 |      900
(1 row)
```

Afegir **un** node obliga a moure tres quartes parts de les dades. Els sistemes reals ho eviten: reparteixen en molts fragments fixos (per exemple, 1 024) i mouen fragments sencers, o fan servir dispersió **consistent**, que en mouria una quarta part.

### Calcular la disponibilitat

Cada servidor està disponible el 99 % del temps, i les fallades són independents:

| Disseny | Càlcul | Disponibilitat | Aturada a l'any |
| --- | --- | --- | --- |
| Un servidor | 0,99 | 99 % | 3,7 dies |
| Aplicació **i** base, tots dos necessaris | 0,99 × 0,99 | 98,01 % | 7,3 dies |
| Dues bases, amb una n'hi ha prou | 1 − 0,01² | 99,99 % | 53 min |

En **sèrie**, empitjora; en **paral·lel**, millora. L'última fila suposa que el canvi és instantani i que les fallades són independents. Si tots dos servidors són al mateix endoll, no ho són.

### Assaig d'una caiguda

| Hora | Fet | Responsable |
| --- | --- | --- |
| 10:00 | S'avisa i es mira l'endarreriment: 0 bytes | A |
| 10:02 | S'atura el primari de cop | A |
| 10:02:40 | Salta l'alarma | — |
| 10:05 | Es confirma que és el servidor i no la xarxa; s'**aïlla** | B |
| 10:06 | S'ascendeix la rèplica | B |
| 10:09 | Les aplicacions apunten al nou | A |
| 10:11 | Comprovació: es pot llegir i escriure | Tots dos |

RTO mesurat: **9 minuts**, dels quals l'ascens en són menys d'un segon. La resta és adonar-se'n, decidir i redirigir. Aquí és on hi ha guany: alarma, procediment escrit i una adreça virtual.

## Exercicis resolts

??? example "1. Fragmenta"
    Una cadena de 40 botigues. Cada botiga consulta les seves vendes; la central, els totals del mes. Què fragmentes i com?

    **Horitzontal per llista** (botiga) la taula de vendes, i derivada les línies, al mateix node que la venda. Productes i preus, **replicats** a tots. Per a la central, un resum diari agregat en origen: que viatgin 40 files i no totes les vendes.

??? example "2. Síncrona o asíncrona?"
    a) Rèplica per a informes. b) Comptes d'un banc, dos centres a 5 km. c) Una rèplica a un altre continent per a desastres.

    a) **Asíncrona**: uns segons d'endarreriment no importen. b) **Síncrona**, amb dues rèpliques i `ANY 1`. c) **Asíncrona**: a 100 ms d'anada i tornada, la síncrona limitaria cada connexió a 10 confirmacions per segon. S'accepta un RPO de segons, i s'escriu.

??? example "3. Quòrum"
    Un clúster de cinc nodes es parteix: tres a un costat i dos a l'altre. Què fa cada part? I amb quatre nodes, dos i dos?

    Els **tres** tenen majoria i continuen; els dos deixen d'acceptar escriptures. Amb quatre, cap part té majoria (calen 3) i **tot s'atura**: quatre nodes toleren les mateixes caigudes que tres, i costen més.

??? example "4. El client que no veu la seva compra"
    Una persona compra, la pàgina següent llegeix de la rèplica i diu «no tens comandes». Passa un cop de cada cent. Solucions?

    És l'**endarreriment**: a vegades la lectura arriba abans que el canvi. 1. Llegir del **primari** durant uns segons després d'escriure. 2. Desar la posició del registre de l'escriptura i esperar que la rèplica hi arribi; PostgreSQL 19 té una ordre per a això, `WAIT FOR LSN`. 3. Mostrar la confirmació amb les dades que ja té l'aplicació, sense tornar a consultar.

## Preguntes de repàs

??? question "Fragmentar i replicar: quin dona disponibilitat?"
    Replicar. Fragmentar reparteix les dades; si cau un node, falten les seves.

??? question "Quines tres condicions ha de complir una fragmentació?"
    Completesa, reconstrucció i disjunció.

??? question "Homogènia o heterogènia: PostgreSQL a Barcelona i MariaDB a Girona?"
    Heterogènia.

??? question "Què passa si el coordinador cau entre les dues fases de 2PC?"
    Els nodes preparats esperen, amb els bloquejos posats, fins que torna o fins que algú decideix a mà.

??? question "Replicació síncrona o asíncrona per a transferències bancàries entre dos edificis del mateix campus?"
    Síncrona: no es pot perdre cap operació, i la latència és petita. Millor amb dues rèpliques, perquè la caiguda d'una no aturi el primari.

??? question "Per què un clúster de dos nodes no pot decidir sol?"
    Perquè, si deixen de veure's, cap dels dos té majoria.
