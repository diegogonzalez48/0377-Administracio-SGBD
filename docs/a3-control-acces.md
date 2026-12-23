# A3 · Control d'accés

<!-- base: empresa -->
<!-- rols: suport rrhh direccio pere joan web_app -->

> **RA3.** Implanta mètodes de control d'accés utilitzant assistents, eines gràfiques i comandes del llenguatge del sistema gestor.

!!! tip "Teoria general"
    Aquesta pàgina explica com es treballa al laboratori. La teoria completa, amb els títols del currículum, és a
    [2. Accés a la informació](teoria/2-acces.md).

!!! abstract "A3 · Control d'accés (6 h, setmanes 20–22)"
    - **Pt3** Matriu de permisos aplicada amb rols i vistes, i demostrada amb el compte de cada usuari.
    - **Q3** Qüestionari de permisos.
    - **Pe1** Prova individual dels RA1, RA2 i RA3 (setmana 22).

Suport, recursos humans i direcció miren la mateixa base, però no han de veure el mateix.

## 1. Primer, la matriu

Es fa parlant amb la gent, abans d'escriure cap `GRANT`:

| Rol | `empleats` | `departaments` | `tiquets` | Per què |
| --- | --- | --- | --- | --- |
| `suport` | Llegir `id`, `nom` | — | Llegir, crear, modificar | Atén incidències; els sous no li calen |
| `rrhh` | Llegir, modificar | Llegir | — | Gestiona el personal |
| `direccio` | — | — | — | Només un resum per departament (vista) |
| `web_app` | — | — | Crear | Formulari d'incidències |

Dues preguntes per a cada casella: **què passaria si no hi tingués accés?** (si res, treu-lo) i **hi ha dades personals?** El RGPD demana que cadascú vegi només
el que necessita per a la seva feina.

## 2. Usuaris i rols

Els permisos es donen al **rol**; les persones hi entren i en surten.

=== "PostgreSQL"

    <!-- prova: pg -->
    ```sql
    CREATE ROLE suport;                                 -- rol de grup, no pot entrar
    CREATE ROLE rrhh;
    CREATE ROLE pere LOGIN;                             -- persona; contrasenya amb \password
    GRANT suport TO pere;
    ```

=== "MariaDB"

    <!-- prova: ma -->
    ```sql
    CREATE ROLE suport;
    CREATE ROLE rrhh;
    CREATE USER pere IDENTIFIED BY '********';          -- millor amb adreça: pere@'10.10.10.50'
    GRANT suport TO pere;
    SET DEFAULT ROLE suport FOR pere;                   -- sense això, el rol no s'activa
    ```

| Acció | PostgreSQL | MariaDB |
| --- | --- | --- |
| Bloquejar | `ALTER ROLE pere NOLOGIN;` | `ALTER USER pere ACCOUNT LOCK;` |
| Fer caducar | `ALTER ROLE pere VALID UNTIL '2027-06-30';` | `ALTER USER pere PASSWORD EXPIRE;` |
| Qui hi ha | `\du` | `SELECT user, host, is_role FROM mysql.user;` |

A pgAdmin: *Login/Group Roles* → *Create*. Abans de desar, mira la pestanya *SQL*: ensenya l'ordre que farà. Copia-la al teu guió; un clic no es pot revisar ni repetir.

## 3. Privilegis

<!-- prova: pg ma -->
```sql title="La fila «suport» de la matriu"
GRANT SELECT (id, nom) ON empleats TO suport;
GRANT SELECT, INSERT, UPDATE ON tiquets TO suport;
```

Prova-ho **com en Pere**, no com a administrador:

<!-- prova: pg ma com=pere -->
```sql title="Ha de funcionar"
SELECT nom FROM empleats WHERE id = 3;
```

<!-- prova: pg falla=42501 ma falla=1143 com=pere -->
```sql title="Ha de fallar"
SELECT nom, sou FROM empleats;
```

```text title="PostgreSQL"
ERROR:  permission denied for table empleats
```

```text title="MariaDB"
ERROR 1143 (42000): SELECT command denied to user 'pere'@'localhost' for column 'sou' in table 'empleats'
```

A PostgreSQL ho pots provar sense sortir, amb `SET ROLE pere;` i `RESET ROLE;`. A MariaDB, obre una altra connexió.

| Objecte | Privilegis habituals |
| --- | --- |
| Base | `CONNECT`, `CREATE`, `TEMP` |
| Esquema (PostgreSQL) | `USAGE`, `CREATE` |
| Taula o vista | `SELECT`, `INSERT`, `UPDATE`, `DELETE`, `TRUNCATE`, `REFERENCES`, `TRIGGER` |
| Columna | `SELECT`, `INSERT`, `UPDATE` |
| Funció o procediment | `EXECUTE` |

!!! warning "Dos paranys de PostgreSQL"
    1. **`PUBLIC` és tothom.** Per defecte, qualsevol rol pot connectar-se a qualsevol base: `REVOKE CONNECT ON DATABASE empresa FROM PUBLIC;`
    2. **`GRANT … ON ALL TABLES` només val per a les que ja existeixen.** Per a les futures: `ALTER DEFAULT PRIVILEGES`.

## 4. Treure permisos

<!-- prova: pg ma -->
```sql
REVOKE UPDATE ON tiquets FROM suport;                    -- un privilegi
REVOKE suport FROM pere;                                 -- el rol sencer
```

<!-- prova: pg falla=42501 com=pere -->
```sql title="En Pere ja no veu res"
SELECT assumpte FROM tiquets;
```

Un permís pot arribar per **més d'un camí**: directe, per un rol, per `PUBLIC`. Treure'n un no tanca els altres. Comprova el resultat, no l'ordre:

<!-- prova: pg -->
```sql
SELECT has_table_privilege('pere', 'tiquets', 'SELECT') AS llegeix,
       has_table_privilege('suport', 'tiquets', 'INSERT') AS suport_crea;
```

<!-- sortida -->
```text title="Resultat"
 llegeix | suport_crea
---------+-------------
 f       | t
(1 row)
```

Quan algú marxa de l'empresa, primer es **bloqueja** el compte i després s'esborra. Si és propietari d'objectes, `DROP ROLE` falla:

```sql title="PostgreSQL: a cada base on tingui coses"
REASSIGN OWNED BY pere TO admin_bd;
DROP OWNED BY pere;
DROP ROLE pere;
```

## 5. Una vista per a cada tipus d'usuari

Direcció vol la despesa per departament, i cap sou individual. La vista ho resol: es dona permís sobre la vista i **no** sobre les taules.

<!-- prova: pg ma -->
```sql
CREATE VIEW despesa_departaments AS
SELECT d.nom AS departament, COUNT(e.id) AS persones, SUM(e.sou) AS cost_mensual
FROM departaments d
JOIN empleats e ON e.departament_id = d.id
GROUP BY d.nom
HAVING COUNT(e.id) >= 2;             -- amb una sola persona, el total ÉS el seu sou

CREATE ROLE direccio;
GRANT SELECT ON despesa_departaments TO direccio;
```

<!-- prova: pg com=direccio -->
```sql
SELECT * FROM despesa_departaments ORDER BY departament;
```

<!-- sortida -->
```text title="Resultat, com a direcció"
 departament | persones | cost_mensual
-------------+----------+--------------
 Sistemes    |        3 |      8300.00
 Suport      |        2 |      3850.00
 Vendes      |        3 |      6900.00
(3 rows)
```

<!-- prova: pg falla=42501 com=direccio -->
```sql title="La taula continua tancada"
SELECT sou FROM empleats;
```

Funciona perquè la vista llegeix les taules amb els permisos **de qui l'ha creada**. A PostgreSQL es pot canviar amb `WITH (security_invoker = true)`; a MariaDB, amb
`SQL SECURITY INVOKER`.

Una vista d'una sola taula també serveix per **escriure**, amb un filtre que no es pot esquivar:

<!-- prova: pg ma -->
```sql
CREATE VIEW tiquets_oberts AS
SELECT id, empleat_id, assumpte, prioritat, estat, creat_el
FROM tiquets
WHERE estat = 'obert'
WITH CHECK OPTION;
```

<!-- prova: pg falla=44000 ma falla=1369 -->
```sql title="Ha de fallar: la fila sortiria de la vista"
UPDATE tiquets_oberts SET estat = 'tancat' WHERE id = (SELECT MIN(id) FROM tiquets WHERE estat = 'obert');
```

| Modificar | `CREATE OR REPLACE VIEW …` (PostgreSQL no deixa treure ni canviar columnes, només afegir-ne al final) |
| --- | --- |
| Esborrar | `DROP VIEW tiquets_oberts;` |

## 6. Permisos per fila (demostració)

Amb una política, cadascú veu només les seves files encara que consulti la taula directament. Només a PostgreSQL:

<!-- prova: pg -->
```sql
CREATE ROLE joan LOGIN;
GRANT SELECT ON tiquets TO joan;
GRANT SELECT (id, usuari) ON empleats TO joan;
ALTER TABLE tiquets ENABLE ROW LEVEL SECURITY;
CREATE POLICY els_meus ON tiquets FOR SELECT TO joan
    USING (empleat_id = (SELECT id FROM empleats WHERE split_part(usuari, '.', 1) = current_user));
```

<!-- prova: pg com=joan -->
```sql
SELECT id, assumpte, estat FROM tiquets ORDER BY id;
```

<!-- sortida -->
```text title="Resultat, com en Joan"
 id |          assumpte          | estat
----+----------------------------+--------
  1 | No va la impressora        | tancat
  4 | Correu sospitós amb adjunt | tancat
  9 | No puc entrar a l'ERP      | obert
(3 rows)
```

N'hi ha nou, però en Joan només en veu tres: per a ell, els altres no existeixen. No ha hagut d'escriure cap `WHERE`. El propietari de la taula i els superusuaris **se salten** les polítiques.
Més detall: [SQL segur, L10](https://diegogonzalez48.github.io/SQL-Segur/l10-files/).

## 7. Sinònims

Un **sinònim** és un altre nom per a una taula o una vista. En tenen SQL Server i Oracle; PostgreSQL i MariaDB 11.8, no. El professorat ho ensenya amb SQL Server:

```sql title="SQL Server (demostració)"
CREATE SYNONYM dbo.treballadors FOR rrhh.dbo.empleats;
SELECT nom FROM dbo.treballadors;
DROP SYNONYM dbo.treballadors;
```

Alternatives als nostres motors:

<!-- prova: pg ma -->
```sql title="Una vista"
CREATE VIEW treballadors AS SELECT id, nom, usuari FROM empleats;
```

A PostgreSQL també es pot posar l'esquema al `search_path` del rol, i així s'escriu el nom sol: `ALTER ROLE web_app SET search_path = botiga;`

| | Sinònim | Vista |
| --- | --- | --- |
| Què és | Un nom | Una consulta desada |
| Permisos | Mana l'objecte original | Té els seus |
| Filtra files o columnes | No | Sí |

## 8. Seguretat i dades personals

| Requisit | Com es compleix aquí |
| --- | --- |
| Mínim privilegi | La matriu; cap `GRANT ALL` |
| Separació de funcions | Qui administra la base no fa servir el seu compte per treballar-hi |
| Comptes individuals | Un per persona i un per aplicació; cap de compartit |
| Minimització | Vistes sense les columnes que no calen |
| Traçabilitat | Registre de connexions (A2) i de canvis (A5) |
| Revisió | Cada trimestre, i quan algú canvia de feina |

El marc legal (RGPD, LOPDGDD, ENS) és a la [teoria, 2.5](teoria/2-acces.md) i a 0378.

## 9. Comprovació

Una prova per a cada **sí** i una per a cada **no** de la matriu, en un guió que es pugui tornar a passar. Per revisar-ho tot de cop:

```sql title="PostgreSQL: \dp empleats, o bé"
SELECT grantee, table_name, privilege_type
FROM information_schema.role_table_grants
WHERE table_schema = 'public' AND grantee <> 'postgres'
ORDER BY grantee, table_name;
```

**Pt3:** la matriu amb una justificació per fila; el guió que crea rols, permisos i vistes, que es pugui executar de zero; el guió de proves amb almenys quatre
casos que han de fallar; una baixa d'usuari completa; la part de MariaDB; una frase que expliqui com compleix la minimització.

## Autoavaluació

??? question "En Pere té el rol `suport` a MariaDB i no pot fer res. Què falta?"
    Activar-lo: `SET DEFAULT ROLE suport FOR pere;`, i tornar a entrar.

??? question "Has donat `SELECT` sobre totes les taules i la que has creat avui no es pot llegir. Per què?"
    `ON ALL TABLES` només afecta les que hi havia. Per a les noves cal `ALTER DEFAULT PRIVILEGES`.

??? question "Per què la vista de despesa exclou els departaments amb una sola persona?"
    Perquè la suma seria el sou d'aquella persona. Agregar no sempre protegeix.

??? question "Un `REVOKE` no ha donat cap error, però l'usuari encara hi entra. Què mires?"
    Els altres camins: un altre rol, `PUBLIC`, o que sigui el propietari.

## Criteris d'avaluació treballats

| Criteri | Apartat |
| --- | --- |
| 3a Crea vistes personalitzades per a cada tipus d'usuari. | 5 |
| 3b Crea sinònims de taules i vistes. | 7 |
| 3c Defineix i elimina comptes d'usuari. | 2, 4 |
| 3d Identifica els privilegis sobre la base de dades i els seus elements. | 1, 3 |
| 3e Agrupa i desagrupa privilegis. | 2, 3 |
| 3f Assigna i elimina privilegis a usuaris. | 3, 4 |
| 3g Assigna i elimina grups de privilegis a usuaris. | 2, 4 |
| 3h* Garanteix el compliment dels requisits de seguretat, amb el mínim privilegi i la normativa de protecció de dades. | 1, 6, 8 |
