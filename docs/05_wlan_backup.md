# WLAN-Backup – Entwicklungsstand

Stand: 2026-12-28
Status: Experimentell

## Ziel

Inkrementelle verschluesselte iPhone-Backups
ueber WLAN direkt auf die Synology NAS.

Die funktionierende USB-Implementierung bleibt
als Referenz unveraendert.

## Netzwerk

- iPhone: iphone.local (Beispiel)
- iPhone-IP im Test: 192.0.2.20
- WSL-IP im Test: 192.0.2.30
- Bonjour-Service: _apple-mobdev2._tcp
- Lockdown-Port: 62078
- WSL Networking: mirrored
- Avahi aktiv

Die genannten IP-Adressen sind reservierte Dokumentationsbeispiele.
IP-Adressen koennen sich durch DHCP aendern.

## netmuxd

Repository:

    https://github.com/jkcoxson/netmuxd

Version: 0.4.4
Commit: a59ccad790af0af3354ccf264aa96378f8395de8

Nur fuer WLAN-Experimente: Avahi-Werkzeuge und einen
aktuellen Rust/Cargo-Toolchain mit Unterstuetzung fuer
Edition 2024 installieren (Rust 1.85 oder neuer;
Abhaengigkeiten koennen eine neuere Version verlangen).

    sudo apt install avahi-daemon avahi-utils
    sudo systemctl start avahi-daemon
    cd ~/iphone-backup/src
    git clone https://github.com/jkcoxson/netmuxd.git
    cd netmuxd
    git checkout --detach a59ccad790af0af3354ccf264aa96378f8395de8
    cargo build --release --locked

Die Neuinstallation mit diesem Ablauf ist noch nicht
separat getestet. Bei einem fehlenden oder inkompatiblen
Cargo.lock nicht stillschweigend andere Versionen verwenden.

Binary:

    ~/iphone-backup/src/netmuxd/target/release/netmuxd

Keine systemweite Installation.

## Pairing

USB-Pairing erfolgreich.

WLAN-Lockdown-Einstellungen:

- EnableWifiConnections: true
- SupportsWifi: true
- SupportsWifiSyncing: true

netmuxd verwendet eine separate Kopie der
Pairing-Dateien unter:

    ~/iphone-backup/config/lockdown

Verzeichnisrechte: 700
Dateirechte: 600

Die Originaldateien unter /var/lib/lockdown
bleiben unveraendert.

Bei einer Neuinstallation nach erfolgreichem USB-Pairing
und noch nicht vorhandener Kopie (IPHONE_UDID zuvor setzen):

    install -d -m 700 ~/iphone-backup/config/lockdown
    sudo install -m 600 -o "$(id -u)" -g "$(id -g)" \
        "/var/lib/lockdown/${IPHONE_UDID}.plist" \
        /var/lib/lockdown/SystemConfiguration.plist \
        "$HOME/iphone-backup/config/lockdown/"

Eine bestehende netmuxd-Identitaet nicht ueberschreiben.

## netmuxd manuell starten

Terminal 1:

    umask 077
    install -d -m 700 ~/iphone-backup/logs ~/iphone-backup/config/run
    cd ~/iphone-backup/src/netmuxd

    RUST_LOG=debug,mdns_sd=warn ./target/release/netmuxd \
        --disable-usb \
        --plist-storage "$HOME/iphone-backup/config/lockdown" \
        --socket-path "$HOME/iphone-backup/config/run/netmuxd.sock" \
        2>&1 | tee ~/iphone-backup/logs/netmuxd-wlan-$(date +%Y%m%d-%H%M%S).log

Terminal 2:

    export USBMUXD_SOCKET_ADDRESS="UNIX:$HOME/iphone-backup/config/run/netmuxd.sock"

    idevice_id -n
    idevicepair -n validate
    ideviceinfo -n -k DeviceName

Der Prefix UNIX: ist erforderlich.
Der private Socket-Ordner ist eine Schutzmassnahme gegen
Zugriffe anderer lokaler Benutzer; der Referenztest
verwendete noch /tmp/netmuxd-test.sock.
Mit ss -lxnp und ss -ltnp die Listener pruefen.
Keine zusaetzlichen netmuxd-TCP-Listener ins LAN freigeben.

Fuer die Rueckkehr zur USB-Referenz:

    unset USBMUXD_SOCKET_ADDRESS

## Bisherige WLAN-Ergebnisse

- Bonjour-Erkennung erfolgreich.
- Pairing-Validierung ueber WLAN erfolgreich.
- DeviceName-Abfrage erfolgreich.
- WLAN-Backups bei ca. 10 und 18 Prozent abgebrochen.
- MobileBackup2 SSL-Fehler -4.
- Heartbeat-Timeouts beobachtet.
- Kein eindeutiger Nachweis, dass Heartbeat-Timeouts
  den konkreten Backup-Abbruch verursacht haben.
- Test ohne Heartbeat scheiterte beim Protokollaustausch.
- Weiterer Lauf bei ca. 51 Prozent wegen vollem
  Windows-Laufwerk C: abgebrochen.
- Spaeterer WLAN-Test auf NAS scheiterte ebenfalls.

Heartbeat bleibt vorerst aktiviert.

## Naechster Test

Voraussetzung ist jetzt erfuellt:

Ein erfolgreich abgeschlossenes und verifiziertes
inkrementelles USB-Backup liegt auf der NAS.

Vor WLAN-Experimenten moeglichst NAS-Snapshot erstellen.

Geplanter Test nach erfolgreicher WLAN-Verbindungspruefung:

NAS_IP, NAS_SHARE und IPHONE_UDID wie in [USB-Backup](03_usb_backup.md)
setzen; die UDID ueber `idevice_id -n` ermitteln.

    umask 077
    install -d -m 700 ~/iphone-backup/logs
    set -o pipefail

    if findmnt -rn -M /mnt/nas/ibackup -t cifs \
        -S "//${NAS_IP}/${NAS_SHARE}" >/dev/null; then

        if [ -z "${IPHONE_UDID:-}" ] || \
           [ "${IPHONE_UDID}" = "HIER_EIGENE_UDID_EINTRAGEN" ] || \
           [ ! -f "/mnt/nas/ibackup/${IPHONE_UDID}/Manifest.db" ]; then
            echo "ERROR: Kein vorhandenes Backup fuer diese UDID!"
        else
            time idevicebackup2 -n \
                -u "${IPHONE_UDID}" \
                backup /mnt/nas/ibackup \
                2>&1 | tee ~/iphone-backup/logs/backup-wlan-$(date +%Y%m%d-%H%M%S).log

            echo "Exit-Code: $?"
        fi
    else
        echo "ERROR: NAS nicht eingebunden!"
    fi

Dieser Test steht noch aus.

## Erfolgskriterien

- Backup Successful.
- Exit-Code 0
- Keine unerwarteten Verbindungsabbrueche
- Aktualisierter Backup-Zeitstempel
- Erfolgreiche Verifikation mit verify_backup.py
- Wiederholbarkeit

## Offene Fragen

- Stabilitaet von netmuxd bei laengeren Transfers
- Einfluss des iPhone-Sperrzustands
- Einfluss des WLAN-Energiesparverhaltens
- Einfluss von WSL Mirrored Networking
- Zuverlaessige automatische Geraeteerkennung
- Spaeterer unbeaufsichtigter Backup-Betrieb

Der USB-ZLP-Patch betrifft den USB-Transport.
Eine Behebung der WLAN-Probleme durch diesen Patch
wird nicht vorausgesetzt.
