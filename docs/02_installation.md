# Installation und Komponenten

Stand: 2026-12-28

## Komponenten

| Komponente | Version / Commit |
|---|---|
| libplist | 2.8.1 |
| libimobiledevice-glue | 1.3.3 |
| libusbmuxd | 2.1.1 |
| libtatsu | 1.1.1 |
| libimobiledevice | 1.4.0 |
| usbmuxd Original | 1.1.1-89-g78a75a3 |
| usbmuxd gepatcht | 1.1.1-90-g44756db |
| libusb | 1.0.27 |
| netmuxd | 0.4.4 / a59ccad |
| cryptography | 51.0.1 |
| verify_backup.py | 0.2.1 (Referenztest: 0.2.0) |

Die exakten Git-Commits aller verwendeten Komponenten
sind in [06_source_versions.md](06_source_versions.md) dokumentiert.

## Quellcode-Repositories

- https://github.com/libimobiledevice/libplist
- https://github.com/libimobiledevice/libimobiledevice-glue
- https://github.com/libimobiledevice/libusbmuxd
- https://github.com/libimobiledevice/libtatsu
- https://github.com/libimobiledevice/libimobiledevice
- https://github.com/libimobiledevice/usbmuxd
- https://github.com/jkcoxson/netmuxd

## Systemvoraussetzungen

Referenzumgebung:

- Ubuntu 24.04.5 LTS (Noble Numbat)
- WSL2
- GCC 13.2
- OpenSSL 3.0.13
- libusb 1.0.27
- Python 3.12

Die folgende Installationsanleitung basiert auf der
funktionierenden Referenzumgebung. Eine vollstaendige
Neuinstallation auf einem leeren System wurde noch
nicht separat getestet.

## WSL Systemd

In der Datei /etc/wsl.conf muss folgender
Abschnitt vorhanden sein:

```ini
[boot]
systemd=true
```

Bereits vorhandene Konfiguration beibehalten.

Nach einer Aenderung WSL ueber Windows PowerShell
vollstaendig beenden:

```powershell
wsl --shutdown
```

Anschliessend Ubuntu erneut starten.

Kontrolle:

```bash
ps -p 1 -o comm=
systemctl is-active systemd-udevd.service
```

Erwartet werden systemd und active.

## Build-Abhaengigkeiten

Unter Ubuntu 24.04:

```bash
sudo apt update

sudo apt install \
    build-essential autoconf automake libtool \
    pkg-config git \
    libssl-dev libusb-1.0-0-dev libudev-dev \
    libreadline-dev libcurl4-openssl-dev \
    libxml2-dev zlib1g-dev \
    python3-dev python3-venv python-is-python3 cython3 \
    cifs-utils usbutils
```

Die Paketliste basiert auf den installierten Paketen
der Referenzumgebung und den configure.ac-Dateien
der verwendeten Source-Versionen.

Bei der Referenzinstallation schlug configure fuer libplist
zunaechst fehl, weil der Befehl python nicht vorhanden war.
python-is-python3 stellt diesen unter Ubuntu bereit.

## Ubuntu-Basispakete

In der Referenzumgebung sind zusaetzlich zu den
selbst kompilierten Komponenten folgende
Ubuntu-Pakete installiert:

```bash
sudo apt install usbmuxd libimobiledevice-utils libplist-utils
```

Diese Pakete bei einer Neuinstallation vor dem
Kompilieren der Source-Komponenten installieren.

Die Source-Versionen werden unter /usr/local
installiert. Die Ubuntu-Versionen verbleiben
unter /usr.

Nach Paketupdates muss kontrolliert werden,
ob systemd und udev weiterhin die gepatchte
usbmuxd-Version verwenden.

## Build-Reihenfolge

Die Reihenfolge beruecksichtigt die Abhaengigkeiten
zwischen den einzelnen Bibliotheken.

| Reihenfolge | Komponente | Git-Commit |
|---|---|---|
| 1 | libplist | 678b1a34693b86ae1787fa470dcb7203ffd0ef3f |
| 2 | libimobiledevice-glue | ecc0f1ba4fca96f3d7ef060b6c53f2e0bcfe829f |
| 3 | libusbmuxd | adf9c22b9010490e4b55eaeb14731991db1c172c |
| 4 | libtatsu | 726b6fa32fc86d56c9022b260df2de525a444aea |
| 5 | libimobiledevice | 149f7623c672c1fa73122c7119a12bfc0012f2ac |
| 6 | usbmuxd | 78a75a31a6c016782a7aeb82cc14b331a7adbc83 + ZLP-Patch |

## Source-Checkout

Die folgenden Befehle sind fuer eine Neuinstallation
vorgesehen. Bereits vorhandene Source-Verzeichnisse
werden nicht ueberschrieben.

Das Projektverzeichnis muss das heruntergeladene
iphone-backup-Repository enthalten.

```bash
cd ~/iphone-backup
mkdir -p src
cd src

git clone https://github.com/libimobiledevice/libplist.git
git -C libplist checkout --detach 678b1a34693b86ae1787fa470dcb7203ffd0ef3f

git clone https://github.com/libimobiledevice/libimobiledevice-glue.git
git -C libimobiledevice-glue checkout --detach ecc0f1ba4fca96f3d7ef060b6c53f2e0bcfe829f

git clone https://github.com/libimobiledevice/libusbmuxd.git
git -C libusbmuxd checkout --detach adf9c22b9010490e4b55eaeb14731991db1c172c

git clone https://github.com/libimobiledevice/libtatsu.git
git -C libtatsu checkout --detach 726b6fa32fc86d56c9022b260df2de525a444aea

git clone https://github.com/libimobiledevice/libimobiledevice.git
git -C libimobiledevice checkout --detach 149f7623c672c1fa73122c7119a12bfc0012f2ac

git clone https://github.com/libimobiledevice/usbmuxd.git
git -C usbmuxd checkout --detach 78a75a31a6c016782a7aeb82cc14b331a7adbc83
```

Alle Befehle muessen erfolgreich abgeschlossen werden.
Bei einem Fehler nicht mit dem Build fortfahren.

Der Detached-HEAD-Zustand ist beabsichtigt und stellt
sicher, dass die dokumentierten Source-Versionen
verwendet werden.

## Source-Versionen kontrollieren

```bash
cd ~/iphone-backup

for component in \
    libplist \
    libimobiledevice-glue \
    libusbmuxd \
    libtatsu \
    libimobiledevice \
    usbmuxd
do
    echo "=== $component ==="
    git -C "src/$component" rev-parse HEAD
    git -C "src/$component" describe --tags --always
    git -C "src/$component" status --short
done
```

Die Ergebnisse sind mit den dokumentierten
Source-Versionen abzugleichen.

Bei usbmuxd muss vor dem Build zusaetzlich
der ZLP-Patch eingespielt werden.

## Allgemeiner Build-Ablauf

Installationsprefix ist /usr/local.

Zuerst die fuenf Bibliothekskomponenten in der dokumentierten
Reihenfolge bauen und installieren; noch nicht usbmuxd.
Die Schleife bricht bei einem Fehler ab.

```bash
(
    set -e
    cd ~/iphone-backup/src
    for component in libplist libimobiledevice-glue libusbmuxd libtatsu libimobiledevice; do
        (
            cd "$component"
            ./autogen.sh --prefix=/usr/local
            make -j"$(nproc)"
            make check
            sudo make install
            sudo ldconfig
        )
    done
)
```

Nur wenn dieser Block erfolgreich war, mit dem ZLP-Patch
und dem usbmuxd-Build fortfahren.

Jeder Build-Schritt muss erfolgreich abgeschlossen
sein, bevor mit der naechsten Komponente begonnen wird.

usbmuxd benoetigt den gesondert dokumentierten ZLP-Patch.

netmuxd ist ausschliesslich fuer die experimentelle
WLAN-Anbindung vorgesehen und wird fuer USB-Backups
nicht benoetigt.

## ZLP-Patch installieren

Der Patch behebt ein Problem mit verlorenen USB
Zero-Length Packets (ZLP) bei der USB/IP-Weiterleitung
unter WSL2.

Referenzen:

- https://github.com/dorssel/usbipd-win/issues/924
- https://github.com/libimobiledevice/usbmuxd/pull/292

Originalautor: hamagharbi

Originaler Basis-Commit:

    78a75a31a6c016782a7aeb82cc14b331a7adbc83

Gepatchter Commit der Referenzumgebung:

    44756db0903cafd5afb5cbf5729ad7040f2416b5

### Patch-Datei kontrollieren

```bash
cd ~/iphone-backup

sha256sum patches/usbmuxd-44756db-zlp-workaround.patch
```

Erwartete SHA256-Pruefsumme:

    179cc9db73858eaea748404f8c29932187d2c28d4c8014541b01e177a2afd5e9

### Patch anwenden

Nur fuer eine Neuinstallation auf dem ungepatchten
Basis-Commit ausfuehren.

```bash
cd ~/iphone-backup/src/usbmuxd

git rev-parse HEAD
git status --short

git apply --check \
    ../../patches/usbmuxd-44756db-zlp-workaround.patch
```

Der Basis-Commit muss mit dem oben dokumentierten
Commit uebereinstimmen. Der Arbeitsbaum muss sauber sein.

Fuer git am muss eine gueltige lokale Git-Identitaet
konfiguriert sein.

```bash
git am ../../patches/usbmuxd-44756db-zlp-workaround.patch
```

Bei einem Fehler nicht mit dem Build fortfahren.

### Patch kontrollieren

```bash
git log -1 --oneline

git apply --reverse --check \
    ../../patches/usbmuxd-44756db-zlp-workaround.patch \
    && echo "PASS: Patch korrekt vorhanden"

git status --short
```

Der lokal erzeugte Commit-Hash kann aufgrund
unterschiedlicher Commit-Metadaten vom Commit der
Referenzumgebung abweichen.

Der erfolgreiche Reverse Apply Check bestaetigt,
dass die Aenderungen des Patches vorhanden sind.

### usbmuxd kompilieren

```bash
cd ~/iphone-backup/src/usbmuxd

./autogen.sh --prefix=/usr/local && \
make -j"$(nproc)" && \
make check
```

Anschliessend die erzeugte Binary kontrollieren:

```bash
./src/usbmuxd --version

nm ./src/usbmuxd | grep usb_get_max_packet_size
```

Referenzversion:

    1.1.1-90-g44756db

Der Git-Hash in der Versionsausgabe kann bei
einer lokalen Neuinstallation abweichen.

Vor der Installation einen eventuell laufenden
usbmuxd-Dienst stoppen und das iPhone trennen.
Keinen laufenden Backup-Vorgang unterbrechen.

```bash
sudo systemctl stop usbmuxd && \
sudo make install && \
sudo ldconfig && \
sudo systemctl daemon-reload && \
/usr/local/sbin/usbmuxd --version
```

Die Lizenzbedingungen des Patches sind in
[THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md)
dokumentiert.

## WSL Networking

Windows-Datei:

    %USERPROFILE%\.wslconfig

Konfiguration der Referenzumgebung:

```ini
[wsl2]
networkingMode=mirrored
```

Mirrored Networking ist Teil der getesteten
Umgebung, aber keine nachgewiesene zwingende
Voraussetzung fuer USB-Backups.

## USB/IP

Unter Windows muss usbipd-win installiert sein.

Projekt:

https://github.com/dorssel/usbipd-win

Installation ueber Windows PowerShell:

```powershell
winget install --interactive --exact dorssel.usbipd-win
```

Das iPhone per USB verbinden und entsperren.

```powershell
usbipd list
```

Die BUSID des iPhones ermitteln.
Die folgende BUSID ist nur ein Beispiel.

In einer administrativen PowerShell:

```powershell
usbipd bind --busid 1-2
```

Falls ein USB-Filtertreiber das normale Bind
verhindert, kann ein Force-Bind erforderlich sein:

```powershell
usbipd bind --busid 1-2 --force
```

Force-Bind war in der Referenzumgebung wegen
USBPcap erforderlich. Es ist nicht der Standard.

Bei laufender WSL-Instanz:

```powershell
usbipd attach --wsl --busid 1-2
```

Kontrolle unter Ubuntu:

```bash
lsusb
idevice_id -l
```

Vor jedem Attach die aktuelle BUSID kontrollieren.

USB/IP-Verbindung nach abgeschlossenem Backup
bei Bedarf trennen:

```powershell
usbipd detach --busid 1-2
```

## usbmuxd Dienstbenutzer

Vor der Inbetriebnahme kontrollieren:

```bash
getent passwd usbmux
getent group plugdev
```

In der Referenzumgebung existiert der Benutzer
usbmux mit der primaeren Gruppe plugdev.

Falls der Benutzer fehlt, nicht mit dem
Backup fortfahren. Zuerst die Installation
des Ubuntu-Basispakets usbmuxd kontrollieren.

## usbmuxd Systemd-Service

Installierte Source-Binary:

    /usr/local/sbin/usbmuxd

Systemd-Service:

    /usr/lib/systemd/system/usbmuxd.service

Erwarteter ExecStart:

    ExecStart=/usr/local/sbin/usbmuxd --user usbmux --systemd

Kontrolle:

```bash
systemctl cat usbmuxd.service
systemctl show usbmuxd.service \
    -p FragmentPath \
    -p UnitFileState \
    -p ExecStart \
    -p ActiveState
```

Der Dienst ist in der Referenzumgebung static.
Ein systemctl enable ist nicht erforderlich.

Der Dienst wird durch udev beim Anschluss
eines unterstuetzten Apple-Geraets gestartet.

Bei getrenntem iPhone kann der Dienst inactive sein.
Wenn das Geraet in lsusb sichtbar ist, der Dienst aber nicht
startet, kann er fuer den Test manuell gestartet werden:

```bash
sudo systemctl start usbmuxd
sudo journalctl -u usbmuxd -n 30 --no-pager
```

Die Source-Installation schreibt die Service-Datei und die
udev-Regel an Pfade, die auch vom Ubuntu-Paket verwaltet
werden. Ein Paketupdate kann diese Dateien ersetzen.
ExecStart und udev-Regeln danach erneut kontrollieren.

## udev-Regeln

Datei:

    /usr/lib/udev/rules.d/39-usbmuxd.rules

Die Regeln muessen den systemd-Service beim
Anschluss des iPhones aktivieren.

Beim Entfernen des Geraets wird in der
Referenzumgebung folgender Befehl verwendet:

    /usr/local/sbin/usbmuxd -x

Nach der Source-Installation bei getrenntem iPhone:

```bash
sudo systemctl daemon-reload
sudo udevadm control --reload-rules
```

Anschliessend das iPhone erneut verbinden.

## Pairing-Verzeichnis

    /var/lib/lockdown

Kontrolle:

```bash
stat -c '%A %a %U:%G %n' /var/lib/lockdown
```

Eigentuemer der Referenzumgebung:

    usbmux:plugdev

Pairing-Dateien enthalten vertrauliche Schluessel.
Nicht veroeffentlichen oder in Git einchecken.

Berechtigungen nicht unkontrolliert aendern.
Der Zugriff auf private Pairing-Dateien muss
auf berechtigte Benutzer beschraenkt bleiben.

## Installierte Programme und Bibliotheken kontrollieren

```bash
type -a usbmuxd
type -a idevicebackup2

/usr/local/sbin/usbmuxd --version

ldd /usr/local/sbin/usbmuxd
ldd /usr/local/bin/idevicebackup2
```

Erwartete Programme:

    /usr/local/sbin/usbmuxd
    /usr/local/bin/idevicebackup2

Die selbst kompilierten libimobiledevice-Bibliotheken
muessen aus /usr/local/lib geladen werden.

OpenSSL, libusb und weitere Systembibliotheken
koennen aus den Ubuntu-Systemverzeichnissen stammen.

Bei abweichenden Programmpfaden oder Bibliotheken
nicht mit dem Backup fortfahren.

## USB-Pairing und Kontrolle

    unset USBMUXD_SOCKET_ADDRESS
    idevice_id -l
    idevicepair validate
    ideviceinfo -k DeviceName

Bei erstmaligem Pairing:

    idevicepair pair

Vertrauensabfrage am entsperrten iPhone bestaetigen.

## Python-Verifikationsumgebung

    cd ~/iphone-backup
    python3 -m venv .venv-backupcheck
    source .venv-backupcheck/bin/activate
    python -m pip install -r requirements.txt

Versionskontrolle:

    python -c "import cryptography; print(cryptography.__version__)"

## Sicherheitsanforderungen

- Backup-Verschluesselung beibehalten.
- Backup-Passwort nicht in Scripts oder Logs speichern.
- Pairing-Dateien vor unbefugtem Zugriff schuetzen.
- Entschluesselte temporaere Dateien nur lokal ablegen.
- Keine unkontrollierten Updates der funktionierenden
  usbmuxd-Referenzversion durchfuehren.
