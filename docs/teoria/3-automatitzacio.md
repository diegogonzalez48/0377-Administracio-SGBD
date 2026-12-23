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
