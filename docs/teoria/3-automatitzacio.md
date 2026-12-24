# 3. Automatització de tasques: construcció de guions d'administració

<!-- base: biblioteca -->

!!! abstract "Resultat d'aprenentatge"
    **RA4.** Automatitza tasques d'administració del gestor descrivint-les i utilitzant guions de sentències.

    A la pràctica: [Guia del laboratori · A5](../a5-automatitzacio.md). Les variables i les estructures de control bàsiques són a la
    [teoria de 0372, bloc 6](https://diegogonzalez48.github.io/0372-Gestio-bases-dades/teoria/6-guions/).

## 3.1 Eines per a la creació de guions: procediments d'execució

### Per què automatitzar

| Motiu | Explicació |
| --- | --- |
| **Repetible** | Sempre igual, sense passos oblidats |
| **Rastre** | El guió diu què es fa; el registre, què s'ha fet |
| **Horari** | De nit, sense ningú |
| **Revisable** | Un altre el pot llegir i corregir abans d'executar-lo |

També multiplica els errors: un guió dolent espatlla mil taules tan de pressa com un de bo les arregla. Per això porta límits, proves i avisos.

### Eines

| Per a | Eines |
| --- | --- |
| Escriure | Editor amb ressaltat d'SQL, DBeaver, pgAdmin, SSMS |
| Executar | Clients de consola: `psql`, `mariadb`, `sqlcmd`, `sqlplus` |
| Combinar amb el sistema | Bash, PowerShell, Python |
| Versionar | Git |
| Desplegar canvis d'esquema | Migracions numerades (Flyway, Liquibase) |
| Moltes màquines alhora | Ansible |

### Maneres d'executar

| Mètode | Exemple | Quan |
| --- | --- | --- |
| Interactiu | Línia a línia | Explorar |
| Fitxer | `psql -f guio.sql` | Tasques puntuals repetibles |
| Bloc anònim | `DO $$ … $$` | Lògica que no cal desar |
| **Rutina desada** | `CALL procediment()` | Lògica que es reutilitza o necessita permisos propis |
| Planificada | Temporitzador, agent | Manteniment |
| Per esdeveniment | Disparador | Reaccionar a un canvi |

### Procediments i funcions

| | Procediment | Funció |
| --- | --- | --- |
| Es crida | `CALL p()` | Dins d'una expressió: `SELECT f()` |
| Torna | Res, o paràmetres de sortida | Un valor o una taula |
| Pot confirmar transaccions | Sí (PostgreSQL, des de la versió 11) | No |

<!-- prova: pg -->
```sql title="PostgreSQL"
CREATE FUNCTION dies_fora(p_prestec INTEGER, p_avui DATE) RETURNS INTEGER
LANGUAGE plpgsql STABLE AS $$
DECLARE
    v_dies INTEGER;
BEGIN
    SELECT COALESCE(retorn, p_avui) - sortida INTO v_dies
    FROM prestecs WHERE id = p_prestec;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'No hi ha cap préstec %', p_prestec;
    END IF;
    RETURN v_dies;
END $$;

SELECT id, dies_fora(id, DATE '2026-03-31') AS dies FROM prestecs WHERE retorn IS NULL ORDER BY id;
```

<!-- sortida -->
```text title="Resultat"
 id | dies
----+------
  4 |   44
  6 |   19
(2 rows)
```

=== "MariaDB"

    <!-- prova: ma -->
    ```sql
    DELIMITER //
    CREATE FUNCTION dies_fora(p_prestec INT, p_avui DATE) RETURNS INT READS SQL DATA
    BEGIN
        DECLARE v_dies INT;
        SELECT DATEDIFF(COALESCE(retorn, p_avui), sortida) INTO v_dies
        FROM prestecs WHERE id = p_prestec;
        RETURN v_dies;
    END //
    DELIMITER ;
    SELECT id, dies_fora(id, '2026-03-31') AS dies FROM prestecs WHERE retorn IS NULL;
    ```

### Paràmetres

`IN` (entrada, el valor per defecte), `OUT` (sortida) i `INOUT`. Es validen al principi: valors nuls, rangs, existència.

### Permisos d'execució

Una rutina es pot executar amb els drets de qui la **crida** (*invoker*) o de qui l'ha **creat** (*definer*). El segon cas és l'equivalent a `sudo` per a una sola operació: útil i perillós. Ha de fer
una cosa concreta, validar les entrades i no construir SQL enganxant textos.

### Estructures de control

| Estructura | PL/pgSQL | MariaDB |
| --- | --- | --- |
| Condició | `IF … ELSIF … END IF` | `IF … ELSEIF … END IF` |
| Selecció | `CASE … END CASE` | `CASE … END CASE` |
| Bucle amb condició | `WHILE … LOOP … END LOOP` | `WHILE … DO … END WHILE` |
| Bucle sense condició | `LOOP … EXIT WHEN … END LOOP` | `LOOP … LEAVE … END LOOP`, `REPEAT … UNTIL` |
| Recórrer files | `FOR fila IN SELECT … LOOP` | Cursor, o `FOR fila IN (SELECT …) DO` |

Un **cursor** recorre el resultat fila a fila. És lent comparat amb una sentència que tracta tot el conjunt: només quan cada fila necessita un tractament diferent.

## 3.2 Planificació de tasques d'administració mitjançant guions

### Tasques habituals

| Tasca | Freqüència típica |
| --- | --- |
| Còpies i arxiu del registre | Contínua o diària |
| Prova de restauració | Mensual |
| Estadístiques i neteja | Contínua (automàtica) o nocturna |
| Purga de dades vençudes | Diària |
| Comprovació d'integritat | Setmanal |
| Revisió de comptes i permisos | Trimestral |
| Informe de creixement | Mensual |

### Planificadors

| Planificador | On viu | Punts forts | Límits |
| --- | --- | --- | --- |
| `cron` | Sistema | Universal | Si el servidor estava apagat, no s'executa |
| **Temporitzador de systemd** | Sistema | Registre, dependències, execució pendent | Només Linux |
| Programador de tasques | Windows | Gràfic | |
| Planificador d'esdeveniments | MariaDB, MySQL | No surt del motor | Registre pobre |
| `pg_cron` | Extensió de PostgreSQL | SQL i historial | Cal instal·lar-la |
| SQL Server Agent | SQL Server | Passos, alertes i historial | No és a l'edició *Express* |

La sintaxi de `cron` són cinc camps: minut, hora, dia del mes, mes i dia de la setmana. `15 3 * * 1` és cada dilluns a les 3.15.

### Què ha de tenir una tasca desatesa

1. **Compte propi** amb el mínim de permisos.
2. **Credencials** fora del guió.
3. **Codi de sortida** diferent de zero si falla.
4. **Registre** amb data, durada i files tractades.
5. **Avís** si falla, i també si fa massa que no s'executa.
6. **Bloqueig** perquè no se'n solapin dues.
7. **Idempotència**: repetir-la no fa mal.
8. **Temps màxim**.

Tria una hora de poca activitat, que no coincideixi amb la còpia, i vigila el canvi d'hora: les 2.30 poden no existir o passar dues vegades.

## 3.3 Esdeveniments

Un **esdeveniment** és un fet que pot engegar codi. N'hi ha de dues menes:

| Mena | Exemples | Mecanisme |
| --- | --- | --- |
| **De temps** | Cada nit; d'aquí a una hora | Planificador |
| **De dades** | `INSERT`, `UPDATE`, `DELETE`, `TRUNCATE` | Disparador |
| **D'estructura** | `CREATE`, `ALTER`, `DROP` | *Event trigger* (PostgreSQL), disparadors de DDL (SQL Server, Oracle) |
| **De sistema** | Connexió, arrencada | *Event trigger* `login` (PostgreSQL 17 i posteriors), `init_connect` (MariaDB) |

A MariaDB i MySQL, la paraula *event* és un objecte concret: una tasca planificada.

<!-- prova: ma -->
```sql title="MariaDB"
CREATE TABLE prestecs_antics LIKE prestecs;

DELIMITER //
CREATE EVENT arxiva_prestecs
ON SCHEDULE EVERY 1 MONTH STARTS '2027-01-01 04:00:00'
ON COMPLETION PRESERVE
DO BEGIN
    START TRANSACTION;
    INSERT INTO prestecs_antics SELECT * FROM prestecs WHERE retorn < CURRENT_DATE - INTERVAL 2 YEAR;
    DELETE FROM prestecs WHERE retorn < CURRENT_DATE - INTERVAL 2 YEAR;
    COMMIT;
END //
DELIMITER ;

ALTER EVENT arxiva_prestecs DISABLE;
DROP EVENT arxiva_prestecs;
```

Només s'executen si `event_scheduler` és `ON`.

## 3.4 Disparadors

Un **disparador** (*trigger*) és codi associat a una taula que el motor executa automàticament quan hi passa un esdeveniment.

### Elements

| Element | Opcions |
| --- | --- |
| **Moment** | `BEFORE`, `AFTER`, `INSTEAD OF` (sobre vistes) |
| **Esdeveniment** | `INSERT`, `UPDATE [OF columnes]`, `DELETE` |
| **Nivell** | Per fila o per sentència |
| **Condició** | `WHEN (…)` |
| **Acció** | El codi |

| Esdeveniment | `OLD` | `NEW` |
| --- | --- | --- |
| `INSERT` | — | La fila nova |
| `UPDATE` | Abans | Després |
| `DELETE` | La fila esborrada | — |

### Usos

| Ús | Moment |
| --- | --- |
| Normalitzar un valor abans de desar-lo | `BEFORE` |
| Impedir una operació | `BEFORE` |
| Auditoria | `AFTER` |
| Mantenir un total calculat | `AFTER` |
| Fer actualitzable una vista complexa | `INSTEAD OF` |

Un exemplar no es pot prestar si encara és fora. Cap `CHECK` no ho pot expressar, perquè depèn d'altres files:

<!-- prova: pg -->
```sql title="PostgreSQL: dues peces, la funció i el disparador"
CREATE FUNCTION comprova_disponible() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    PERFORM 1 FROM llibres WHERE id = NEW.llibre_id FOR UPDATE;      -- que no ho facin dos alhora
    IF EXISTS (SELECT 1 FROM prestecs WHERE llibre_id = NEW.llibre_id AND retorn IS NULL) THEN
        RAISE EXCEPTION 'El llibre % encara no s''ha tornat', NEW.llibre_id;
    END IF;
    RETURN NEW;
END $$;

CREATE TRIGGER llibre_disponible BEFORE INSERT ON prestecs
FOR EACH ROW EXECUTE FUNCTION comprova_disponible();
```

<!-- prova: pg falla=P0001 -->
```sql title="Ha de fallar: el llibre 3 és fora"
INSERT INTO prestecs VALUES (7, 3, 4, '2026-04-01', NULL);
```

=== "MariaDB: tot en una ordre"

    <!-- prova: ma -->
    ```sql
    DELIMITER //
    CREATE TRIGGER llibre_disponible BEFORE INSERT ON prestecs FOR EACH ROW
    BEGIN
        IF EXISTS (SELECT 1 FROM prestecs WHERE llibre_id = NEW.llibre_id AND retorn IS NULL) THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'El llibre encara no ha tornat';
        END IF;
    END //
    DELIMITER ;
    ```

    <!-- prova: ma falla=1644 -->
    ```sql
    INSERT INTO prestecs VALUES (7, 3, 4, '2026-04-01', NULL);
    ```

En aquest cas concret, PostgreSQL ho resol millor amb un **índex únic parcial**: `CREATE UNIQUE INDEX ON prestecs (llibre_id) WHERE retorn IS NULL`. Menys codi i sense problemes de concurrència. Abans
d'escriure un disparador, busca si hi ha una restricció que ho faci.

### Avantatges i inconvenients

| A favor | En contra |
| --- | --- |
| Es compleix vingui d'on vingui el canvi | Invisible per a qui programa |
| A la mateixa transacció | Alenteix cada operació |
| Centralitza la regla | Cadenes i recursivitat difícils de seguir |

### Gestionar-los

`DROP TRIGGER`; `ALTER TABLE … DISABLE TRIGGER nom` (PostgreSQL), per exemple en una càrrega massiva, i **tornar-lo a activar**. Per llistar-los: `information_schema.triggers`.

## 3.5 Excepcions

Una **excepció** és un error que interromp l'execució normal. Sense tractar-la, el bloc s'atura i la transacció es desfà: sovint, el més correcte.

| Acció | PL/pgSQL | MariaDB |
| --- | --- | --- |
| Llançar | `RAISE EXCEPTION '…'` | `SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = '…'` |
| Capturar | `EXCEPTION WHEN unique_violation THEN …` | `DECLARE EXIT HANDLER FOR SQLSTATE '23000' …` |
| Tornar a llançar | `RAISE;` | `RESIGNAL;` |
| Avisar sense aturar | `RAISE NOTICE`, `RAISE WARNING` | `SIGNAL SQLSTATE '01000'` |
| Codi i text | `SQLSTATE`, `SQLERRM` | `GET DIAGNOSTICS CONDITION 1 …` |

<!-- prova: pg -->
```sql title="PostgreSQL: registrar els errors d'un lot i continuar"
CREATE TABLE errors_carrega (moment TIMESTAMPTZ DEFAULT now(), fila INTEGER, codi TEXT, missatge TEXT);

DO $$
DECLARE
    v_fila RECORD;
BEGIN
    FOR v_fila IN SELECT * FROM (VALUES (5, 'Nil Bosch', 'nil@example.org'), (6, 'Ada Pi', 'berta@example.org')) AS t (id, nom, correu) LOOP
        BEGIN
            INSERT INTO socis VALUES (v_fila.id, v_fila.nom, v_fila.correu, '2026-04-01', NULL);
        EXCEPTION WHEN unique_violation THEN
            INSERT INTO errors_carrega (fila, codi, missatge) VALUES (v_fila.id, SQLSTATE, SQLERRM);
        END;
    END LOOP;
END $$;

SELECT fila, codi FROM errors_carrega;
```

<!-- sortida -->
```text title="Resultat: una fila ha entrat i l'altra ha quedat anotada"
 fila | codi
------+-------
    6 | 23505
(1 row)
```

A PostgreSQL, un bloc amb `EXCEPTION` crea un punt de retorn: en entrar al tractament, el que ha fet **aquell bloc** ja s'ha desfet.

=== "MariaDB: tot o res"

    <!-- prova: ma -->
    ```sql
    DELIMITER //
    CREATE PROCEDURE torna_llibre(p_prestec INT, p_data DATE)
    BEGIN
        DECLARE EXIT HANDLER FOR SQLEXCEPTION
        BEGIN
            ROLLBACK;
            RESIGNAL;                       -- el qui ha cridat ho ha de saber
        END;
        START TRANSACTION;
        UPDATE prestecs SET retorn = p_data WHERE id = p_prestec AND retorn IS NULL;
        IF ROW_COUNT() = 0 THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Préstec inexistent o ja tornat';
        END IF;
        COMMIT;
    END //
    DELIMITER ;
    CALL torna_llibre(4, '2026-04-02');
    ```

    <!-- prova: ma falla=1644 -->
    ```sql
    CALL torna_llibre(4, '2026-04-02');
    ```

### Bones pràctiques

- Captura només els errors que **saps** tractar; `WHEN OTHERS THEN NULL` amaga fallades.
- El missatge ha de dir què i amb quines dades, sense informació sensible.
- El que ha fallat ha de deixar un codi de sortida que el planificador vegi.

## Complements

### Integritat i consistència

| Mesura | Com |
| --- | --- |
| Atomicitat | Tot el guió en una transacció, o trossos que es puguin repetir |
| Precondicions | Comprovar abans de tocar |
| Postcondicions | Comptar files i comparar amb l'esperat |
| Restriccions declaratives | Primer `CHECK`, `UNIQUE` i claus; després, codi |
| Ordre fix de les taules | Evita interbloquejos |
| Còpia prèvia | Abans d'un canvi massiu |

### El codi de la base també és codi

Va a un repositori, es revisa, es prova amb dades inventades i es desplega primer en un entorn de proves. Un canvi fet directament a producció es perd el dia que es restaura una còpia.

## Aprofundiment

### Auditoria: qui, què, quan i com era abans

<!-- prova: pg -->
```sql title="PostgreSQL: una sola funció per a qualsevol taula"
CREATE TABLE auditoria (
    id     BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    moment TIMESTAMPTZ NOT NULL DEFAULT now(),
    qui    TEXT NOT NULL DEFAULT session_user,
    taula  TEXT NOT NULL,
    accio  TEXT NOT NULL,
    abans  JSONB,
    despres JSONB
);

CREATE FUNCTION audita() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
BEGIN
    INSERT INTO auditoria (taula, accio, abans, despres)
    VALUES (TG_TABLE_NAME, TG_OP,
            CASE WHEN TG_OP <> 'INSERT' THEN to_jsonb(OLD) END,
            CASE WHEN TG_OP <> 'DELETE' THEN to_jsonb(NEW) END);
    RETURN NULL;                                  -- en un AFTER, el valor no es fa servir
END $$;

CREATE TRIGGER audita_llibres AFTER INSERT OR UPDATE OR DELETE ON llibres
FOR EACH ROW EXECUTE FUNCTION audita();
```

<!-- prova: pg -->
```sql title="Un canvi, i què ha quedat"
UPDATE llibres SET preu = 30 WHERE id = 2;
SELECT accio, abans->>'preu' AS abans, despres->>'preu' AS despres FROM auditoria;
```

<!-- sortida -->
```text title="Resultat"
 accio  | abans | despres
--------+-------+---------
 UPDATE | 28.00 | 30.00
(1 row)
```

- `session_user` i no `current_user`: dins d'una funció `SECURITY DEFINER`, el segon seria el propietari.
- Ningú que faci canvis ha de poder escriure ni esborrar a `auditoria`: per això la funció és `SECURITY DEFINER`.
- Desa **dades personals** si la taula en té: també necessita un termini d'esborrat.
- Si l'aplicació es connecta sempre amb el mateix compte, `qui` serà sempre l'aplicació. Cal que passi la persona amb `SET app.usuari`.

### Disparador per fila o per sentència

Un `UPDATE` de 200 000 files amb un disparador **per fila** l'executa 200 000 vegades. Per sentència, una:

<!-- prova: pg -->
```sql title="Per sentència, amb una taula de transició"
CREATE TABLE resum_canvis (moment TIMESTAMPTZ DEFAULT now(), files INTEGER, diferencia NUMERIC);
CREATE FUNCTION resumeix() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO resum_canvis (files, diferencia)
    SELECT COUNT(*), SUM(n.preu - v.preu) FROM noves n JOIN velles v ON v.id = n.id;
    RETURN NULL;
END $$;
CREATE TRIGGER resumeix_preus AFTER UPDATE ON llibres
REFERENCING OLD TABLE AS velles NEW TABLE AS noves
FOR EACH STATEMENT EXECUTE FUNCTION resumeix();

UPDATE llibres SET preu = preu + 1 WHERE preu IS NOT NULL;
SELECT files, diferencia FROM resum_canvis;
```

<!-- sortida -->
```text title="Resultat"
 files | diferencia
-------+------------
     6 |       6.00
(1 row)
```

### Purga per lots

Esborrar milions de files d'una tirada bloqueja, omple el registre i, si falla al final, s'ha de repetir tot. Per lots:

<!-- prova: pg -->
```sql title="Un procediment pot confirmar a cada volta"
CREATE TABLE registre_acces AS SELECT g AS id, DATE '2025-01-01' + g % 700 AS dia FROM generate_series(1, 5000) g;

CREATE PROCEDURE purga(p_abans DATE, p_lot INTEGER) LANGUAGE plpgsql AS $$
DECLARE
    v_n INTEGER; v_total INTEGER := 0; v_lots INTEGER := 0;
BEGIN
    IF p_abans > DATE '2026-12-24' - 365 THEN                -- en real, CURRENT_DATE
        RAISE EXCEPTION 'No es pot purgar res de l''últim any (%)', p_abans;
    END IF;
    LOOP
        DELETE FROM registre_acces WHERE id IN (SELECT id FROM registre_acces WHERE dia < p_abans LIMIT p_lot);
        GET DIAGNOSTICS v_n = ROW_COUNT;
        EXIT WHEN v_n = 0;
        COMMIT;
        v_total := v_total + v_n; v_lots := v_lots + 1;
    END LOOP;
    RAISE NOTICE '% files en % lots', v_total, v_lots;
END $$;

CALL purga('2025-07-01', 500);
SELECT COUNT(*) AS queden, MIN(dia) AS primera FROM registre_acces;
```

<!-- sortida -->
```text title="Resultat"
 queden |  primera
--------+------------
   3633 | 2025-07-01
(1 row)
```

<!-- prova: pg falla=P0001 -->
```sql title="La barrera de seguretat: una data equivocada no esborra res"
CALL purga('2027-01-01', 500);
```

Una purga és l'automatització més perillosa que hi ha. El límit de l'últim any és **dins** del procediment: qui la cridi no se'l pot saltar.

### Esborrar, o deixar caure la partició

| Manera de treure les dades antigues d'una taula d'un milió de files | Temps |
| --- | --- |
| `DELETE` de sis mesos, unes 248 000 files | 96 ms, i el fitxer no s'encongeix |
| Separar i eliminar la **partició** d'un any sencer | **7 ms** |

Si una taula es purga per data, es parteix per data des del principi.

### El guió nocturn, amb avís d'absència

```bash title="manteniment.sh"
#!/usr/bin/env bash
set -euo pipefail
exec 9>/run/lock/manteniment.lock; flock -n 9 || exit 75          # n'hi ha un altre en marxa
inici=$SECONDS
sql() { psql -X -v ON_ERROR_STOP=1 -At -d biblioteca -c "$1"; }

PGOPTIONS='-c statement_timeout=30min' sql "CALL purga(CURRENT_DATE - 730, 5000)"      # sola: fa COMMIT a cada lot
sql "SELECT format('oberta fa %s: %s', now() - xact_start, usename) FROM pg_stat_activity WHERE xact_start < now() - interval '1 hour'"
sql "INSERT INTO tasques (nom, durada) VALUES ('manteniment', $((SECONDS - inici)))"
```

Si `CALL` anés dins del mateix `-c` que una altra ordre, totes dues serien una sola transacció i el `COMMIT` del procediment fallaria amb *invalid transaction termination*.

```sql title="A l'eina de monitoratge: han passat més de 26 hores?"
SELECT now() - MAX(acabada) > INTERVAL '26 hours' AS alarma FROM tasques WHERE nom = 'manteniment';
```

Avisar només quan falla no n'hi ha prou: si el servidor de tasques és apagat, no falla res i **tampoc** no es fa res. L'alarma mira quan va ser l'última vegada que **va anar bé**.

### Els errors que un disparador amaga

| Situació | Què passa |
| --- | --- |
| Un `BEFORE` que torna `NULL` | L'operació es **cancel·la** sense cap error |
| Falta `RETURN NEW` | Error: *control reached end of trigger procedure without RETURN* |
| `AFTER` que modifica la mateixa taula | Es torna a disparar a si mateix |
| Desactivat per a una càrrega i no reactivat | Les regles deixen de complir-se, i ningú ho nota |
| Dos disparadors al mateix moment | A PostgreSQL, per ordre **alfabètic** del nom |

## Exercicis resolts

??? example "1. Quin mecanisme?"
    a) Un correu ha de quedar sempre en minúscules. b) Cada diumenge, refrescar un resum. c) Impedir que un sou baixi. d) Que un codi postal tingui cinc xifres. e) Avisar per missatge quan un llibre torna.

    a) Disparador `BEFORE`, o una columna generada. b) **Temporitzador**. c) Disparador `BEFORE UPDATE`. d) `CHECK`. e) L'aplicació, o un procés que llegeixi una cua: **mai** enviar missatges des d'un disparador, perquè si la transacció es desfà, el missatge ja ha sortit.

??? example "2. Escriu el disparador"
    Un sou no pot baixar.

    <!-- prova: pg -->
    ```sql
    CREATE TABLE personal (id INTEGER PRIMARY KEY, sou NUMERIC(8,2) NOT NULL);
    INSERT INTO personal VALUES (1, 1800);
    CREATE FUNCTION sou_no_baixa() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        RAISE EXCEPTION 'El sou de % no pot passar de % a %', OLD.id, OLD.sou, NEW.sou;
    END $$;
    CREATE TRIGGER sou_no_baixa BEFORE UPDATE OF sou ON personal
    FOR EACH ROW WHEN (NEW.sou < OLD.sou) EXECUTE FUNCTION sou_no_baixa();
    UPDATE personal SET sou = 1900 WHERE id = 1;
    ```

    <!-- prova: pg falla=P0001 -->
    ```sql
    UPDATE personal SET sou = 1700 WHERE id = 1;
    ```

    La condició és a la clàusula `WHEN`: la funció només s'executa quan cal. Queda un forat: eliminar la fila i tornar-la a crear.

??? example "3. Troba els problemes"
    `0 2 * * * mysqldump -u root -pSecret biblio > /tmp/copia.sql`

    1. Contrasenya a la línia d'ordres, visible amb `ps`. 2. Compte `root`. 3. `/tmp` és llegible per tothom i es buida. 4. Cada nit **trepitja** l'anterior. 5. Si falla, deixa un fitxer buit i esborra el bo. 6. Ningú se n'assabenta. 7. És al mateix servidor. 8. Sense `--single-transaction`, bloqueja o és incoherent.

??? example "4. S'han solapat"
    Una tasca horària triga normalment 10 minuts. Un dia en triga 80 i tot va cada cop més lent. Explica-ho i arregla-ho.

    A les 11 h comença la segona mentre la primera encara dura; competeixen pel disc i totes dues van més lentes; a les 12 h, tres. Cal un **bloqueig** (`flock`, o `pg_try_advisory_lock` dins de la base), un **temps màxim** i una alarma de durada. I després, mirar per què va trigar 80 minuts.

## Preguntes de repàs

??? question "Procediment o funció: calcular els dies que un llibre fa que és fora?"
    Funció: torna un valor i es pot fer servir dins d'un `SELECT`.

??? question "Quines files hi ha a `OLD` i a `NEW` en un `DELETE`?"
    `OLD` té la fila esborrada; `NEW` no existeix.

??? question "Què passa si un disparador `AFTER INSERT` llança un error?"
    Es desfà tota la sentència, l'`INSERT` inclòs.

??? question "Quin avantatge té un temporitzador de systemd sobre `cron`?"
    Desa el resultat al registre del sistema, sap si ha fallat, pot llançar un avís i pot executar la tasca que s'ha perdut amb l'equip apagat.

??? question "Una tasca ha de ser idempotent. Què vol dir?"
    Que executar-la dues vegades deixa el mateix resultat que executar-la una.
