# Fehleranalyse und ZLP-Workaround

Stand: 2026-12-28

## Fehler 1: WSL-Festplatte voll

Ein frueherer WLAN-Backup-Lauf wurde bei ca. 51 Prozent
abgebrochen, weil das Windows-Laufwerk C: voll war.

Die nominelle Groesse der virtuellen WSL-Festplatte
entspricht nicht dem tatsaechlich verfuegbaren
Speicherplatz des Windows-Hosts.

Massnahmen:

- Teilbackup auf NAS verschoben.
- Uebertragung mittels rsync verifiziert.
- WSL-VHDX kompaktiert.
- Weitere Backups direkt auf CIFS-NAS.

## Fehler 2: Langsame CIFS-Rename-Operationen

Beim grossen USB-Backup dauerte die abschliessende
Verschiebung aus Snapshot in die Zielverzeichnisse
mehrere Stunden.

Diagnose:

- Prozess wartete auf CIFS-Operationen.
- SMB-Zaehler zeigten fortlaufende Aktivitaet.
- strace bestaetigte erfolgreiche rename-Aufrufe.
- Einzelne rename-Aufrufe dauerten ca. 15-27 ms.
- Snapshot-Dateibestand nahm kontinuierlich ab.

Es handelte sich nicht um einen vollstaendigen Stillstand.

## Fehler 3: USB/IP ZLP-Problem

Symptome:

    ERROR: Could not receive from mobilebackup2 (-4)
    Backup Aborted.
    Mux error (-8)

usbmuxd-Journal:

    handleMuxInput expected 49152 bytes, received 65004
    detected duplicate packet

MobileBackup2 -4 ist ein SSL-Fehler.
Lockdown -8 ist ein MUX-Fehler.

Das Problem trat auch beim kurzen info-Aufruf auf.
Dadurch war eine Reproduktion ohne erneutes
mehrstuendiges Backup moeglich.

## Relevante Upstream-Referenzen

- https://github.com/dorssel/usbipd-win/issues/924
- https://github.com/libimobiledevice/usbmuxd/pull/292

Patch:

    4afca63
    device: Don't rely on zero-length packets for client data

Der Workaround vermeidet USB-Transfers, deren Laenge
ein exaktes Vielfaches der USB-MaxPacketSize ist,
indem das letzte Byte separat gesendet wird.

Damit wird die Abhaengigkeit von Zero-Length Packets
in diesem Uebertragungspfad vermieden.

## Patch uebernehmen

Ausgangscommit:

    78a75a3

Lokaler Branch:

    fix-usbipd-zlp-local

Lokaler Patch-Commit:

    44756db

Historisch ausgefuehrte Befehle:

    cd ~/iphone-backup/src/usbmuxd
    git switch -c fix-usbipd-zlp-local
    git fetch origin refs/pull/292/head
    git cherry-pick 4afca63

Der Branch existierte in der Referenzumgebung bereits.
Fuer eine Neuinstallation ausschliesslich die Anleitung
in [02_installation.md](02_installation.md) verwenden.

## Build

    make clean
    rm -rf autom4te.cache
    ./autogen.sh --prefix=/usr/local
    make -j"$(nproc)"
    make check

Der Autoconf-Cache musste entfernt werden, weil
ansonsten die alte Versionsnummer erhalten blieb.

Kontrolle:

    ./git-version-gen
    ./src/usbmuxd --version
    nm src/usbmuxd | grep usb_get_max_packet_size

    objdump -d --disassemble=device_client_process src/usbmuxd \
        | grep -B 5 -A 15 usb_get_max_packet_size

Erwartete Version:

    1.1.1-90-g44756db

## Installation

Kein aktives Backup.
iPhone vor dem Austausch trennen.

    sudo systemctl stop usbmuxd

    sudo cp -an /usr/local/sbin/usbmuxd \
        /usr/local/sbin/usbmuxd.original-78a75a3

    sudo install -m 0755 src/usbmuxd /usr/local/sbin/usbmuxd

Nur die Binary wurde ausgetauscht.
Systemd, udev und Pairing-Dateien blieben unveraendert.

## SHA256 Referenzwerte

Original:

    4e102dc2e854faa74176eeb4bef9b67af64942c221448d03277f171acb4e60ff

Gepatchte Binary:

    4ec36db05a73fb94f75a2ca929fa0e429ac5ded3889bad4b442d353b80c87b6f

Diese Werte gelten fuer die konkret gebauten Binaries.
Ein erneuter Build muss nicht byteidentisch sein.

## Rollback

Nur bei Bedarf und ohne aktives Backup.
Diese Befehle setzen die oben angelegte Original-Binary
voraus. Bei einer Neuinstallation direkt mit dem Patch
existiert diese Sicherung nicht automatisch.

iPhone trennen, dann:

    sudo systemctl stop usbmuxd

    sudo cp -a /usr/local/sbin/usbmuxd.original-78a75a3 \
        /usr/local/sbin/usbmuxd

    /usr/local/sbin/usbmuxd --version

Anschliessend iPhone wieder verbinden und
USB/IP-Attach durchfuehren.

Die Originalversion weist das bekannte
Kommunikationsproblem auf.

## Ergebnis des ZLP-Workarounds

- Urspruenglicher MUX-Fehler nicht mehr reproduziert.
- Pairing nach MobileBackup2-Abfrage weiterhin gueltig.
- Inkrementelles USB-Backup mit Exit-Code 0.
- Backup-Zeitstempel am iPhone aktualisiert.
- Keine neuen usbmuxd-Journalmeldungen im Kontrollzeitraum.
- Nachtraegliche Manifest- und Dateibestandspruefung OK.

Der Workaround ist praktisch erfolgreich getestet.
Ein kontrollierter A/B-Test und Langzeitnachweis
stehen noch aus.

## Fehler 4: idevicebackup2 info und Passwort

Fehlermeldung:

    ErrorCode 207: Invalid password when restoring encrypted backup
    MKBKeyBagUnlock error (-3)

Quellcodeanalyse in:

    src/libimobiledevice/tools/idevicebackup2.c

CMD_INFO sendet:

    mobilebackup2_send_request(
        mobilebackup2, "Info", udid, source_udid, NULL);

Das Passwort wird bei diesem Kommando nicht uebermittelt.

Auch BACKUP_PASSWORD loest dieses Problem nicht.

CMD_RESTORE und CMD_UNBACK besitzen dagegen
eine Passwortverarbeitung.

Das korrekte Backup-Passwort wurde anschliessend
unabhaengig vom iPhone mit verify_backup.py
kryptografisch nachgewiesen.

ErrorCode 207 ist hier kein Nachweis fuer ein
falsches Passwort oder ein beschaedigtes Backup.
