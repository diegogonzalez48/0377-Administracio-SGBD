# 2. Accés a la informació

<!-- base: biblioteca -->
<!-- rols: taulell gestio berta lector -->

!!! abstract "Resultat d'aprenentatge"
    **RA3.** Implanta mètodes de control d'accés utilitzant assistents, eines gràfiques i comandes del llenguatge del sistema gestor.

    A la pràctica: [Guia del laboratori · A3](../a3-control-acces.md).

## 2.1 Creació, modificació i eliminació de vistes

Una **vista** és una consulta desada amb un nom. No desa dades: cada vegada que es consulta, s'executa sobre les taules.

<!-- prova: pg ma -->
```sql
CREATE VIEW prestecs_oberts AS
SELECT p.id, l.titol, s.nom AS soci, p.sortida
FROM prestecs p
JOIN llibres l ON l.id = p.llibre_id
JOIN socis s ON s.id = p.soci_id
WHERE p.retorn IS NULL;
```

<!-- prova: pg ma -->
```sql
SELECT * FROM prestecs_oberts ORDER BY sortida;
```

<!-- sortida -->
```text title="Resultat"
 id |         titol         |    soci    |  sortida
----+-----------------------+------------+------------
  4 | Criptografia pràctica | Berta Coll | 2026-02-15
  6 | SQL pas a pas         | Ivet Mora  | 2026-03-12
(2 rows)
```

### Per a què serveixen

| Ús | Exemple |
| --- | --- |
| **Seguretat** | Ensenyar només unes columnes o unes files |
| **Simplificar** | Amagar una composició complicada |
| **Independència lògica** | Canviar les taules i mantenir la vista: és el nivell extern d'ANSI/SPARC |
| **Un sol càlcul** | Que «préstec obert» vulgui dir el mateix a tot arreu |

### Modificar i eliminar

<!-- prova: pg ma -->
```sql
CREATE OR REPLACE VIEW prestecs_oberts AS
SELECT p.id, l.titol, s.nom AS soci, p.sortida, l.categoria
FROM prestecs p
JOIN llibres l ON l.id = p.llibre_id
JOIN socis s ON s.id = p.soci_id
WHERE p.retorn IS NULL;

DROP VIEW prestecs_oberts;
```

`CREATE OR REPLACE` conserva els permisos; esborrar i tornar a crear, no. A PostgreSQL només permet afegir columnes al final. Esborrar una taula que fa servir una vista falla si no s'hi posa
`CASCADE`, que **esborra també la vista**; MariaDB deixa esborrar la taula i la vista queda trencada.

### Vistes actualitzables

Es pot fer `INSERT`, `UPDATE` i `DELETE` sobre una vista si cada fila correspon a **una** fila d'**una** taula: sense `DISTINCT`, `GROUP BY`, funcions d'agregació ni `UNION`.

`WITH CHECK OPTION` impedeix desar files que quedarien fora de la vista:

<!-- prova: pg ma -->
```sql
CREATE VIEW llibres_xarxes AS
SELECT id, titol, categoria, any_pub, preu FROM llibres WHERE categoria = 'xarxes'
WITH CHECK OPTION;
```

<!-- prova: pg falla=44000 ma falla=1369 -->
```sql title="Ha de fallar"
INSERT INTO llibres_xarxes VALUES (8, 'Cuina de mercat', 'cuina', 2024, 19.00);
```

### Amb quins permisos llegeix

| | Per defecte | Alternativa |
| --- | --- | --- |
| PostgreSQL | Els del propietari de la vista | `security_invoker = true`: els de qui consulta |
| MariaDB | `SQL SECURITY DEFINER`: els de qui l'ha creada | `SQL SECURITY INVOKER` |

El valor per defecte és el que permet donar accés a una part de la taula sense donar-lo a la taula.

### Vistes materialitzades

Desen el resultat i s'han de refrescar. Són ràpides de llegir i poden estar desfasades. En tenen PostgreSQL i Oracle; SQL Server té vistes indexades; MariaDB, no.

## 2.2 Creació i eliminació d'usuaris

Un **usuari** (o compte) identifica qui es connecta. **Autenticar** és comprovar qui ets; **autoritzar**, què pots fer.

=== "PostgreSQL"

    <!-- prova: pg -->
    ```sql
    CREATE ROLE berta LOGIN PASSWORD '********' VALID UNTIL '2027-06-30';
    ALTER ROLE berta CONNECTION LIMIT 3;
    ALTER ROLE berta NOLOGIN;      -- bloqueja
    ALTER ROLE berta LOGIN;
    ```

=== "MariaDB"

    <!-- prova: ma -->
    ```sql
    CREATE USER berta IDENTIFIED BY '********' PASSWORD EXPIRE INTERVAL 180 DAY;
    ALTER USER berta WITH MAX_USER_CONNECTIONS 3;
    ALTER USER berta ACCOUNT LOCK;
    ALTER USER berta ACCOUNT UNLOCK;
    ```

| Diferència | PostgreSQL | MariaDB | SQL Server |
| --- | --- | --- | --- |
| Usuari i grup | Tot són rols; `LOGIN` deixa entrar | Usuaris i rols, separats | *Login* (servidor) i *user* (base) |
| D'on pot venir | `pg_hba.conf` | Forma part del nom: `berta@'10.0.0.%'` | Tallafocs |
| Abast | Tot el clúster | Tot el servidor | *User*: cada base |

A MariaDB, `berta@'localhost'` i `berta@'%'` són **dos comptes** amb contrasenya i permisos propis.

### Tipus de comptes

| Compte | Norma |
| --- | --- |
| Administració | Nominal; el superusuari, només dins del servidor |
| Persona | Un per persona, mai compartit |
| Aplicació | Un per aplicació, sense ser propietari de les taules |
| Tasca (còpia, neteja, monitoratge) | Un per tasca, amb el mínim |

### Eliminar

`DROP ROLE` o `DROP USER`. Si té objectes o permisos, a PostgreSQL falla: primer es reassigna el que és seu. Una bona baixa **bloqueja** a l'instant i **elimina** uns dies després, quan se sap que res en
depenia.

### Assistents i eines gràfiques

pgAdmin, DBeaver, phpMyAdmin o SQL Server Management Studio tenen formularis per crear comptes i marcar permisos. Generen el mateix SQL. Són bons per aprendre i per revisar; per repetir i deixar
constància, el guió.

## 2.3 Assignació i anul·lació de drets d'usuari

Un **privilegi** és el dret a fer una operació sobre un objecte.

```sql title="Forma general"
GRANT  privilegis ON objecte TO   usuari [WITH GRANT OPTION];
REVOKE privilegis ON objecte FROM usuari;
```

| Tipus | Exemples |
| --- | --- |
| **De sistema** (administració) | Crear bases o usuaris, replicar, llegir fitxers del servidor |
| **D'objecte** | `SELECT`, `INSERT`, `UPDATE`, `DELETE`, `REFERENCES`, `EXECUTE`, `USAGE` |

### Nivells

Servidor, base, esquema, taula o vista, columna i rutina. Com més avall, més precís i més feina de mantenir.

<!-- prova: pg ma -->
```sql title="Fins i tot per columnes"
GRANT SELECT (id, nom, alta) ON socis TO berta;
GRANT SELECT, INSERT ON prestecs TO berta;
```

<!-- prova: pg falla=42501 ma falla=1143 com=berta -->
```sql title="El correu no és a la llista"
SELECT nom, correu FROM socis;
```

<!-- prova: pg ma -->
```sql
REVOKE INSERT ON prestecs FROM berta;
```

### Conceptes que confonen

| Concepte | Explicació |
| --- | --- |
| **Propietari** | Té tots els drets sobre l'objecte i el pot esborrar. No cal cap `GRANT` |
| **`WITH GRANT OPTION`** | Pot repartir el privilegi. Es perd el control de qui el té: evita'l |
| **`PUBLIC`** | Tots els rols, presents i futurs |
| **Privilegis per defecte** | Els que tindran els objectes que es creïn més endavant |
| **`ALL PRIVILEGES`** | Còmode i gairebé sempre massa |

L'estàndard no té un «denegar»: el que no s'ha concedit és prohibit. SQL Server sí que té `DENY`, que passa per davant de qualsevol `GRANT`.

### Privilegis que equivalen a administrador

`SUPERUSER` a PostgreSQL, `SUPER` i `FILE` a MariaDB, o el permís d'executar ordres del sistema. Qui els té pot arribar a tot el servidor.

## 2.4 Definició de rols. Assignació i anul·lació de rols a usuaris

Un **rol** és un conjunt de privilegis amb nom. És el **control d'accés basat en rols** (RBAC): els permisos s'assignen a funcions de la feina, i les persones reben funcions.

```text
 persones            rols               privilegis
 berta  ─────────►  taulell  ─────────► llegir socis, crear préstecs
 hugo   ─────────►  taulell
 ivet   ─────────►  gestio   ─────────► taulell + modificar llibres
```

<!-- prova: pg ma -->
```sql
CREATE ROLE taulell;
CREATE ROLE gestio;
GRANT SELECT, INSERT, UPDATE ON prestecs TO taulell;
GRANT SELECT, INSERT, UPDATE ON llibres TO gestio;
GRANT taulell TO gestio;                                -- un rol dins d'un altre
GRANT taulell TO berta;
```

<!-- prova: pg ma -->
```sql title="Deixa el taulell"
REVOKE taulell FROM berta;
```

| Sense rols | Amb rols |
| --- | --- |
| 40 persones × 12 taules | 5 rols × 12 taules + 40 assignacions |
| En canviar de feina, repassar-ho tot | Treure un rol i posar-ne un altre |
| Difícil d'auditar | «Qui té el rol `gestio`?» |

**Activació**: a PostgreSQL el rol s'hereta automàticament. A MariaDB cal `SET ROLE taulell` a cada sessió, o deixar-lo per defecte amb `SET DEFAULT ROLE taulell FOR berta`.

**Rols predefinits**: PostgreSQL porta `pg_read_all_data`, `pg_monitor` o `pg_signal_backend`; SQL Server, `db_datareader` i `db_owner`. Estalvien fer superusuari algú que només necessita mirar.

### Disseny

1. Llistar **funcions** de la feina, no persones.
2. Fer la **matriu** rol × objecte.
3. Traduir-la a `GRANT`.
4. Provar amb cada rol el que ha de poder i el que **no**.
5. Revisar-ho periòdicament.

## 2.5 Normativa legal vigent sobre protecció de dades

!!! note "Orientació, no assessorament"
    És un resum per entendre què demana la llei a qui administra una base. En un cas real, consulta el delegat de protecció de dades o l'[APDCAT](https://apdcat.gencat.cat/).

| Norma | Què és |
| --- | --- |
| **RGPD** (Reglament UE 2016/679) | Norma europea, d'aplicació directa des del 25 de maig de 2018 |
| **LOPDGDD** (Llei orgànica 3/2018) | La completa a Espanya, i afegeix drets digitals |
| **ENS** (Reial decret 311/2022) | Seguretat al sector públic i als seus proveïdors |

### Conceptes

| Terme | Significat |
| --- | --- |
| **Dada personal** | Tota informació sobre una persona identificada o identificable. També una IP o un usuari |
| **Categories especials** | Salut, biometria, religió, ideologia, orientació sexual…: prohibides, llevat d'excepcions |
| **Responsable** | Qui decideix per a què i com es tracten |
| **Encarregat** | Qui les tracta per compte del responsable, amb contracte (el proveïdor del núvol) |
| **Pseudonimitzar** | Canviar identificadors per codis. Es pot revertir: **continua sent dada personal** |
| **Anonimitzar** | No es pot tornar a identificar. Deixa de ser dada personal |

### Els principis, a la base de dades

| Principi (article 5) | Què fa l'administrador |
| --- | --- |
| Licitud, lleialtat i transparència | No aprofitar dades per a altres coses que les informades |
| Limitació de la finalitat | Bases i rols separats per finalitat |
| **Minimització** | No crear la columna; vistes sense el que no cal |
| Exactitud | Restriccions i correccions |
| **Limitació del termini** | Tasca que esborra o anonimitza |
| **Integritat i confidencialitat** | Permisos, xifratge, còpies, registres |
| Responsabilitat proactiva | Poder-ho **demostrar**: matriu, registres, proves |

### Drets

Accés, rectificació, supressió, limitació, portabilitat i oposició. Per atendre'ls s'ha de saber **en quines taules, vistes, registres i còpies** surt una persona, i poder-ho exportar en un format
habitual. El termini general de resposta és d'un mes.

### Seguretat i bretxes

L'article 32 demana mesures **adequades al risc**, i en cita algunes: pseudonimització, xifratge, capacitat de restaurar i proves regulars. L'article 33 obliga a notificar una violació de seguretat a
l'autoritat de control en un màxim de **72 hores** des que se'n té constància, si suposa un risc per a les persones. Sense registres, no es pot dir ni què s'ha perdut.

### Dades de prova

Copiar producció a l'entorn de proves estén el risc a un lloc amb menys control. Cal generar dades inventades o anonimitzar-les de debò.

## Complements

### Sinònims

Un **sinònim** és un àlies permanent d'un objecte. Amaga on és de debò i permet canviar-lo de lloc sense tocar el codi.

```sql title="Oracle i SQL Server"
CREATE SYNONYM volums FOR biblioteca.llibres;
DROP SYNONYM volums;
```

Oracle distingeix sinònims privats (d'un esquema) i públics. PostgreSQL i MariaDB 11.8 no en tenen: es fa servir una vista o, a PostgreSQL, el `search_path`. Un sinònim **no dona permisos**: es comproven sobre
l'objecte original.

### Altres controls d'accés

| Control | Què fa |
| --- | --- |
| Per fila (RLS) | Cada usuari veu les seves files. PostgreSQL, SQL Server, Oracle |
| Emmascarament | Mostra `b****@example.org`. SQL Server, Oracle |
| Xifratge de columnes | Ni l'administrador les llegeix, si la clau és fora |
| Rutines | Es dona permís per a una operació, no per a la taula |

### Mínim privilegi i separació de funcions

**Mínim privilegi**: cada compte té només el que necessita, i només mentre ho necessita. **Separació de funcions**: qui administra els permisos no és qui revisa els registres. Una aplicació amb un compte limitat
converteix una injecció SQL en un incident petit.

## Preguntes de repàs

??? question "Per què una vista pot donar accés a dades d'una taula que l'usuari no pot llegir?"
    Perquè, per defecte, s'executa amb els permisos de qui l'ha creada.

??? question "Què fa `WITH CHECK OPTION`?"
    Impedeix inserir o modificar files, a través de la vista, que després la vista no mostraria.

??? question "Autenticar o autoritzar: comprovar que la Berta pot crear préstecs?"
    Autoritzar. Autenticar és comprovar que és la Berta.

??? question "Has canviat els noms per un número i guardes la taula de correspondències. Són dades anònimes?"
    No, pseudonimitzades. El RGPD s'hi aplica igual.

??? question "Quant de temps hi ha per notificar una bretxa?"
    Com a màxim 72 hores des que se'n té constància, si hi ha risc per a les persones.
