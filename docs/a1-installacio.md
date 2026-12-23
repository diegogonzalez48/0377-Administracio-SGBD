# A1 · Instal·lació de l'SGBD

> **RA1.** Implanta sistemes gestors de bases de dades analitzant les característiques i ajustant-se als requeriments del sistema.

!!! tip "Teoria general"
    Aquesta pàgina explica com es treballa al laboratori. La teoria completa, amb els títols del currículum, és a
    [1. Instal·lació i configuració d'un SGBD](teoria/1-installacio.md).

!!! abstract "A1 · Instal·lació de l'SGBD (6 h, setmanes 15–17)"
    - **Pt1** Servidor instal·lat, verificat i documentat, amb la tria raonada i dues avaries resoltes.
    - **Q1** Qüestionari d'instal·lació. La prova **Pe1** (setmana 22) també avalua el RA1.

`empresa.lab` té la base de dades en un contenidor de proves. Vol passar-la a un servidor propi, i te'n fas càrrec.

## 1. Triar el motor

| Pregunta | PostgreSQL 18 | MariaDB 11.8 LTS | SQL Server 2025 | Oracle Database |
| --- | --- | --- | --- | --- |
| Llicència | Lliure (PostgreSQL) | Lliure (GPL v2) | Propietària; *Express* gratuïta amb límits | Propietària; *Free* amb límits |
| Fi de suport de la versió | 14/11/2030 | 4/6/2028 | Consulta-la al fabricant | Consulta-la al fabricant |
| Sistema | Linux, Windows, macOS | Linux, Windows | Windows, Linux | Linux, Windows i altres |
| Punt fort | SQL complet, extensions | Senzill, habitual en webs | Entorn Microsoft | Grans empreses |

La **data de fi de suport** és tan important com el preu: un motor sense pedaços en un servidor amb dades personals és un problema de seguretat. Mira-la
sempre a la [política de versions](https://www.postgresql.org/support/versioning/) i anota-la.

Raona la tria amb una frase per criteri: llicència, suport, coneixements de l'equip, què demana l'aplicació i cost total.

## 2. Comprovar els requisits

```bash
$ lsb_release -ds; nproc; free -h; df -h; lsblk
```

| Recurs | Mínim per a la pràctica | Què mirar en un servidor real |
| --- | --- | --- |
| CPU | 1 nucli | Quantes consultes alhora |
| RAM | 2 GB | Que hi càpiguen les dades que es fan servir sovint |
| Disc | 5 GB lliures a `/var/lib` | SSD, espai per créixer i el registre de transaccions |
| Sistema | Ubuntu 26.04 LTS | Suport vigent |

## 3. Instal·lar PostgreSQL

Primer mira **què** instal·laràs i d'on ve:

```bash
$ sudo apt update
$ apt policy postgresql-18
$ sudo apt install postgresql
```

`apt` comprova la signatura de cada paquet. El paquet crea l'usuari de sistema `postgres`, un **clúster** (una instància amb les seves bases) que es diu `main` i
l'engega.

```bash
$ pg_lsclusters
Ver Cluster Port Status Owner    Data directory              Log file
18  main    5432 online postgres /var/lib/postgresql/18/main /var/log/postgresql/postgresql-18-main.log
```

??? info "I si vull una altra versió?"
    Ubuntu porta una sola versió principal i li posa els pedaços. Per a una altra, el projecte PostgreSQL té un
    [repositori propi](https://www.postgresql.org/download/linux/ubuntu/). El paquet `postgresql-common` porta un guió que l'afegeix amb la clau verificada:
    `sudo /usr/share/postgresql-common/pgdg/apt.postgresql.org.sh`. No facis mai `curl … | sudo bash` d'una pàgina qualsevol.

### Què hi ha i on

| Què | PostgreSQL a Ubuntu | MariaDB a Ubuntu |
| --- | --- | --- |
| Configuració | `/etc/postgresql/18/main/` | `/etc/mysql/mariadb.conf.d/` |
| Dades | `/var/lib/postgresql/18/main/` | El que digui `SELECT @@datadir;` |
| Registre | `/var/log/postgresql/` | `journalctl -u mariadb` |
| Servei | `postgresql@18-main` | `mariadb` |
| Port | 5432 | 3306 |
| Procés | `postgres`, un per connexió | `mariadbd`, un fil per connexió |

Dins del directori de dades: `base/` (les bases), `pg_wal/` (el registre de transaccions) i `global/` (els catàlegs comuns). **No s'hi toca res a mà.**

!!! warning "`systemctl status postgresql` pot enganyar"
    `postgresql.service` és un servei buit que en crida un per clúster. Surt `active (exited)` encara que el clúster estigui caigut. Mira sempre el
    concret: `systemctl status postgresql@18-main`, o `pg_lsclusters`.

## 4. Primera connexió

```bash
$ sudo -u postgres psql
postgres=# SELECT version();
postgres=# \l
postgres=# \q
```

No ha demanat contrasenya: el mètode `peer` comprova que l'usuari **de Linux** i el de la base es diuen igual. Ho veurem a l'[A2](a2-configuracio.md).

## 5. Instal·lar MariaDB

```bash
$ sudo apt install mariadb-server
$ sudo mariadb -e "SELECT VERSION(), @@datadir, @@port, @@bind_address\G"
$ sudo mariadb-secure-installation
```

`mariadb-secure-installation` treu els usuaris anònims, la base de proves i l'accés remot de `root`. En una instal·lació nova d'Ubuntu gairebé tot ja hi està;
passa-l'hi igualment i anota què ha canviat.

En acabar, compara els dos motors: quants processos tenen (`ps -ef --forest`), on escriuen i què fa cadascun quan l'atures.

## 6. I en un contenidor?

| | Paquets del sistema | Contenidor |
| --- | --- | --- |
| Pedaços | `apt upgrade` | Imatge nova i recrear |
| Dades | `/var/lib/…` | Un volum que has de declarar **tu** |
| Diverses versions alhora | Incòmode | Fàcil |
| Ajustos del sistema operatiu | Directes | Depenen de l'amfitrió |
| Habitual a | Servidors dedicats | Desenvolupament, proves, aplicacions empaquetades |

Cap dels dos no és «més segur» per si sol. El que mata bases de dades en contenidors és oblidar el volum.

## 7. El diccionari de dades

El motor guarda en taules tot el que sap: quines taules hi ha, de qui són, quines columnes tenen. Es consulta amb SQL.

<!-- base: empresa -->
<!-- prova: pg -->
```sql title="information_schema: estàndard"
SELECT table_name, column_name, data_type
FROM information_schema.columns
WHERE table_schema = 'public' AND table_name = 'departaments'
ORDER BY ordinal_position;
```

<!-- sortida -->
```text title="Resultat"
  table_name  | column_name |     data_type
--------------+-------------+-------------------
 departaments | id          | integer
 departaments | nom         | character varying
 departaments | pressupost  | numeric
(3 rows)
```

| Vull saber | `psql` | SQL |
| --- | --- | --- |
| Bases | `\l` | `SELECT datname FROM pg_database;` |
| Taules | `\dt` | `information_schema.tables` |
| Mida d'una taula | `\dt+` | `pg_total_relation_size('empleats')` |
| Ajustos i on s'han posat | `\dconfig` | `SELECT name, setting, source FROM pg_settings;` |

A MariaDB, `information_schema` també hi és, i hi ha `SHOW TABLES`, `SHOW CREATE TABLE` i `SHOW VARIABLES`.

## 8. Llegir els registres

```bash
$ sudo tail -f /var/log/postgresql/postgresql-18-main.log
$ journalctl -u postgresql@18-main --since "10 min ago"
$ journalctl -u mariadb -p warning
```

Cada línia porta la data, el procés, `usuari@base` i un **nivell**:

| Nivell | Vol dir |
| --- | --- |
| `LOG` | Informació de funcionament |
| `WARNING` | Compte, però continua |
| `ERROR` | Ha fallat aquesta ordre |
| `FATAL` | S'ha tancat aquesta connexió, o el servidor no pot arrencar |
| `PANIC` | Ha caigut tot el servidor |

## 9. Avaries d'instal·lació

Mètode: **què diu el registre** → una hipòtesi → un canvi → comprovar. Un canvi cada vegada.

=== "Port ocupat"

    ```text
    Error: Port conflict: another instance is already running on /var/run/postgresql with port 5432
    ```
    `sudo ss -ltnp 'sport = :5432'` diu qui el té. Atura'l, o canvia `port` a `postgresql.conf`.

=== "Permisos del directori de dades"

    ```text
    FATAL:  data directory "/var/lib/postgresql/18/main" has invalid permissions
    DETAIL:  Permissions should be u=rwx (0700) or u=rwx,g=rx (0750).
    ```
    Algú ha fet un `chmod` de més. `sudo chmod 700 /var/lib/postgresql/18/main`. El motor es nega a arrencar per protegir les dades: és una bona
    decisió.

=== "Error a la configuració"

    ```text
    LOG:  unrecognized configuration parameter "max_conexions" in file "…/conf.d/20-prova.conf" line 1
    FATAL:  configuration file "…/conf.d/20-prova.conf" contains errors
    ```
    El missatge diu el fitxer i la línia.

=== "Disc ple"

    `No space left on device`. `df -h` i `sudo du -xsh /var/lib/postgresql/18/main/*`. **No esborris res de `pg_wal`**: perdries la base. Fes lloc en un
    altre lloc o amplia el disc.

## 10. Comprovació

| Comprovo | Amb |
| --- | --- |
| El servei funciona i arrencarà sol | `systemctl is-active postgresql@18-main`; reinicia la MV i torna-hi |
| Només escolta en local | `ss -ltn` mostra `127.0.0.1:5432` |
| Accepta connexions | `pg_isready` |
| Escriu i llegeix | Crear una base, una taula i una fila; esborrar-ho |
| La versió és la prevista | `SELECT version();` |

**Pt1:** la tria raonada; requisits comprovats; instal·lació dels dos motors pas a pas, de manera que una altra persona la pugui repetir; taula de fitxers i
ports; les cinc comprovacions; les dues avaries amb la línia del registre que t'ha donat la pista; resum en anglès de la documentació consultada.

## Autoavaluació

??? question "`systemctl status postgresql` diu `active`, però ningú no es pot connectar. Per què?"
    Aquest servei només n'agrupa d'altres. Mira `postgresql@18-main` o `pg_lsclusters`.

??? question "Per què el motor no arrenca si el directori de dades és llegible per tothom?"
    Perquè qualsevol usuari del sistema podria llegir els fitxers i saltar-se tots els permisos de la base.

??? question "Quina diferència hi ha entre `ERROR` i `FATAL`?"
    `ERROR` atura una ordre; la connexió continua. `FATAL` tanca la connexió o impedeix arrencar.

??? question "Pots esborrar fitxers de `pg_wal` quan el disc és ple?"
    No. És el registre de transaccions: sense ell, la base pot quedar irrecuperable.

## Criteris d'avaluació treballats

| Criteri | Apartat |
| --- | --- |
| 1a Reconeix la utilitat i funció de cadascun dels elements d'un sistema gestor de bases de dades. | 3, 7 |
| 1b Analitza les característiques dels principals sistemes gestors de bases de dades. | 1 |
| 1c* Selecciona el sistema gestor de bases de dades, tenint en compte la llicència i la data de fi de suport. | 1 |
| 1d Identifica el programari necessari per dur a terme la instal·lació. | 3, 5, 6 |
| 1e Verifica el compliment dels requisits de maquinari. | 2 |
| 1f Instal·la sistemes gestors de bases de dades. | 3–5 |
| 1g Documenta el procés d'instal·lació. | 10 i [registre de canvis](laboratori.md) |
| 1h Interpreta la informació subministrada pels missatges d'error i fitxers de registre. | 8, 9 |
| 1i Soluciona les incidències de la instal·lació. | 9 |
| 1j Verifica el funcionament del sistema gestor de bases de dades. | 10 |
| 1k* Interpreta documentació professional en llengua anglesa. | 3, 10 |
