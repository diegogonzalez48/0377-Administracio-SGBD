# 1. Instal·lació i configuració d'un SGBD

<!-- base: biblioteca -->
<!-- rols: bibliotecari -->

!!! abstract "Resultats d'aprenentatge"
    **RA1.** Implanta sistemes gestors de bases de dades analitzant les característiques i ajustant-se als requeriments del sistema.

    **RA2.** Configura el sistema gestor de bases de dades interpretant-ne les especificacions tècniques i els requisits d'explotació.

    A la pràctica: guia del laboratori, [A1](../a1-installacio.md) i [A2](../a2-configuracio.md).

## 1.1 Funcions del SGBD. Components. Tipus

Un **sistema gestor de bases de dades** (SGBD) és el programari que crea, manté i controla l'accés a bases de dades. Es posa entre les aplicacions i els fitxers.

### Funcions

| Funció | Què vol dir | Llenguatge |
| --- | --- | --- |
| **Definició** | Descriure les dades: taules, tipus, restriccions | DDL (`CREATE`, `ALTER`, `DROP`) |
| **Manipulació** | Consultar i modificar | DML (`SELECT`, `INSERT`, `UPDATE`, `DELETE`) |
| **Control** | Permisos i transaccions | DCL (`GRANT`, `REVOKE`) i TCL (`COMMIT`, `ROLLBACK`) |

Per fer-ho ha de garantir integritat, concurrència, recuperació després d'una fallada, seguretat i independència entre les dades i les aplicacions.

### Components

| Component | Què fa |
| --- | --- |
| **Gestor de connexions** | Accepta clients, els autentica i els assigna un procés o un fil |
| **Analitzador** (*parser*) | Comprova la sintaxi, els noms i els permisos |
| **Optimitzador** | Tria el pla d'execució amb menys cost |
| **Executor** | Executa el pla |
| **Gestor de transaccions i bloquejos** | Garanteix ACID amb diversos usuaris alhora |
| **Gestor de memòria cau** | Manté a la RAM les pàgines que es fan servir |
| **Gestor d'emmagatzematge** | Llegeix i escriu pàgines al disc |
| **Gestor de recuperació** | Escriu el registre de transaccions i refà la base després d'un tall |
| **Diccionari de dades** | Guarda la descripció de tot |
| **Utilitats** | Còpies, càrrega, monitoratge, client |

El camí d'una consulta: connexió → anàlisi → optimització → execució, amb les pàgines que surten de la memòria cau o, si no hi són, del disc.

### Persones

L'**administrador** (DBA) instal·la, configura, protegeix, fa còpies i optimitza. El **dissenyador** defineix l'esquema. Els **desenvolupadors** hi connecten aplicacions. Els **usuaris finals**
fan servir aquestes aplicacions, sovint sense saber que hi ha una base al darrere.

### Tipus

| Criteri | Tipus |
| --- | --- |
| Model de dades | Relacional, documental, clau-valor, columnar, de grafs, vectorial. Avui molts en combinen (*multimodel*) |
| Nombre d'usuaris | Monousuari (SQLite, Access) o multiusuari |
| Distribució | Centralitzat o distribuït |
| Llicència | Lliure o propietari |
| Ús | Transaccional (**OLTP**: moltes operacions petites) o analític (**OLAP**: poques i enormes) |
| Desplegament | Servidor propi, incrustat dins de l'aplicació o servei gestionat al núvol |

En un **servei gestionat** el proveïdor instal·la, apedaça i fa còpies. L'esquema, els permisos, les dades i el cost continuen sent responsabilitat teva.

## 1.2 Arquitectura del SGBD. Arquitectura ANSI/SPARC

### Els tres nivells

L'arquitectura **ANSI/SPARC** (1975) separa el que veu cada usuari de com es desen les dades:

```text
   Usuari A        Usuari B        Usuari C
      │               │               │
  ┌───▼────┐      ┌───▼────┐      ┌───▼────┐
  │ Vista 1│      │ Vista 2│      │ Vista 3│     NIVELL EXTERN
  └───┬────┘      └───┬────┘      └───┬────┘
      └───────────────┼───────────────┘          ← correspondència externa/conceptual
              ┌───────▼────────┐
              │    Esquema     │                 NIVELL CONCEPTUAL
              │   conceptual   │
              └───────┬────────┘
                      │                          ← correspondència conceptual/interna
              ┌───────▼────────┐
              │ Esquema intern │                 NIVELL INTERN
              └───────┬────────┘
                    Disc
```

| Nivell | Descriu | En un SGBD relacional |
| --- | --- | --- |
| **Extern** | La part que interessa a cada grup d'usuaris | Vistes |
| **Conceptual** | Totes les dades i relacions, sense detalls físics | Taules i restriccions |
| **Intern** | Com es desen | Fitxers, pàgines, índexs, particions |

### Independència de les dades

- **Independència física**: es pot canviar el nivell intern (afegir un índex, moure fitxers) sense tocar taules ni aplicacions.
- **Independència lògica**: es pot canviar l'esquema conceptual (afegir una columna) sense tocar les aplicacions que no la fan servir. És més difícil: les vistes hi ajuden.

### Arquitectura d'un servidor real

| Part | Què és |
| --- | --- |
| **Instància** | Els processos i la memòria d'un servidor en marxa |
| **Base de dades** | Els fitxers al disc |
| **Memòria compartida** | La memòria cau de pàgines i la del registre |
| **Processos de fons** | Escriuen pàgines, el registre, i fan neteja i punts de control |

La instància i la base són coses diferents: la instància mor en aturar el servei; la base es queda al disc.

| | PostgreSQL | MariaDB | Oracle | SQL Server |
| --- | --- | --- | --- | --- |
| Per connexió | Un procés | Un fil (o un grup de fils) | Un procés o fil | Fils d'un grup |
| Memòria cau | `shared_buffers` | *Buffer pool* d'InnoDB | *Buffer cache* (SGA) | *Buffer pool* |
| Registre | WAL | *Redo log* d'InnoDB i registre binari | *Redo log* | *Transaction log* |
| Jerarquia | Clúster → base → esquema → taula | Servidor → base → taula | Instància → esquema → taula | Instància → base → esquema → taula |

Compte amb el nom: a PostgreSQL, un **clúster** és un conjunt de bases gestionades per una instància, no un grup de servidors.

### Escriure primer al registre

[![Un procés per connexió, memòria compartida, i el registre que s'escriu abans que les dades](../assets/images/servidor-per-dins.svg){ width="800" loading=lazy }](../assets/images/servidor-per-dins.svg)

Quan es confirma una transacció, el motor escriu **primer** el canvi al registre (*write-ahead logging*), que és seqüencial i ràpid, i més tard actualitza les pàgines. De tant en tant fa un
**punt de control**: porta al disc tot el que era pendent. Si hi ha un tall, en arrencar refà el registre des de l'últim punt de control. D'aquí surt la **durabilitat**.

## 1.3 SGBD propietaris i lliures

| SGBD | Llicència | Característiques |
| --- | --- | --- |
| **PostgreSQL** | Lliure, tipus BSD | Molt fidel a l'estàndard, extensible (PostGIS, pgvector); el desenvolupa una comunitat |
| **MariaDB** | Lliure, GPL | Bifurcació de MySQL (2009); diversos motors d'emmagatzematge |
| **MySQL** | Doble: GPL i comercial (Oracle) | Molt estès en aplicacions web |
| **SQLite** | Domini públic | Incrustat, sense servidor; en mòbils i navegadors |
| **Oracle Database** | Propietària | Grans empreses; moltes opcions, que es paguen a part |
| **SQL Server** | Propietària | Integrat amb Windows, Active Directory i Azure; també a Linux |
| **Db2** | Propietària | Entorns IBM |

### Avantatges i inconvenients

| | Lliure | Propietari |
| --- | --- | --- |
| Cost de llicència | Cap | Per nucli, per usuari o per subscripció |
| Suport | Comunitat, o contractat a empreses | Del fabricant, amb contracte |
| Canviar de proveïdor | Fàcil | Difícil: dependència (*vendor lock-in*) |
| Codi | Es pot auditar | Tancat |
| Eines | Moltes, de procedència diversa | Integrades |

El **cost total** inclou llicències, maquinari, formació, hores d'administració i migracions. Lliure no vol dir gratis, ni propietari vol dir millor suport.

### Com triar

1. **Què demana l'aplicació**: si només admet un motor, ja està decidit.
2. **Llicència i cost total**.
3. **Data de fi de suport** de la versió i política de versions: cada quant surt una versió principal i quants anys rep pedaços.
4. **Coneixements** de l'equip.
5. **Requisits**: volum, disponibilitat, compliment legal, on han de residir les dades.
6. **Sortida**: com exportaries les dades si volguessis marxar?

## 1.4 Instal·lació i configuració d'un SGBD. Paràmetres rellevants

### Abans d'instal·lar

| Recurs | Per què importa |
| --- | --- |
| **RAM** | És el que més s'hi nota: les dades actives hi haurien de cabre |
| **Disc** | Latència més que capacitat. SSD o NVMe; dades, registre i còpies, separats si es pot |
| **CPU** | Una consulta normal fa servir un nucli; més nuclis, més consultes alhora |
| **Xarxa** | A prop de l'aplicació: moltes consultes petites pateixen la latència |
| **Sistema operatiu** | Amb suport vigent i actualitzat |

L'espai es calcula amb: mida de les dades × creixement previst + índexs (sovint tant com les dades) + registre + marge per a manteniment.

### Programari necessari

Servidor, client, biblioteques o controladors (ODBC, JDBC) per a les aplicacions, eines gràfiques i, segons el cas, extensions i eines de còpia. S'instal·la només el que cal: menys paquets, menys
vulnerabilitats.

### Formes d'instal·lació

| Forma | Avantatge | Inconvenient |
| --- | --- | --- |
| Paquets de la distribució | Pedaços integrats amb el sistema | Una sola versió principal |
| Repositori del fabricant | Versions noves | Cal afegir-ne la clau i refiar-se'n |
| Contenidor | Reproduïble; diverses versions | Cal declarar bé els volums |
| Instal·lador gràfic (Windows) | Senzill | Costa de repetir igual |
| Compilar el codi | Control total | Els pedaços són cosa teva |
| Servei gestionat | Sense manteniment del sistema | Cost, menys control |

En tots els casos: **origen verificat** (signatura o resum), registre del que s'ha fet i comprovació final.

### Fases

1. Comprovar requisits i triar versió.
2. Instal·lar des d'una font verificada.
3. Crear o localitzar la instància i el directori de dades.
4. Assegurar els comptes d'administració.
5. Ajustar paràmetres.
6. Provar: servei, connexió, escriptura, reinici.
7. Documentar i fer la primera còpia.

### Inici i aturada

Un SGBD s'engega com a servei del sistema. En arrencar: llegeix la configuració, reserva memòria, comprova si la darrera aturada va ser neta, **recupera** si cal i accepta connexions.

| Aturada | Efecte |
| --- | --- |
| Normal | Espera que els clients es desconnectin |
| Ràpida | Desfà les transaccions obertes i tanca bé |
| Immediata | Talla; la propera arrencada haurà de recuperar |

### Grups de paràmetres

Connexions, memòria, registre i durabilitat, xifratge, registre d'activitat, i idioma i zona horària. El detall és a l'[apartat 1.6](#16-configuracio-dels-parametres-rellevants).

## 1.5 Instal·lació d'un SGBD de dues capes

En una arquitectura de **dues capes** (*client-servidor*), el client parla directament amb el servidor de bases de dades.

| Arquitectura | Peces | Exemple |
| --- | --- | --- |
| Una capa | Tot en un equip | SQLite, Access |
| **Dues capes** | Client ↔ SGBD | DBeaver o un programa de gestió que es connecta al servidor |
| Tres capes | Client ↔ servidor d'aplicacions ↔ SGBD | Una web |

En dues capes, cada equip client necessita el controlador, arribar al port i un compte. En tres capes, només hi arriba el servidor d'aplicacions: **menys superfície exposada**, i per això és el
més habitual avui.

### Passos

1. **Servidor**: instal·lar, fer que escolti a la interfície correcta, obrir el port només a les adreces necessàries.
2. **Compte** per a cada client o aplicació, amb els permisos justos.
3. **Client**: eina o controlador, dades de connexió (servidor, port, base, usuari) i certificat de l'autoritat.
4. **Prova** des del client, i prova que des d'un altre lloc **no** es pot.

### Cadenes de connexió

| Format | Exemple |
| --- | --- |
| URI de PostgreSQL | `postgresql://lector@bd.example.org:5432/biblioteca?sslmode=verify-full` |
| JDBC de MariaDB | `jdbc:mariadb://bd.example.org:3306/biblioteca?sslMode=verify-full` |

La contrasenya no s'hi escriu mai: la cadena acaba en registres, historials i repositoris.

### Autenticació i xifratge

| Mètode | Com funciona |
| --- | --- |
| Contrasenya amb repte (SCRAM) | No viatja la contrasenya; al servidor se'n desa un resum amb sal |
| Usuari del sistema operatiu | Per a connexions locals |
| Certificat de client | Sense contrasenya |
| Kerberos / Active Directory | Identitat del domini |

El trànsit s'ha de xifrar amb **TLS**, i el client ha de comprovar el certificat i el nom del servidor. Xifrar sense comprovar no protegeix d'un intermediari.

## 1.6 Configuració dels paràmetres rellevants

| Paràmetre | PostgreSQL | MariaDB |
| --- | --- | --- |
| Adreça d'escolta | `listen_addresses` | `bind-address` |
| Port | `port` (5432) | `port` (3306) |
| Màxim de connexions | `max_connections` | `max_connections` |
| Consulta massa llarga | `statement_timeout` | `max_statement_time` |
| Connexió inactiva | `idle_session_timeout` | `wait_timeout` |
| Memòria cau | `shared_buffers` | `innodb_buffer_pool_size` |
| Memòria per ordenar | `work_mem` | `sort_buffer_size` |
| Durabilitat | `synchronous_commit` | `innodb_flush_log_at_trx_commit` |
| Registre de consultes lentes | `log_min_duration_statement` | `slow_query_log`, `long_query_time` |
| Codificació | Per base, en crear-la | `character_set_server` |

### Nivells

Un mateix paràmetre es pot fixar a més d'un lloc. Guanya el més concret: **sessió** > **usuari** > **base** > **fitxer de configuració** > valor per defecte.

<!-- prova: pg -->
```sql title="PostgreSQL"
CREATE ROLE bibliotecari LOGIN;
ALTER ROLE bibliotecari SET statement_timeout = '15s';    -- cada cop que entri
SET work_mem = '32MB';                                    -- només aquesta sessió
SHOW work_mem;
```

<!-- sortida -->
```text title="Resultat"
 work_mem
----------
 32MB
(1 row)
```

A MariaDB, `SET SESSION` afecta la sessió i `SET GLOBAL`, el servidor fins que es reinicia. Perquè duri, s'ha d'escriure al fitxer.

Alguns canvis s'apliquen a l'instant, d'altres quan es recarrega la configuració i d'altres només quan es **reinicia**. Cal saber-ho abans de prometre una hora.

### Característiques per defecte de la base

- **Codificació**: UTF-8. A MariaDB, `utf8mb4`; l'antic `utf8` (`utf8mb3`) no hi cap tot.
- **Ordenació** (*collation*): decideix com s'ordena i si `a` = `A` = `à`. Es tria en crear la base; canviar-la després obliga a refer índexs.
- **Zona horària**: desar instants amb zona (`TIMESTAMPTZ`) i mostrar-los en l'hora local.
- **Motor d'emmagatzematge** (MariaDB, MySQL): **InnoDB** té transaccions, claus foranes i bloqueig per fila. MyISAM, no.

<!-- prova: ma -->
```sql title="MariaDB: quin motor té cada taula"
SELECT table_name, engine, table_collation
FROM information_schema.tables
WHERE table_schema = DATABASE();
```

## 1.7 Estructura del diccionari de dades

El **diccionari de dades** (o catàleg) és una base de dades sobre la base de dades: guarda les **metadades**.

| Conté | Exemples |
| --- | --- |
| Estructura | Bases, esquemes, taules, columnes, tipus |
| Restriccions | Claus, `CHECK` |
| Accés | Usuaris, rols, privilegis |
| Codi | Vistes, procediments, disparadors |
| Emmagatzematge | Fitxers, índexs, mides |
| Estadístiques | Nombre de files, distribució de valors; les fa servir l'optimitzador |

El manté el motor cada vegada que s'executa una ordre de DDL. És **de lectura**: no s'ha de modificar mai a mà.

| SGBD | On |
| --- | --- |
| Estàndard SQL | `information_schema` |
| PostgreSQL | `pg_catalog` (`pg_class`, `pg_attribute`, `pg_roles`…) |
| MariaDB, MySQL | `mysql`, `performance_schema`, `sys` |
| Oracle | Vistes `USER_…`, `ALL_…`, `DBA_…` i `V$…` |
| SQL Server | Esquema `sys` |

<!-- prova: pg -->
```sql title="Les claus foranes de la biblioteca (PostgreSQL)"
SELECT conrelid::regclass AS taula, conname AS restriccio, confrelid::regclass AS apunta_a
FROM pg_constraint
WHERE contype = 'f'
ORDER BY 1, 2;
```

<!-- sortida -->
```text title="Resultat"
  taula   |       restriccio        | apunta_a
----------+-------------------------+----------
 autories | autories_autor_id_fkey  | autors
 autories | autories_llibre_id_fkey | llibres
 socis    | socis_porta_id_fkey     | socis
 prestecs | prestecs_llibre_id_fkey | llibres
 prestecs | prestecs_soci_id_fkey   | socis
(5 rows)
```

`information_schema` és portable però incomplet: no diu res d'índexs ni de mides.

## 1.8 Fitxers LOG

La paraula *log* es fa servir per a dues coses molt diferents:

| | Registre de **transaccions** | Registre d'**activitat** |
| --- | --- | --- |
| Per a | El motor | Les persones |
| Conté | Cada canvi, en binari | Missatges de text |
| Serveix per | Recuperar, replicar, restaurar a un moment | Diagnosticar, auditar |
| Si l'esborres | **Perds la base** | Perds el rastre |
| Noms | WAL, *redo log*, *transaction log* | *Error log*, *slow query log* |

MariaDB té, a més, el **registre binari** (*binlog*): canvis confirmats, per replicar i per restaurar a un moment concret.

### Registres d'activitat

| Tipus | Què hi ha |
| --- | --- |
| D'errors | Arrencada, aturada, fallades |
| De connexions | Qui entra, d'on i qui és rebutjat |
| De consultes lentes | Les que passen d'un temps |
| General | Totes les consultes: només uns minuts, per diagnosticar |
| D'auditoria | Qui ha fet què sobre quines dades |

### Llegir un missatge

Un missatge té data, procés, usuari i base, **gravetat**, codi i text. El codi **SQLSTATE** són cinc caràcters de l'estàndard, i els dos primers en diuen la classe:

| Classe | Vol dir | Exemple |
| --- | --- | --- |
| `08` | Problema de connexió | `08006` |
| `23` | Violació d'una restricció | `23505`, valor repetit |
| `28` | Autenticació | `28P01`, contrasenya incorrecta |
| `42` | Sintaxi o permisos | `42501`, sense privilegi |
| `53` | Falten recursos | `53300`, massa connexions |

### Bones pràctiques

Rotació i límit de mida, hora sincronitzada (NTP), enviament a un altre servidor perquè un atacant no l'esborri, i **cap contrasenya ni dada personal** innecessària a dins.

## Complements

### Documentar

La documentació d'una instal·lació ha de permetre que una altra persona la **repeteixi** i la **desfaci**: versions, origen, fitxers canviats, paràmetres amb el motiu, comptes creats (sense
contrasenyes), proves i incidències. Si els passos són en un guió o en una eina com Ansible, la documentació no queda desfasada.

### Resoldre incidències

1. **Reproduir** i delimitar: li passa a tothom? des de quan? què ha canviat?
2. Llegir el **registre del servidor**, no només el missatge del client.
3. Una **hipòtesi** i un sol canvi.
4. Comprovar, i desfer si no era això.
5. Anotar causa i solució.

| Símptoma | Causes habituals |
| --- | --- |
| No arrenca | Port ocupat, permisos, error de configuració, disc ple |
| Arrenca i no s'hi pot connectar | Adreça d'escolta, tallafocs, regles d'accés |
| Es connecta i no troba la taula | Una altra base o esquema |

### Actualitzar

Les versions **menors** corregeixen errors i són segures: s'apliquen aviat. Les **principals** canvien el format intern: cal una migració provada, amb còpia i pla de tornada.

## Aprofundiment

### Llegir una política de versions

Situació a finals de 2026:

| Versió de PostgreSQL | Publicada | Rep pedaços fins a |
| --- | --- | --- |
| 14 | Setembre de 2021 | **S'ha acabat** el 12/11/2026 |
| 16 | Setembre de 2023 | Novembre de 2028 |
| **18** (la dels exemples) | Setembre de 2025 | Novembre de 2030 |
| 19 | 19/11/2026 | Novembre de 2031 |

- Cada versió principal té **cinc anys**. Una de nova cada any.
- Triar la més nova el mes que surt no sol convenir: les extensions i les eines triguen a adaptar-s'hi. Triar-ne una a la qual li queda un any obliga a migrar de seguida.
- El número petit importa: passar de 18.6 a 18.7 no canvia res del format i **corregeix vulnerabilitats**. S'aplica al cap de pocs dies, després de provar-ho.

### Què costa cada connexió

Consultes molt curtes contra un servidor de dos nuclis, amb `pgbench`:

| Clients alhora | Consultes per segon | Temps mitjà |
| --- | --- | --- |
| 2 | **81 800** | 0,02 ms |
| 8 | 52 500 | 0,15 ms |
| 50 | 41 700 | 1,20 ms |
| 8, obrint una connexió **nova** per consulta | **455** | — |

Dues lliçons:

1. Més clients que nuclis no fa anar més de pressa: el rendiment **baixa**. Pujar `max_connections` a 1 000 no és una millora.
2. Obrir una connexió costa més de cent vegades la consulta. Les aplicacions les **reutilitzen**, amb un agrupador propi o amb PgBouncer.

### La memòria, amb números

Ordenar dos milions de files:

| `work_mem` | Com ho fa | Temps |
| --- | --- | --- |
| 1 MB | `external merge  Disk: 72352kB` | 1,20 s |
| 256 MB | `quicksort  Memory: 158527kB` | 0,99 s |

Un 17 % més ràpid, amb un disc molt ràpid. Sembla poc guany per al risc: `work_mem` es reserva **per operació i per connexió**. Amb 100 connexions i dues ordenacions cadascuna, 256 MB voldrien dir 51 GB, i el sistema mataria el servidor. Es deixa baix en general i es puja **només** a la sessió de l'informe que ho necessita.

Punt de partida per a un servidor dedicat de 16 GB:

| Paràmetre | Valor | Per què |
| --- | --- | --- |
| `shared_buffers` | 4 GB | Una quarta part de la RAM |
| `effective_cache_size` | 12 GB | Informa l'optimitzador; no reserva res |
| `work_mem` | 16 MB | 100 connexions × 16 MB = 1,6 GB |
| `maintenance_work_mem` | 512 MB | Crear índexs i neteja |
| `max_connections` | 100 | Amb un agrupador al davant |

Són valors per començar a mesurar, no la resposta.

### Durabilitat: què es guanya i què s'arrisca

Mil altes, cadascuna confirmada:

| Configuració | Temps | Si es talla el corrent |
| --- | --- | --- |
| `synchronous_commit = on` | 0,23 s | No es perd res confirmat |
| `synchronous_commit = off` | 0,12 s | Es poden perdre els últims instants; la base queda **sana** |
| `fsync = off` | — | La base pot quedar **inservible** |

El primer canvi pot tenir sentit en una taula de visites. L'últim, mai amb dades que importin.

### No arrenca: quatre missatges

| Missatge | Què passa | Solució |
| --- | --- | --- |
| `lock file … already exists` · `Is another postmaster running?` | N'hi ha un altre en marxa, o acaba de morir | Mirar el procés abans d'esborrar res |
| `could not bind IPv4 address … Address already in use` | Port ocupat | `ss -ltnp` |
| `data directory … has invalid permissions` | Massa oberts | `700`, i propietari `postgres` |
| `FATAL: could not write to file … No space left on device` | Disc ple | Alliberar espai **fora** de `pg_wal` |

I quan arrenca i no hi puc entrar, el missatge del client ja diu on mirar:

| Client | Vol dir |
| --- | --- |
| `Connection refused` | Hi arribes, i ningú escolta: aturat o `listen_addresses` |
| `Connection timed out` | Un tallafoc es menja els paquets |
| `no pg_hba.conf entry for host…` | Escolta, i no hi ha cap regla per a tu |
| `password authentication failed` | Regla correcta, contrasenya no. També surt si l'usuari **no existeix** |

### El diccionari contesta preguntes

<!-- prova: pg -->
```sql title="Claus foranes sense índex: PostgreSQL no els crea sols"
SELECT c.conrelid::regclass AS taula, a.attname AS columna
FROM pg_constraint c
JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = c.conkey[1]
WHERE c.contype = 'f'
  AND NOT EXISTS (SELECT 1 FROM pg_index i WHERE i.indrelid = c.conrelid AND i.indkey[0] = c.conkey[1])
ORDER BY 1, 2;
```

<!-- sortida -->
```text title="Resultat"
  taula   |  columna
----------+-----------
 autories | autor_id
 socis    | porta_id
 prestecs | llibre_id
 prestecs | soci_id
(4 rows)
```

Cada una d'aquestes columnes farà llegir la taula sencera en una composició o en esborrar el registre apuntat. `autories.llibre_id` no hi surt perquè és la primera columna de la clau primària.

## Exercicis resolts

??? example "1. Dimensiona l'espai"
    Una base de 40 GB de dades creix un 25 % l'any. Els índexs ocupen el 60 % de les dades. Quant disc cal per a tres anys?

    Dades: 40 × 1,25³ = **78 GB**. Índexs: 47 GB. Suma: 125 GB. Registre i temporals: uns 20 GB. Marge del 30 % per a manteniment: (125 + 20) × 1,3 = **189 GB** → un volum de 200 GB. Les **còpies**, a part i en un altre servidor.

??? example "2. Quin nivell guanya?"
    `statement_timeout` val 0 al fitxer, `30s` a la base, `15s` a l'usuari. La sessió no hi toca. Quant val? I si el DBA el canvia al fitxer a `5s` i recarrega?

    **15 s**: l'usuari guanya la base, i la base el fitxer. El canvi del fitxer **no hi té cap efecte** per a aquest usuari. És una causa habitual de «ho he canviat i no fa cas»: es mira amb `SELECT name, setting, source FROM pg_settings`.

??? example "3. Tria el SGBD"
    a) Una app de mòbil que ha de funcionar sense connexió. b) Un programa de gestió que només admet SQL Server. c) Una web nova d'una cooperativa, amb mapes de socis i poc pressupost.

    a) **SQLite**. b) **SQL Server**; per a una base petita, l'edició Express, que és gratuïta i té límits de mida i de memòria. c) **PostgreSQL**, amb PostGIS.

??? example "4. El disc de `pg_wal` és ple"
    El servidor s'ha aturat. `pg_wal` ocupa 180 GB. Un company proposa `rm pg_wal/*`. Què fas?

    **No**: es perdria la base. Primer, espai: ampliar el volum o treure altres fitxers. Després, la causa. Gairebé sempre és una de tres: `archive_command` que falla, una **ranura de replicació** d'una rèplica que ja no existeix (`pg_replication_slots`), o `wal_keep_size` massa gran. Quan es corregeix, el motor elimina el registre sobrant **ell sol**.

## Preguntes de repàs

??? question "Quins tres nivells té ANSI/SPARC i què guanyem separant-los?"
    Extern, conceptual i intern. Guanyem independència: canviar com es desen les dades, o ampliar l'esquema, sense refer les aplicacions.

??? question "Quina diferència hi ha entre instància i base de dades?"
    La instància són processos i memòria; la base, fitxers. La instància desapareix en aturar el servei.

??? question "Per què el registre de transaccions s'escriu abans que les dades?"
    Perquè, si hi ha un tall, es pugui refer tot el que estava confirmat. A més, escriure seguit és més ràpid.

??? question "Per què dues capes exposen més que tres?"
    Perquè tots els equips client han d'arribar al port de la base. Amb tres capes, només hi arriba el servidor d'aplicacions.

??? question "Tens el disc ple i un directori `pg_wal` enorme. Què fas i què no?"
    No l'esborres. Busques per què creix (rèplica aturada, arxivat que falla), alliberes espai en un altre lloc o amplies el disc.
