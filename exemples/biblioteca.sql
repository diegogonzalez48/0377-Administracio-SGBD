-- biblioteca.sql — base d'exemple de la «Teoria del currículum». Persones, llibres i dades inventats.
-- Funciona igual a PostgreSQL, MariaDB i SQLite.
CREATE TABLE autors (
    id   INTEGER PRIMARY KEY,
    nom  VARCHAR(60) NOT NULL,
    pais CHAR(2)                                  -- NULL: desconegut
);
CREATE TABLE llibres (
    id        INTEGER PRIMARY KEY,
    titol     VARCHAR(100) NOT NULL,
    categoria VARCHAR(20)  NOT NULL,
    any_pub   INTEGER      NOT NULL,
    preu      NUMERIC(6,2) CHECK (preu >= 0)      -- NULL: donació
);
CREATE TABLE autories (
    llibre_id INTEGER NOT NULL,
    autor_id  INTEGER NOT NULL,
    PRIMARY KEY (llibre_id, autor_id),
    FOREIGN KEY (llibre_id) REFERENCES llibres (id),
    FOREIGN KEY (autor_id) REFERENCES autors (id)
);
CREATE TABLE socis (
    id       INTEGER PRIMARY KEY,
    nom      VARCHAR(60)  NOT NULL,
    correu   VARCHAR(100) UNIQUE,                 -- NULL: no en té
    alta     DATE         NOT NULL,
    porta_id INTEGER,                             -- soci que el va convidar
    FOREIGN KEY (porta_id) REFERENCES socis (id)
);
CREATE TABLE prestecs (
    id        INTEGER PRIMARY KEY,
    llibre_id INTEGER NOT NULL,
    soci_id   INTEGER NOT NULL,
    sortida   DATE    NOT NULL,
    retorn    DATE,                               -- NULL: encara no l'ha tornat
    FOREIGN KEY (llibre_id) REFERENCES llibres (id),
    FOREIGN KEY (soci_id) REFERENCES socis (id),
    CHECK (retorn >= sortida)
);
INSERT INTO autors VALUES (1, 'Elena Riu', 'ES'), (2, 'Marc Dalmau', 'ES'), (3, 'Sofia Keller', 'DE'), (4, 'Omar Haddad', NULL);
INSERT INTO llibres VALUES
    (1, 'Introducció a les xarxes', 'xarxes', 2018, 32.50), (2, 'SQL pas a pas', 'dades', 2021, 28.00),
    (3, 'Criptografia pràctica', 'seguretat', 2023, 41.90), (4, 'Història de la informàtica', 'general', 2015, NULL),
    (5, 'Linux al servidor', 'sistemes', 2021, 35.00),      (6, 'Tallafocs i VPN', 'xarxes', 2020, 39.00),
    (7, 'El model relacional', 'dades', 2012, 24.00);
INSERT INTO autories VALUES (1, 1), (2, 2), (3, 3), (4, 1), (5, 2), (6, 1), (6, 3), (7, 2);
INSERT INTO socis VALUES
    (1, 'Berta Coll', 'berta@example.org', '2025-01-15', NULL), (2, 'Hugo Pons', 'hugo@example.org', '2025-03-02', 1),
    (3, 'Ivet Mora', NULL, '2025-09-20', 1),                    (4, 'Quim Lara', 'quim@example.org', '2026-02-11', 2);
INSERT INTO prestecs VALUES
    (1, 2, 1, '2026-01-10', '2026-01-24'), (2, 1, 2, '2026-01-12', '2026-02-20'), (3, 2, 2, '2026-02-03', '2026-02-10'),
    (4, 3, 1, '2026-02-15', NULL),         (5, 6, 3, '2026-03-01', '2026-03-09'), (6, 2, 3, '2026-03-12', NULL);
