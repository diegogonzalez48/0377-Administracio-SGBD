# A2 · Configuració i connexions segures

> **RA2.** Configura el sistema gestor de bases de dades interpretant-ne les especificacions tècniques i els requisits d'explotació.

!!! tip "Teoria general"
    Aquesta pàgina explica com es treballa al laboratori. La teoria completa, amb els títols del currículum, és a
    [1. Instal·lació i configuració d'un SGBD](teoria/1-installacio.md) (1.4 a 1.6).

!!! abstract "A2 · Configuració i connexions segures (4 h, setmanes 18–19)"
    - **Pt2** Accés remot limitat a una adreça i xifrat, amb els límits de connexió i les proves de rebuig.
    - **Q2** Qüestionari de configuració. La prova **Pe1** (setmana 22) també avalua el RA2.

Ara `bd01` només es deixa fer servir des de dins. Hi has de poder entrar des de `admin01`, i **ningú més**.

## 1. Engegar i aturar

```bash
$ sudo systemctl restart postgresql@18-main    # talla totes les connexions
$ sudo systemctl reload postgresql@18-main     # rellegeix la configuració, sense tallar
```

| Mode d'aturada | Què fa | Quan |
| --- | --- | --- |
| *smart* | Espera que tothom marxi | Gairebé mai: pot no acabar |
| ***fast*** | Desfà les transaccions obertes i tanca bé | El normal; és el que fa systemd |
| *immediate* | Talla en sec, com un tall de corrent | Emergències |

Després d'un tall, el motor es **recupera sol**: rellegeix el registre de transaccions, refà el que estava confirmat i descarta la resta. Per això un
`kill -9` no perd dades confirmades, però pot fer que l'arrencada següent trigui. Prova-ho: `sudo pkill -9 -u postgres`, engega i busca
`automatic recovery in progress` al registre.

## 2. On es configura

No toquis `postgresql.conf`: posa els teus canvis en un fitxer a part. Es veu què és teu i es desfà esborrant-lo.

```ini title="/etc/postgresql/18/main/conf.d/10-empresa.conf"
listen_addresses = 'localhost,10.10.10.31'
max_connections = 60
idle_in_transaction_session_timeout = '5min'
log_connections = 'authentication,authorization'
timezone = 'Europe/Madrid'
```

Cada paràmetre té un **context** que diu quan s'aplica:

<!-- prova: pg -->
```sql
SELECT name, context
FROM pg_settings
WHERE name IN ('listen_addresses', 'max_connections', 'ssl', 'work_mem')
ORDER BY name;
```

<!-- sortida -->
```text title="Resultat"
       name       |  context
------------------+------------
 listen_addresses | postmaster
 max_connections  | postmaster
 ssl              | sighup
 work_mem         | user
(4 rows)
```

| Context | Vol dir |
| --- | --- |
| `postmaster` | Cal **reiniciar** |
| `sighup` | N'hi ha prou amb `reload` |
| `user` | Cada sessió el pot canviar, i es pot fixar per a un rol o una base |

`SELECT * FROM pg_file_settings WHERE error IS NOT NULL;` troba errors **abans** de reiniciar. I `pending_restart` a `pg_settings` diu què falta aplicar.

A MariaDB és un fitxer `.cnf` a `/etc/mysql/mariadb.conf.d/`, amb un número alt perquè es llegeixi al final (`90-empresa.cnf`), sota `[mariadbd]`.

## 3. Comptes d'administració

`postgres` és el superusuari: se salta tots els permisos. S'ha de quedar **dins del servidor**, sense contrasenya i amb `peer`. Per administrar des de fora, un
compte propi:

```sql title="PostgreSQL"
CREATE ROLE admin_bd LOGIN CREATEDB CREATEROLE;
\password admin_bd
```

`\password` demana la contrasenya i n'envia només el resum. Si l'escrius dins d'un `CREATE ROLE … PASSWORD '…'`, pot quedar a l'historial i als registres.

=== "PostgreSQL"

    - Contrasenyes amb `scram-sha-256` (ja és el valor per defecte).
    - Cap línia `trust` a `pg_hba.conf`.
    - Qui té `SUPERUSER`? `\du`.

=== "MariaDB"

    - `root` entra només amb `sudo mariadb` (`unix_socket`).
    - Cap usuari anònim ni `root@'%'`: `SELECT user, host, plugin FROM mysql.user;`.
    - Un administrador amb nom: `CREATE USER 'admin_bd'@'10.10.10.50' IDENTIFIED BY '********' REQUIRE SSL;`

## 4. Obrir la xarxa: quatre portes

| Porta | On | Què hi poses |
| --- | --- | --- |
| 1. On escolta | `listen_addresses` | La IP del servidor, no `*` |
| 2. Tallafocs | `ufw` | Només l'adreça que hi ha d'arribar |
| 3. Qui, a quina base i des d'on | `pg_hba.conf` | Una línia per cas |
| 4. Amb què s'identifica i com viatja | Mètode i TLS | `scram-sha-256` i `hostssl` |

```bash title="Porta 2"
$ sudo ufw allow OpenSSH
$ sudo ufw allow from 10.10.10.50 to 10.10.10.31 port 5432 proto tcp
$ sudo ufw enable
```

```text title="Porta 3: /etc/postgresql/18/main/pg_hba.conf. Mana la PRIMERA línia que coincideix"
# tipus    base     usuari     adreça            mètode
local      all      postgres                     peer
hostssl    empresa  admin_bd   10.10.10.50/32    scram-sha-256
host       all      all        all               reject
```

`hostssl` només accepta connexions xifrades. L'última línia no és necessària, perquè el que no coincideix es rebutja igualment, però deixa clara la intenció.
Comprova el fitxer abans de recarregar:

```sql
SELECT line_number, type, database, user_name, address, auth_method, error FROM pg_hba_file_rules;
```

## 5. TLS amb el certificat del laboratori

Ubuntu activa TLS amb un certificat autosignat que no demostra res a ningú. Fes servir el de l'autoritat de certificació del laboratori
([0378, A2](https://diegogonzalez48.github.io/0378-Seguretat-alta-disponibilitat/)), amb el nom `bd01.empresa.lab`:

```bash
$ sudo install -o postgres -g postgres -m 600 bd01.key /etc/postgresql/18/main/bd01.key
$ sudo install -o postgres -g postgres -m 644 bd01.crt /etc/postgresql/18/main/bd01.crt
```

```ini title="Afegeix a 10-empresa.conf"
ssl_cert_file = '/etc/postgresql/18/main/bd01.crt'
ssl_key_file = '/etc/postgresql/18/main/bd01.key'
```

El client decideix fins a quin punt es refia:

| `sslmode` | Xifra | Comprova amb qui parla |
| --- | --- | --- |
| `prefer` (per defecte) | Si pot | No |
| `require` | Sí | No |
| **`verify-full`** | Sí | Sí: certificat i **nom** |

## 6. Els clients

```ini title="~/.pg_service.conf a admin01"
[bd01]
host=bd01.empresa.lab
dbname=empresa
user=admin_bd
sslmode=verify-full
sslrootcert=/home/tu/ca.crt
```

```bash
$ psql service=bd01 -c "SELECT ssl, version, cipher FROM pg_stat_ssl WHERE pid = pg_backend_pid()"
```

| Eina | On va la contrasenya | On va el TLS |
| --- | --- | --- |
| `psql` | `~/.pgpass`, amb permisos `600` | `pg_service.conf` |
| `mariadb` | `~/.my.cnf`, amb permisos `600` | `ssl-ca=` al mateix fitxer |
| DBeaver | El magatzem xifrat de DBeaver | Pestanya *SSL*: certificat de la CA i mode `verify-full` |
| pgAdmin | Contrasenya mestra | Pestanya *Parameters* |

Si no pots obrir el port, un túnel SSH: `ssh -L 5432:127.0.0.1:5432 bd01`, i connecta a `127.0.0.1`.

## 7. Diagnosticar un accés rebutjat

| Missatge | Porta que falla | Què mirar |
| --- | --- | --- |
| Es queda esperant | Tallafocs | `ufw status`; encaminament |
| `Connection refused` | Ningú escolta en aquesta adreça o port | `ss -ltn`, `listen_addresses` |
| `no pg_hba.conf entry for host …` | Cap línia coincideix | Usuari, base i adreça del missatge |
| `pg_hba.conf rejects connection for host … no encryption` | Ha caigut a la línia `reject` | Era `hostssl` i venia sense xifrar? |
| `password authentication failed` | Contrasenya, o l'usuari no existeix | El registre del **servidor** ho explica; el client, no |
| `server certificate for "bd01.empresa.lab" does not match host name "10.10.10.31"` | TLS | Connecta amb el nom, no amb la IP |
| `Peer authentication failed` | Connexió local amb un altre usuari de Linux | `sudo -u postgres` |

El servidor dona al client el mínim de detall, a propòsit. Al registre hi ha la línia exacta de `pg_hba.conf` que ha decidit:

```text
FATAL:  password authentication failed for user "admin_bd"
DETAIL:  Connection matched file "/etc/postgresql/18/main/pg_hba.conf" line 2: "hostssl  empresa  admin_bd …"
```

## 8. Límits de connexió

A PostgreSQL cada connexió és un procés amb la seva memòria. Un límit massa alt no dona més capacitat: fa que el servidor es quedi sense RAM.

<!-- rols: web_app -->
<!-- prova: pg -->
```sql title="Límits per a l'aplicació, no per a tothom"
CREATE ROLE web_app LOGIN CONNECTION LIMIT 20;
ALTER ROLE web_app SET statement_timeout = '30s';
ALTER ROLE web_app SET idle_in_transaction_session_timeout = '1min';
```

| Límit | PostgreSQL | MariaDB |
| --- | --- | --- |
| Connexions en total | `max_connections` | `max_connections` |
| Per compte | `CONNECTION LIMIT` | `MAX_USER_CONNECTIONS` |
| Consulta massa llarga | `statement_timeout` | `max_statement_time` |
| Connexió inactiva | `idle_session_timeout` | `wait_timeout` |
| Transacció oberta i oblidada | `idle_in_transaction_session_timeout` | `idle_transaction_timeout` |

Quan es passen: `FATAL: too many connections for role "web_app"` i `ERROR: canceling statement due to statement timeout`.

Si una aplicació necessita centenars de connexions, es posa al mig un **agrupador** (PgBouncer, MaxScale), que en reutilitza unes quantes.

## 9. Valors per defecte de les bases

<!-- prova: pg -->
```sql title="PostgreSQL: ordenació catalana per a una base nova"
CREATE TEMP TABLE noms (nom TEXT);
INSERT INTO noms VALUES ('Zoe'), ('Àngels'), ('Berta'), ('àvia');
SELECT string_agg(nom, ' ' ORDER BY nom COLLATE "C") AS per_codi,
       string_agg(nom, ' ' ORDER BY nom COLLATE "ca-x-icu") AS en_catala
FROM noms;
```

<!-- sortida -->
```text title="Resultat"
       per_codi        |       en_catala
-----------------------+-----------------------
 Berta Zoe Àngels àvia | Àngels àvia Berta Zoe
(1 row)
```

Codificació, ordenació i zona horària es decideixen **en crear** la base:

```sql
CREATE DATABASE botiga OWNER admin_bd TEMPLATE template0 LOCALE_PROVIDER icu ICU_LOCALE 'ca' LOCALE 'C.UTF-8';
```

A MariaDB, a més, es tria el **motor d'emmagatzematge** de cada taula: `InnoDB` per defecte, amb transaccions i claus foranes. `Aria` i `MyISAM` no en tenen, i
`MEMORY` perd les dades en reiniciar. Comprova-ho amb `SHOW ENGINES;`. Si no saps quin, InnoDB.

## 10. Comprovació

| Prova | Ha de passar |
| --- | --- |
| Des d'`admin01`, amb `verify-full` | Entra; `pg_stat_ssl` diu `TLSv1.3` |
| Des d'`admin01`, amb `sslmode=disable` | Rebutjat |
| Des d'una altra màquina | No hi arriba (tallafocs) |
| `admin_bd` a la base `postgres` | Rebutjat |
| `postgres` des de la xarxa | Rebutjat |

**Pt2:** les cinc proves amb la línia del registre de cadascuna; DBeaver connectat amb TLS verificat; els límits i la prova que n'activa un; el registre de
canvis complet; la mateixa configuració, resumida, a MariaDB.

## Autoavaluació

??? question "Has afegit una línia al final de `pg_hba.conf` i no fa res. Per què?"
    Perquè mana la primera que coincideix, i abans hi ha `reject` o una altra que ja decideix. També pot faltar el `reload`.

??? question "Per què `listen_addresses = '*'` no és una bona solució, encara que hi hagi tallafocs?"
    Perquè deixa tota la defensa en una sola porta. Si algú obre el tallafocs un moment, el servidor queda exposat a totes les xarxes.

??? question "`sslmode=require` xifra. Què li falta?"
    No comprova amb qui parla: algú al mig pot presentar el seu propi certificat.

??? question "L'aplicació dona `too many connections`. Puges `max_connections` a 1000?"
    No d'entrada. Mira si l'aplicació deixa connexions obertes, i pensa en un agrupador.

## Criteris d'avaluació treballats

| Criteri | Apartat |
| --- | --- |
| 2a Descriu les condicions d'inici i d'aturada del sistema gestor de bases de dades. | 1 |
| 2b Selecciona el motor de base de dades. | 9 |
| 2c Assegura els comptes d'administració. | 3 |
| 2d Configura les eines i el programari client del sistema gestor. | 6 |
| 2e* Configura la connectivitat en xarxa del sistema gestor, limitada a les adreces autoritzades i xifrada amb TLS. | 4, 5, 7 |
| 2f Defineix les característiques per defecte de la base de dades. | 9 |
| 2g Defineix els paràmetres relatius a les connexions: temps d'espera, nombre màxim de connexions, entre d'altres. | 8 |
| 2h Documenta el procés de configuració. | 2, 10 |
