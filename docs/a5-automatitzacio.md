# A5 · Automatització i disparadors

<!-- base: empresa -->
<!-- rols: neteja suport -->

> **RA4.** Automatitza tasques d'administració del gestor descrivint-les i utilitzant guions de sentències.

!!! tip "Teoria general"
    Aquesta pàgina explica com es treballa al laboratori. La teoria completa, amb els títols del currículum, és a
    [3. Automatització de tasques](teoria/3-automatitzacio.md).

!!! abstract "A5 · Automatització i disparadors (6 h, setmanes 26–28)"
    - **Pt5** Auditoria de canvis amb un disparador, i una tasca programada que deixa registre i avisa si falla.
    - **Q5** Qüestionari d'automatització. La prova **Pe2** (setmana 31) també avalua el RA4.

Les variables, `IF`, bucles i excepcions són de [0372, A8](https://diegogonzalez48.github.io/0372-Gestio-bases-dades/a8-guions/). Aquí el codi **es queda** a la base.

## 1. Què conviene automatitzar

| Tasca | Cada quan | Si no es fa |
| --- | --- | --- |
| Còpia de seguretat i prova de restauració | Dia / mes | No hi ha marxa enrere |
| Esborrar dades vençudes | Dia | Disc ple, i incompliment del RGPD |
| Refrescar resums (A4) | Hora | Informes vells |
| Comprovar rols i permisos | Setmana | Comptes oblidats |
| Auditoria d'un canvi | A l'instant | No se sap qui ha estat |

L'última no té horari: depèn d'un **esdeveniment**. Per a això hi ha els disparadors.

| Mètode d'execució | Qui l'engega |
| --- | --- |
| `psql -f guio.sql`, `mariadb < guio.sql` | Una persona |
| Temporitzador de systemd o `cron` | El sistema operatiu |
| `pg_cron`, esdeveniments de MariaDB | El motor |
| Disparador | Un canvi a les dades |

Per escriure'ls: DBeaver o pgAdmin per provar, i un editor amb Git per desar. El codi de la base **també va al repositori**.

## 2. Un procediment de manteniment

Esborra accessos antics a trossos de 1.000, per no bloquejar la taula, i es nega a esborrar massa.

<!-- prova: pg -->
```sql title="PostgreSQL"
CREATE PROCEDURE neteja_accessos(p_dies INTEGER)
LANGUAGE plpgsql AS $$
DECLARE
    v_tros   INTEGER;
    v_total  INTEGER := 0;
BEGIN
    IF p_dies < 30 THEN
        RAISE EXCEPTION 'Cal conservar 30 dies com a mínim, i n''has demanat %', p_dies;
    END IF;

    LOOP
        DELETE FROM accessos
        WHERE id IN (SELECT id FROM accessos
                     WHERE moment < now() - make_interval(days => p_dies)
                     LIMIT 1000);
        GET DIAGNOSTICS v_tros = ROW_COUNT;
        EXIT WHEN v_tros = 0;
        v_total := v_total + v_tros;
        COMMIT;
    END LOOP;

    RAISE NOTICE 'Esborrats % accessos', v_total;
END $$;
```

<!-- prova: pg -->
```sql
CALL neteja_accessos(36500);
```

<!-- prova: pg falla=P0001 -->
```sql title="Ha de fallar"
CALL neteja_accessos(5);
```

=== "MariaDB"

    <!-- prova: ma -->
    ```sql
    DELIMITER //
    CREATE PROCEDURE neteja_accessos(p_dies INT)
    SQL SECURITY INVOKER
    BEGIN
        IF p_dies < 30 THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Cal conservar 30 dies com a mínim';
        END IF;
        REPEAT
            DELETE FROM accessos WHERE moment < NOW() - INTERVAL p_dies DAY LIMIT 1000;
        UNTIL ROW_COUNT() = 0 END REPEAT;
    END //
    DELIMITER ;
    CALL neteja_accessos(36500);
    ```

### Amb quins permisos s'executa?

| | PostgreSQL | MariaDB |
| --- | --- | --- |
| Per defecte | Els de qui el **crida** (`INVOKER`) | Els de qui l'ha **creat** (`DEFINER`) |
| Qui el pot cridar | **Tothom**, si no es treu | Qui tingui `EXECUTE` |

`SECURITY DEFINER` serveix per deixar fer **una** cosa a qui no té permís sobre la taula. Suport pot tancar tiquets, i res més:

<!-- prova: pg -->
```sql title="PostgreSQL"
CREATE FUNCTION tanca_tiquet(p_id INTEGER) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
BEGIN
    UPDATE tiquets SET estat = 'tancat', tancat_el = now() WHERE id = p_id AND estat <> 'tancat';
    IF NOT FOUND THEN
        RAISE EXCEPTION 'El tiquet % no existeix o ja està tancat', p_id;
    END IF;
END $$;

CREATE ROLE suport;
REVOKE EXECUTE ON FUNCTION tanca_tiquet FROM PUBLIC;
GRANT EXECUTE ON FUNCTION tanca_tiquet TO suport;
```

<!-- prova: pg falla=42501 com=suport -->
```sql title="Per la porta del darrere, no"
UPDATE tiquets SET prioritat = 5;
```

!!! danger "🔒 `SECURITY DEFINER` sempre amb `SET search_path`"
    Sense això, qui crida la funció pot posar-hi al davant un esquema seu, amb una taula o una funció del mateix nom, i fer-li executar codi amb els permisos del
    creador.

## 3. Disparadors

| Decisió | Opcions |
| --- | --- |
| Quin esdeveniment | `INSERT`, `UPDATE` (també d'unes columnes), `DELETE`, `TRUNCATE` |
| Quan | `BEFORE`: pot corregir o impedir. `AFTER`: ja és fet; per a auditoria |
| Quants cops | `FOR EACH ROW` (`OLD` i `NEW`) o `FOR EACH STATEMENT` |

Qui ha canviat un sou, quan, i què hi havia abans:

<!-- prova: pg -->
```sql title="PostgreSQL"
CREATE TABLE auditoria_sous (
    id          INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    moment      TIMESTAMPTZ   NOT NULL DEFAULT now(),
    qui         TEXT          NOT NULL DEFAULT session_user,
    empleat_id  INTEGER       NOT NULL,
    abans       NUMERIC(8,2),
    despres     NUMERIC(8,2)
);

CREATE FUNCTION registra_sou() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
BEGIN
    INSERT INTO auditoria_sous (empleat_id, abans, despres) VALUES (OLD.id, OLD.sou, NEW.sou);
    RETURN NULL;                              -- en un AFTER, el valor no es fa servir
END $$;

CREATE TRIGGER sou_auditat
AFTER UPDATE OF sou ON empleats
FOR EACH ROW WHEN (OLD.sou IS DISTINCT FROM NEW.sou)
EXECUTE FUNCTION registra_sou();
```

<!-- prova: pg -->
```sql
UPDATE empleats SET sou = sou + 100 WHERE id IN (2, 3);
UPDATE empleats SET sou = sou WHERE id = 4;          -- no canvia res: no es registra
SELECT qui, empleat_id, despres - abans AS diferencia FROM auditoria_sous ORDER BY empleat_id;
```

<!-- sortida -->
```text title="Resultat"
   qui    | empleat_id | diferencia
----------+------------+------------
 postgres |          2 |     100.00
 postgres |          3 |     100.00
(2 rows)
```

=== "MariaDB"

    <!-- prova: ma -->
    ```sql
    CREATE TABLE auditoria_sous (
        id INT AUTO_INCREMENT PRIMARY KEY, moment TIMESTAMP DEFAULT CURRENT_TIMESTAMP, qui VARCHAR(100) NOT NULL,
        empleat_id INT NOT NULL, abans DECIMAL(8,2), despres DECIMAL(8,2)
    );
    DELIMITER //
    CREATE TRIGGER sou_auditat AFTER UPDATE ON empleats FOR EACH ROW
    BEGIN
        IF NOT (OLD.sou <=> NEW.sou) THEN
            INSERT INTO auditoria_sous (qui, empleat_id, abans, despres) VALUES (USER(), OLD.id, OLD.sou, NEW.sou);
        END IF;
    END //
    DELIMITER ;
    UPDATE empleats SET sou = sou + 100 WHERE id = 2;
    SELECT empleat_id, abans, despres FROM auditoria_sous;
    ```

Un disparador també pot **impedir** el que un `CHECK` no sap expressar, com comparar amb el valor anterior:

<!-- prova: pg -->
```sql title="PostgreSQL: el sou no pot pujar més d'un 20 % de cop"
CREATE FUNCTION limita_pujada() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.sou > OLD.sou * 1.20 THEN
        RAISE EXCEPTION 'Pujada massa gran per a l''empleat %: de % a %', OLD.id, OLD.sou, NEW.sou
            USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;                               -- en un BEFORE, és la fila que es desarà
END $$;
CREATE TRIGGER sou_raonable BEFORE UPDATE OF sou ON empleats FOR EACH ROW EXECUTE FUNCTION limita_pujada();
```

<!-- prova: pg falla=23514 -->
```sql title="Ha de fallar"
UPDATE empleats SET sou = sou * 10 WHERE id = 2;
```

### Els riscos

- És **invisible**: qui fa l'`UPDATE` no sap que passa res més. Documenta'l.
- S'executa **dins de la transacció**: si és lent, tot és lent; si falla, tot es desfà.
- Amb `FOR EACH ROW`, un `UPDATE` de 100.000 files l'executa 100.000 vegades.
- Si primer pots fer servir `NOT NULL`, `CHECK`, `UNIQUE` o una clau forana, fes-ho: és més simple i no es pot esquivar.

També n'hi ha per a canvis d'estructura: els *event triggers* de PostgreSQL (`ddl_command_end`).

## 4. Programar la tasca

Un compte que només pot fer això:

<!-- prova: pg -->
```sql title="PostgreSQL"
CREATE ROLE neteja LOGIN;
GRANT SELECT, DELETE ON accessos TO neteja;
REVOKE EXECUTE ON PROCEDURE neteja_accessos FROM PUBLIC;
GRANT EXECUTE ON PROCEDURE neteja_accessos TO neteja;
```

=== "systemd"

    Amb un usuari de Linux del mateix nom (`sudo useradd --system neteja`) i `peer` no hi ha contrasenya enlloc. Línia de `pg_hba.conf`: `local empresa neteja peer`.

    ```ini title="/etc/systemd/system/neteja-bd.service"
    [Unit]
    Description=Neteja diària de la base empresa
    OnFailure=avis-fallada@%n.service

    [Service]
    Type=oneshot
    User=neteja
    ExecStart=/usr/bin/psql -X -v ON_ERROR_STOP=1 -d empresa -c "CALL neteja_accessos(90)"
    NoNewPrivileges=yes
    ProtectSystem=strict
    ProtectHome=yes
    PrivateTmp=yes
    ```

    ```ini title="/etc/systemd/system/neteja-bd.timer"
    [Unit]
    Description=Cada nit a les 3.15

    [Timer]
    OnCalendar=*-*-* 03:15
    RandomizedDelaySec=5min
    Persistent=true

    [Install]
    WantedBy=timers.target
    ```

    ```ini title="/etc/systemd/system/avis-fallada@.service"
    [Unit]
    Description=Deixa constància que %i ha fallat

    [Service]
    Type=oneshot
    ExecStart=/usr/bin/logger -p user.err -t avis-fallada "Ha fallat %i"
    ```

    ```bash
    $ systemd-analyze verify /etc/systemd/system/neteja-bd.service
    $ systemd-analyze calendar '*-*-* 03:15'
    $ sudo systemctl daemon-reload
    $ sudo systemctl enable --now neteja-bd.timer
    $ sudo systemctl start neteja-bd.service      # no esperis a les 3.15 per saber si funciona
    $ journalctl -u neteja-bd.service -n 20
    ```

    `Persistent=true` l'executa en engegar si el servidor estava apagat a l'hora.

=== "MariaDB"

    ```ini title="90-empresa.cnf, a [mariadbd]"
    event_scheduler = ON
    ```

    <!-- prova: ma -->
    ```sql
    CREATE EVENT neteja_diaria
    ON SCHEDULE EVERY 1 DAY STARTS '2027-01-01 03:15:00'
    ON COMPLETION PRESERVE
    DO CALL neteja_accessos(90);
    SELECT event_name, status FROM information_schema.events WHERE event_schema = DATABASE();
    ```

    Si falla, l'error queda al registre del servidor i enlloc més: desa el resultat en una taula i vigila-la.

=== "pg_cron"

    Paquet `postgresql-18-cron`, `shared_preload_libraries` i reiniciar. Després:

    ```sql
    SELECT cron.schedule('neteja', '15 3 * * *', 'CALL neteja_accessos(90)');
    SELECT status, return_message, start_time FROM cron.job_run_details ORDER BY start_time DESC LIMIT 5;
    ```

## 5. Que avisi quan falla

Una tasca que falla en silenci és pitjor que no tenir-la: et penses que hi és. **Provoca la fallada**: retira un permís i torna a llançar-la.

```sql
REVOKE DELETE ON accessos FROM neteja;
```

```bash
$ sudo systemctl start neteja-bd.service; echo "codi: $?"
$ journalctl -t avis-fallada -n 1
$ systemctl --failed
```

Sense `ON_ERROR_STOP`, un fitxer amb errors (`psql -f`) acaba amb codi 0 i systemd el dona per bo. Al centre, l'avís anirà a Zabbix (A4): un *trigger* sobre
`systemctl is-failed`, o una mètrica «hores des de l'última execució bona», que també detecta que el temporitzador s'ha aturat.

## 6. Integritat

| Mesura | On |
| --- | --- |
| Restriccions abans que disparadors | Esquema |
| Tot o res | Transaccions; compte amb els `COMMIT` dins d'un procediment |
| Límits que impedeixen un desastre | «Mínim 30 dies» |
| Es pot repetir sense fer mal | Tornar a executar-lo no canvia res més |
| Que no se'n solapin dues | systemd no engega el mateix servei dues vegades; `pg_try_advisory_lock` |
| L'auditoria no la pot tocar qui és auditat | Permisos, i còpia a un altre servidor |

## 7. Comprovació

**Pt5:** el disparador d'auditoria (un canvi, un «canvi» que no canvia res i un intent d'esborrar el registre amb un altre compte); el procediment amb el seu límit; la tasca
programada amb una execució correcta i una **fallada provocada**, amb l'avís; tot en guions que es puguin executar de zero.

## Autoavaluació

??? question "`BEFORE` o `AFTER` per a una auditoria?"
    `AFTER`: registra el que ha passat de veritat, quan la fila ja té el valor final.

??? question "El disparador d'auditoria falla perquè la taula és plena. Què passa amb l'`UPDATE`?"
    Es desfà: és la mateixa transacció. Potser és el que vols (sense registre, no hi ha canvi), però ho has de decidir.

??? question "Per què la tasca no s'executa com a `postgres`?"
    Un error al guió, o algú que el modifiqui, tindria tot el servidor. Amb `neteja`, només pot esborrar accessos.

??? question "El temporitzador porta un mes sense errors. Vol dir que funciona?"
    No: pot fer un mes que no s'executa. Cal vigilar l'última execució correcta, no només els errors.

## Criteris d'avaluació treballats

| Criteri | Apartat |
| --- | --- |
| 4a Reconeix la importància d'automatitzar tasques administratives. | 1 |
| 4b Descriu els diferents mètodes d'execució de guions. | 1, 4 |
| 4c Identifica les eines disponibles per redactar guions. | 1 |
| 4d Defineix i utilitza guions per automatitzar tasques. | 2, 4, 5 |
| 4e Identifica els esdeveniments susceptibles d'activar disparadors. | 3 |
| 4f Defineix disparadors. | 3 |
| 4g Utilitza estructures de control de flux. | 2, 3 |
| 4h Adopta mesures per mantenir la integritat i consistència de la informació. | 6 |
