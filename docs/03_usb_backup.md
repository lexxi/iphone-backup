# USB-Backup und Verifikation

Stand: 2026-12-28

## NAS-Speicher

Die IP-Adresse 192.0.2.10 ist ein reserviertes Dokumentationsbeispiel.
Vor Ausfuehrung die eigenen Werte setzen; keine Zugangsdaten speichern.

    NAS_IP=192.0.2.10
    NAS_SHARE=ibackup
    NAS_USER=backupuser
    IPHONE_UDID='HIER_EIGENE_UDID_EINTRAGEN'

Die UDID mit `idevice_id -l` ermitteln. Die Variablen gelten pro Shell.

SMB-Freigabe:

    "//${NAS_IP}/${NAS_SHARE}"

Mountpoint:

    /mnt/nas/ibackup

Mount:

    sudo mkdir -p /mnt/nas/ibackup

    sudo mount -t cifs "//${NAS_IP}/${NAS_SHARE}" \
        /mnt/nas/ibackup \
        -o username="${NAS_USER}",vers=3.0,uid=$(id -u),gid=$(id -g),file_mode=0600,dir_mode=0700

Das NAS-Passwort wird interaktiv eingegeben.

Mount pruefen:

    findmnt -M /mnt/nas/ibackup

Vor jedem Backup muss der korrekte CIFS-Mount
verifiziert werden.

Ohne diese Kontrolle besteht die Gefahr, dass das
Backup lokal auf der WSL-Festplatte gespeichert wird.

## USB-Verbindung pruefen

    unset USBMUXD_SOCKET_ADDRESS
    /usr/local/sbin/usbmuxd --version
    idevice_id -l
    idevicepair -u "${IPHONE_UDID}" validate
    ideviceinfo -u "${IPHONE_UDID}" -k DeviceName
    ideviceinfo -u "${IPHONE_UDID}" -q com.apple.mobile.backup

usbmuxd-Version der Referenzumgebung:

    1.1.1-90-g44756db

Der Git-Hash kann bei einer lokalen Anwendung
des ZLP-Patches abweichen.

Entscheidend sind der dokumentierte Basis-Commit,
der erfolgreich angewendete ZLP-Patch und die
Verwendung der Source-Binary unter /usr/local/sbin.

## Backup-Verschluesselung

Der dokumentierte Backup-Ablauf und das
Verifikationsscript sind fuer verschluesselte
iPhone-Backups vorgesehen.

Verschluesselungsstatus kontrollieren:

```bash
ideviceinfo -u "${IPHONE_UDID}" \
    -q com.apple.mobile.backup
```

Erwarteter Eintrag:

    WillEncrypt: true

Falls die Backup-Verschluesselung noch nicht
aktiviert ist:

```bash
idevicebackup2 -u "${IPHONE_UDID}" -i encryption on
```

Das Passwort interaktiv eingeben und sicher
aufbewahren.

Ist die Verschluesselung bereits aktiv,
muss das vorhandene Passwort bekannt sein.

Das Passwort nicht als Kommandozeilenargument
angeben und nicht in Scripts, Logs oder
Git-Repositories speichern.

Ohne das korrekte Passwort kann ein
verschluesseltes Backup nicht wiederhergestellt
oder mit dem Verifikationsscript geprueft werden.

## Verschluesseltes Erstbackup

Vor dem ersten Backup:

- USB-Verbindung und Pairing kontrollieren.
- Backup-Verschluesselung kontrollieren.
- Ausreichend freien NAS-Speicher sicherstellen.
- NAS-Mount kontrollieren.
- Stabile Stromversorgung sicherstellen.
- Automatischen Standby des Hosts vermeiden.

Das folgende Beispiel ist fuer ein neues
Backup ohne vorhandenen Backup-Datenbestand
vorgesehen.

```bash
umask 077
install -d -m 700 ~/iphone-backup/logs
set -o pipefail

if findmnt -rn -M /mnt/nas/ibackup -t cifs \
    -S "//${NAS_IP}/${NAS_SHARE}" >/dev/null; then

    if [ -z "${IPHONE_UDID:-}" ] || \
       [ "${IPHONE_UDID}" = "HIER_EIGENE_UDID_EINTRAGEN" ]; then

        echo "ERROR: IPHONE_UDID nicht gesetzt!"

    elif [ -e "/mnt/nas/ibackup/${IPHONE_UDID}" ]; then

        echo "ERROR: Backup-Verzeichnis existiert bereits!"

    else

        time idevicebackup2 \
            -u "${IPHONE_UDID}" \
            backup --full /mnt/nas/ibackup \
            2>&1 | tee ~/iphone-backup/logs/backup-full-$(date +%Y%m%d-%H%M%S).log

        echo "Exit-Code: $?"

    fi
else
    echo "ERROR: NAS nicht eingebunden!"
fi
```

Falls erforderlich, den Geraetecode am iPhone
eingeben.

Ein Erstbackup kann mehrere Stunden dauern.
Insbesondere das Verschieben vieler kleiner
Dateien auf einem SMB-Netzlaufwerk kann
erhebliche Zeit beanspruchen.

Eine laengere Phase ohne sichtbaren Fortschritt
bedeutet nicht automatisch, dass der
Backup-Prozess haengt.

Das iPhone waehrend des Backups nicht trennen.

Nach Abschluss die unten dokumentierten
Erfolgskriterien kontrollieren und das Backup
mit verify_backup.py verifizieren.

Ein vollstaendiges Erstbackup mit der gepatchten
usbmuxd-Version wurde in der Referenzumgebung
noch nicht separat durchgefuehrt.

Erfolgreich getestet wurde ein inkrementelles
Backup auf Basis des zuvor lokal verifizierten
Ausgangsbackups.

## Inkrementelles Backup

Vor weiteren Backup-Experimenten nach Moeglichkeit
einen NAS-Snapshot des vorhandenen Backups erstellen.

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
            time idevicebackup2 \
                -u "${IPHONE_UDID}" \
                backup /mnt/nas/ibackup \
                2>&1 | tee ~/iphone-backup/logs/backup-usb-$(date +%Y%m%d-%H%M%S).log

            echo "Exit-Code: $?"
        fi
    else
        echo "ERROR: NAS nicht eingebunden!"
    fi

Kein --full fuer inkrementelle Backups verwenden.

Falls erforderlich, den Geraetecode am iPhone eingeben.

Waehrend des Backups keine parallelen Experimente
mit dem iPhone oder usbmuxd durchfuehren.

## Erfolgskriterien

- Backup Successful.
- Exit-Code 0
- LastiTunesBackupDate aktualisiert
- USB-Kommunikation weiterhin funktionsfaehig
- Keine neuen MUX-Paketfehler
- Anschliessende Backup-Verifikation erfolgreich

## Backup-Verifikation

    cd ~/iphone-backup
    source .venv-backupcheck/bin/activate

    time env TMPDIR=/tmp python scripts/verify_backup.py \
        "/mnt/nas/ibackup/${IPHONE_UDID}"

Version 0.1.0:

- BackupKeyBag parsen
- Passwortschluessel ableiten
- Protection Class entsperren
- ManifestKey entsperren
- SQLite-Header entschluesseln

Version 0.2.0:

- Alle Funktionen aus Version 0.1.0
- Manifest.db vollstaendig entschluesseln
- PRAGMA integrity_check
- Manifest-Statistik
- WhatsApp-Domains identifizieren
- ChatStorage.sqlite lokalisieren
- Physische Backup-Dateien abgleichen
- Temporaere Datenbank automatisch entfernen

Version 0.2.1:

- Leere Dateiinventare werden nicht mehr als erfolgreich gemeldet.
- Der dokumentierte iPhone-Referenztest verwendete Version 0.2.0.

Die Originaldaten auf dem NAS werden nicht veraendert.
Nur bei beendetem Backup oder auf einem konsistenten
NAS-Snapshot verifizieren; nicht gleichzeitig schreiben.
Sicherstellen, dass /tmp lokal liegt und ausreichend Platz
fuer die entschluesselte Manifest.db hat.

Die Passwortabfrage erfolgt lokal ueber getpass.

## Kryptografische Parameter des getesteten Backups

- Manifest-Version: 10.0
- KeyBag-Version: 5
- KeyBag-Typ: 1
- BackupKeyBag: 1712 Bytes
- ManifestKey: 44 Bytes
- PBKDF2-HMAC-SHA256: 10000000 Iterationen
- PBKDF2-HMAC-SHA1: 10000 Iterationen
- Manifest Protection Class: 3
- Class 3 WRAP: 2
- AES Key Unwrap
- AES-256-CBC fuer Manifest.db

## Testergebnis 1: Ausgangsbackup

Datum: 27./28.12.2026

- Laufzeit: 7h 07m 28s
- Empfangene Dateien: 219572
- Protokollabschluss: MobileBackup2 SSL-Fehler -4
- Exit-Code: 255
- SnapshotState: finished
- Snapshot-Verzeichnis nicht mehr vorhanden
- Backup-Daten: rund 54 GiB

Nachtraegliche lokale Verifikation:

- Passwort korrekt
- ManifestKey erfolgreich entsperrt
- Manifest.db vollstaendig entschluesselt
- Entschluesselte Datenbank: 380616704 Bytes
- SQLite-Integritaetspruefung: OK
- Manifest-Eintraege: 274387
- Erwartete regulaere Dateien: 219566
- Vorhandene regulaere Dateien: 219566
- Fehlende regulaere Dateien: 0
- Verifikationsdauer: 2m 29s

## WhatsApp im Ausgangsbackup

AppDomain-net.whatsapp.WhatsApp:
79 Eintraege

AppDomainGroup-group.net.whatsapp.WhatsApp.shared:
60722 Eintraege

ChatStorage.sqlite:
7c7fba66680ef796b916b067077cc246adacf01d

ChatStorage.sqlite.backup:
f57704400f41c73ea04c241521c5f232a5e3cfd9

Beide Dateien waren physisch vorhanden.
Die Inhalte wurden noch nicht entschluesselt.

## Testergebnis 2: Inkrementelles USB-Backup

Datum: 28.12.2026

usbmuxd: 1.1.1-90-g44756db

- Backup-Modus: Incremental
- Verschluesselung: aktiv
- MobileBackup2-Protokoll: 2.1
- Empfangene Dateien: 450
- Laufzeit: 22m 52.575s
- Backup Successful.
- Exit-Code: 0
- Pairing anschliessend gueltig
- LastiTunesBackupDate erfolgreich aktualisiert
- Keine neuen usbmuxd-Journalmeldungen im Kontrollzeitraum

Logdatei:

    logs/backup-usb-test02-zlp.log

## Verifikation nach inkrementellem Backup

- Physische Backup-Dateien: 219540
- Erwartete regulaere Dateien: 219540
- Vorhandene regulaere Dateien: 219540
- Fehlende regulaere Dateien: 0
- Manifest and file inventory verified
- Verifikationsdauer: 2m 16.596s

Ergebnis: PASS

## Release-Verifikation v0.2.1

Erfolgreicher Nachtest des bestehenden NAS-Backups
mit verify_backup.py v0.2.1 aus dem Public-Repository.

- Erwartete Dateien: 219540
- Vorhandene Dateien: 219540
- Fehlende Dateien: 0
- Laufzeit: 14m 54.613s
- Exit-Code: 0
- Temporaere Datenbank entfernt
- Backup-Dateien unveraendert

## Grenzen der Verifikation

Die Manifest-Datenbank und die Existenz aller
referenzierten regulaeren Dateien (flags = 1) wurden geprueft.
Das Script unterstuetzt das getestete verschluesselte
Backup-Format mit zweistufiger PBKDF2-Ableitung und WRAP = 2
fuer die Manifest-Protection-Class. Andere Formate sind
nicht separat getestet.
Status.plist und der Protokollabschluss werden vom Script
nicht verifiziert. Die oben genannten Erfolgskriterien
muessen unabhaengig kontrolliert werden.

Nicht nachgewiesen sind:

- Integritaet aller einzelnen verschluesselten Dateiinhalte
- Inhaltliche Integritaet der WhatsApp-Datenbank
- Vollstaendige Wiederherstellbarkeit des iPhones
- Langzeitstabilitaet mehrerer Backup-Zyklen

Ein Restore-Test wurde nicht durchgefuehrt.
