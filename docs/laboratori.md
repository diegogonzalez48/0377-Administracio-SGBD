# Laboratori i normes

Cada alumne administra **un servidor**, `bd01`, que creix d'activitat en activitat. El que trenques a l'A2, ho trobes trencat a l'A3: per això es fan
instantànies.

## 1. Què necessites

| Element | Per a què | Activitats |
| --- | --- | --- |
| MV `bd01`: Ubuntu 26.04 LTS servidor, 2 GB de RAM, un disc de 20 GB i un altre de 10 GB per a dades. **Sense cap SGBD** | El servidor que administres | A1–A5 |
| Un client: el teu equip o una altra MV, amb `psql`, `mariadb`, [DBeaver](https://dbeaver.io/) i [pgAdmin 4](https://www.pgadmin.org/) | Connexió remota | A2–A5 |
| [SQL-Segur](https://github.com/diegogonzalez48/SQL-Segur) clonat | Base `empresa` i exemple de replicació | A1–A6 |
| Servidor Zabbix del professorat | Alertes | A4 |
| Docker, en una altra MV o al teu equip | Cadena de rèpliques | A6 |

A l'aula, la MV la dona el professorat a Proxmox. A casa pots fer-la amb VirtualBox o KVM.

## 2. Adreces dels exemples

| Màquina | Nom | Adreça |
| --- | --- | --- |
| Servidor de bases de dades | `bd01.empresa.lab` | `10.10.10.31` |
| Equip d'administració | `admin01.empresa.lab` | `10.10.10.50` |
| Servidor web (0376) | `web01.empresa.lab` | `10.10.10.21` |

Canvia-les per les teves. Si no tens DNS, posa els noms a `/etc/hosts`.

## 3. Carregar la base `empresa`

Un cop acabada l'A1:

```bash
$ git clone https://github.com/diegogonzalez48/SQL-Segur.git
$ cd SQL-Segur/exemples/base
$ sudo -u postgres createdb empresa
$ cat esquema.sql dades.sql | sudo -u postgres psql -X -v ON_ERROR_STOP=1 -1 -d empresa
```

A MariaDB: `sudo mariadb -e "CREATE DATABASE empresa"` i `cat esquema.sql dades.sql | sudo mariadb empresa`.

| Taula | Files | Columnes |
| --- | --- | --- |
| `departaments` | 5 | `id`, `nom`, `pressupost` |
| `empleats` | 10 | `id`, `nom`, `usuari`, `departament_id`, `cap_id`, `sou`, `data_alta` |
| `equips` | 8 | `id`, `nom`, `tipus`, `empleat_id` |
| `tiquets` | 9 | `id`, `empleat_id`, `assumpte`, `prioritat`, `estat`, `creat_el`, `tancat_el` |
| `accessos` | 12 | `id`, `usuari`, `ip`, `moment`, `resultat` |

## 4. Instantànies

Una instantània **al començament** de cada activitat, amb el nom `abans-A2`, `abans-A3`… Una instantània serveix per desfer una pràctica; **no és una còpia de
seguretat**: és al mateix disc que la màquina.

## 5. Registre de canvis

Cada canvi de configuració s'anota abans de passar al següent. És el mateix format de 0378 i de C037:

| Data i hora | Què | Per què | Comprovació | Com es desfà |
| --- | --- | --- | --- | --- |
| 12/01 10:20 | `listen_addresses = 'localhost,10.10.10.31'` | L'equip d'administració hi ha d'arribar | `ss -ltn` mostra les dues adreces; des de `web01`, rebutjat | Treure el fitxer `10-empresa.conf` i reiniciar |

Si no saps omplir l'última columna, encara no estàs a punt per fer el canvi.

## 6. Normes

!!! danger "Dades i ètica"
    1. **Cap dada personal real** a les bases del laboratori.
    2. Cap contrasenya ni clau privada en un guió, una captura ni un repositori.
    3. El port de la base **no** s'obre mai a tota la xarxa ni a internet.
    4. No et connectis al servidor d'un company sense permís, encara que puguis.
    5. Les avaries es provoquen només al teu servidor.

## 7. Plantilla de l'informe

Objectiu, entorn i versions, procediment (pas, ordre, comprovació), proves amb casos que **han de fallar**, incidències, registre de canvis,
documentació consultada i declaració d'ús d'IA. L'informe de l'A1 i el de l'A4 porten un resum en anglès de cinc a deu línies.
