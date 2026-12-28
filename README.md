# iPhone Backup

Lokale verschlüsselte iPhone-Backups unter Linux/WSL2
mit direkter Speicherung auf einer Synology NAS.

## Version 1.0.1 – Entwurf

Technischer Referenzstand: v1.0.0 (2026-12-28).

### Erfolgreich getestet

- USB/IP unter WSL2
- libimobiledevice aus selbst kompilierten Quellen
- usbmuxd mit ZLP-Workaround
- Verschlüsselte inkrementelle USB-Backups
- Direkte Speicherung auf Synology via CIFS
- Kryptografische Backup-Passwortprüfung
- Manifest-Entschlüsselung und SQLite-Integritätsprüfung
- Vollständigkeitsprüfung des Dateibestands

### Referenztest

Der iPhone-Referenztest verwendete verify_backup.py v0.2.0.
Die Version v0.2.1 schließt zusätzlich leere Dateiinventare aus.

- Backup-Laufzeit: 22m 53s
- Exit-Code: 0
- Verifizierte Dateien: 219540
- Fehlende Dateien: 0
- Verifikationsdauer: 2m 17s

### Offene Entwicklungspunkte

- WLAN-Backup mittels netmuxd
- WhatsApp-Datenbankverifikation
- Individuelle Dateiintegritätsprüfung
- Automatisierung
- Langzeitstabilität
- Wiederherstellungstest

## Dokumentation

- [Projektübersicht](docs/01_projektuebersicht.md)
- [Installation](docs/02_installation.md)
- [USB-Backup](docs/03_usb_backup.md)
- [Fehleranalyse](docs/04_fehleranalyse.md)
- [WLAN-Backup](docs/05_wlan_backup.md)
- [Source-Versionen](docs/06_source_versions.md)

## Upstream-Projekte

- https://github.com/libimobiledevice
- https://github.com/jkcoxson/netmuxd
- https://github.com/dorssel/usbipd-win

## Sicherheit

Die Dokumentation verwendet anonymisierte Beispielwerte.
Vor einer öffentlichen Freigabe müssen Lizenzierung und Git-Historie
separat geprüft werden.

Pairing-Dateien, private Schlüssel, Passwörter,
Backup-Daten und Logs werden nicht versioniert.

Die Verifikation nur bei beendetem Backup oder auf einem konsistenten
NAS-Snapshot durchführen. Das Script prüft nicht den Protokollabschluss
oder Status.plist.

Temporär entschlüsselte Datenbanken werden regulär gelöscht, aber nicht
sicher überschrieben. Bei abruptem Prozessabbruch können sie zurückbleiben.
Konsolenausgaben können private Backup-Pfade und Dateiinformationen enthalten.

Ein erfolgreiches Backup mit Dateibestandsprüfung
ersetzt keinen vollständigen Wiederherstellungstest.

## Lizenz / License

Die eigenen Python-Scripts und die Dokumentation stehen unter der
[MIT-Lizenz](LICENSE).

Der enthaltene usbmuxd-Patch steht unverändert unter
GPL-2.0-only OR GPL-3.0-only.

Weitere Informationen: [Third-Party Notices](THIRD_PARTY_NOTICES.md).

The original Python scripts and documentation are licensed under MIT.
The included usbmuxd patch retains its original dual GPL license.
