# iPhone Backup – Projektübersicht

Dokumentationsversion: 1.0.1 (Entwurf)
Stand: 2026-12-28
Status: USB-Backup erfolgreich getestet

## Zielsetzung

- Lokale verschlüsselte iPhone-Backups ohne iTunes.
- Keine kostenpflichtige Backup-Software oder Abonnements.
- Direkte Speicherung auf einer Synology NAS.
- Sicherung der WhatsApp-Daten.
- Unterstützung inkrementeller Backups.
- Langfristig automatisierte Backups über WLAN.
- Unabhängige lokale Verifikation der Backup-Daten.

## Testumgebung

- Host: WSL2-Host
- Windows Build: 26300.10253
- WSL: 3.0.5.0
- Linux: Ubuntu 24.04.5
- Kernel: 6.18.58.1-microsoft-standard-WSL2
- WSL Networking: mirrored
- iPhone: anonymisiertes Testgeraet
- Modell: iPhone12,8 (iPhone SE 2. Generation)
- iOS: 27.3
- UDID: lokal mit `idevice_id -l` ermitteln
- NAS: 192.0.2.10 (Dokumentationsbeispiel)
- SMB-Freigabe: ibackup (Beispiel)
- Mountpoint: /mnt/nas/ibackup

## Architektur USB

iPhone
  -> USB
  -> Windows usbipd-win
  -> WSL2 USB/IP
  -> gepatchter usbmuxd
  -> libimobiledevice / idevicebackup2
  -> CIFS
  -> Synology NAS

## Geplante Architektur WLAN

iPhone
  -> WLAN / Bonjour / MobileDevice
  -> netmuxd
  -> libimobiledevice / idevicebackup2
  -> CIFS
  -> Synology NAS

## Projektverzeichnisse

~/iphone-backup/
    src/                  Quellcode der Komponenten
    scripts/              Backup- und Verifikationsscripts
    config/               Konfiguration und WLAN-Pairing
    docs/                 Technische Dokumentation
    logs/                 Test- und Backup-Protokolle
    tests/                Testdaten und Testscripts
    .venv-backupcheck/     Python-Verifikationsumgebung

## Projektstatus

- [x] USB/IP unter WSL2
- [x] USB-Pairing
- [x] Selbst kompilierte libimobiledevice-Komponenten
- [x] ZLP-Workaround fuer usbmuxd
- [x] Verschluesseltes Backup auf Synology
- [x] Kryptografische Passwortpruefung
- [x] Vollstaendige Manifest-Entschluesselung
- [x] SQLite-Integritaetspruefung
- [x] Dateibestandspruefung
- [x] Erfolgreiches inkrementelles USB-Backup
- [x] Verifikation nach inkrementellem Backup
- [x] WhatsApp-Dateien im Ausgangsbackup nachgewiesen
- [ ] WhatsApp-Datenbank inhaltlich verifizieren
- [ ] Integritaet aller einzelnen Dateiinhalte
- [ ] Erfolgreiches WLAN-Backup
- [ ] Automatisierung
- [ ] Langzeitstabilitaet
- [ ] Wiederherstellungstest

## Referenzstand

Am 28.12.2026 wurde ein inkrementelles USB-Backup
erfolgreich mit Exit-Code 0 abgeschlossen.

Die anschliessende Verifikation ergab 219540
referenzierte und vorhandene regulaere Dateien.

Fehlende Dateien: 0

Dieser Stand dient als funktionierende USB-Referenz.
Ein vollstaendiger Wiederherstellungstest steht noch aus.
