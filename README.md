# Google Drive Tray Indicator for Linux (rclone + systemd)

Eine leichtgewichtige Linux-System-Tray-Anwendung (GTK 3 / AyatanaAppIndicator3), die eine bestehende `rclone mount` systemd-User-Unit steuert und überwacht.

## Funktionen

* **Live-Status-Icon im System-Tray:** Zeigt auf einen Blick, ob Google Drive getrennt (rot), verbunden (grün) oder aktiv am Synchronisieren (blau) ist.
* **Transfer-Übersicht im Menü:** Zeigt die bis zu 5 aktuell laufenden Dateiübertragungen inklusive Fortschritt und Geschwindigkeit direkt im Kontextmenü an.
* **Detailliertes Sync-Fenster:** Live-Tabelle (`Gtk.TreeView`) aller laufenden Up- und Downloads mit Fortschrittsbalken, Dateigröße, Geschwindigkeit, Restzeit (ETA) und VFS-Warteschlange.
* **5-stufige Bandbreitendrossel:** Begrenzt Upload & Download im laufenden Betrieb über die rclone Remote-Control-API (`Unbegrenzt`, `10 MB/s`, `2 MB/s`, `500 KB/s`, `Pause / 1 KB/s`).
* **Service-Steuerung & Live-Logs:** Starten, Stoppen und Neustarten der `systemd`-Unit sowie ein integriertes GTK-Logfenster für `journalctl --user`.
* **Desktop-Benachrichtigungen:** Informiert über `libnotify` bei Verbindungsaufbau oder -abbruch.

---

## Projektstruktur

```text
.
├── gdrive_tray.py          # Python-GTK3-Tray-Anwendung (inkl. eingebetteter SVG-Icons)
├── rclone-gdrive.service   # systemd User-Unit für rclone mount
├── gdrive-tray.desktop     # XDG-Autostart-Eintrag
└── install.sh              # Installations- und Deinstallationsskript
```

---

## Voraussetzungen

### 1. Systempakete installieren

**Fedora:**

```bash
sudo dnf install python3-gobject gtk3 libayatana-appindicator-gtk3 libnotify rclone fuse3 curl
```

**Ubuntu / Debian / Linux Mint:**

```bash
sudo apt update
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-ayatanaappindicator3-0.1 gir1.2-notify-0.7 rclone fuse3 curl
```

**Arch Linux:**

```bash
sudo pacman -S python-gobject gtk3 libayatana-appindicator libnotify rclone fuse3 curl
```

*(Hinweis für GNOME-Nutzer: Damit Tray-Icons in der oberen Leiste angezeigt werden, muss die GNOME-Shell-Extension **AppIndicator and KStatusNotifierItem Support** aktiviert sein.)*

### 2. rclone Remote & Mountpoint vorbereiten

1. Richte dein Google-Drive-Remote in `rclone` ein (Standardname in diesem Setup: `gdrive`):

   ```bash
   rclone config
   ```

2. Erstelle das lokale Mount-Verzeichnis (muss existieren, da die systemd-Unit `AssertPathIsDirectory` prüft):

   ```bash
   mkdir -p ~/GoogleDrive
   ```

---

## Installation

Das beiliegende `install.sh` kopiert alle Dateien in die entsprechenden Benutzerverzeichnisse (`~/.local/bin`, `~/.config/systemd/user`, `~/.config/autostart`), setzt die Dateirechte und aktiviert den Dienst:

```bash
chmod +x install.sh
./install.sh
```

Danach kannst du das Tray-Icon sofort starten (ab dem nächsten Login startet es automatisch):

```bash
gdrive_tray.py &
```

### Deinstallation

```bash
./install.sh uninstall
```

---

## Erklärung & Anpassung der `systemd` User-Unit (`rclone-gdrive.service`)

Die Unit bindet Google Drive beim Start der grafischen Sitzung (`graphical-session.target`) ein und nutzt den VFS-Cache von `rclone` für flüssiges Arbeiten:

* **`AssertPathIsDirectory=%h/GoogleDrive`**: Verhindert den Start, falls der Zielordner nicht existiert (`%h` steht für `$HOME`).
* **`ExecStartPre=/usr/bin/curl ...`**: Wartet auf eine tatsächliche Internetverbindung zu Google, bevor der Mount-Vorgang startet.
* **`Type=notify`**: `rclone` meldet erst dann `active` an `systemd`, wenn das Laufwerk vollständig eingebunden ist.
* **VFS-Cache-Optionen**:
  * `--vfs-cache-mode full`: Speichert gelesene und geschriebene Dateien lokal zwischen (wichtig für Office-Dokumente, Medien-Streaming und zuverlässige Hintergrund-Uploads).
  * `--vfs-cache-max-size 10G` / `--vfs-cache-max-age 24h`: Begrenzt den lokalen Cache auf maximal 10 GB bzw. 24 Stunden.
  * `--vfs-cache-min-free-space 50G`: Stellt sicher, dass mindestens 50 GB auf der lokalen Festplatte frei bleiben.
  * `--vfs-read-ahead 128M`: Lädt beim Streaming oder Lesen großer Dateien 128 MB voraus.
* **Google-Drive-Optimierungen**:
  * `--dir-cache-time 5h` & `--poll-interval 30s`: Hält die Verzeichnisstruktur 5 Stunden im RAM und fragt Änderungen auf Google Drive alle 30 Sekunden per Polling ab.
  * `--drive-export-formats link.html`: Stellt Google Docs/Sheets/Slides als klickbare Web-Links dar.
  * `--fast-list` & `--drive-fast-list-bug-fix`: Beschleunigt das Einlesen großer Ordnerstrukturen.
* **Remote-Control-API (für das Tray-Icon erforderlich)**:
  * `--rc --rc-addr 127.0.0.1:5572 --rc-no-auth`: Öffnet die lokale HTTP-Schnittstelle auf `localhost:5572`, über die `gdrive_tray.py` Live-Transfers ausliest und Bandbreitenlimits setzt.
* **`ExecStop=/bin/fusermount3 -uz "%h/GoogleDrive"`**: Hängt das Laufwerk beim Stoppen oder Herunterfahren sauber aus (`lazy unmount`).

### Häufige Anpassungen in `rclone-gdrive.service`

* **Anderer Remote-Name oder Ordner:** Ersetze `gdrive:` und `"%h/GoogleDrive"` in `AssertPathIsDirectory`, `ExecStart` und `ExecStop`.
* **Weniger Speicherplatz für den Cache:** Passe `--vfs-cache-max-size` (z. B. `5G`) und `--vfs-cache-min-free-space` (z. B. `10G`) an deine Festplattengröße an.
* **Anderer RC-Port:** Falls Port `5572` bereits belegt ist, ändere `--rc-addr 127.0.0.1:5572` in der Unit **und** `RC_URL` im Python-Skript.

---

## Anpassung des Python-Skripts (`gdrive_tray.py`)

Alle wichtigen Einstellungen befinden sich am Anfang von `gdrive_tray.py`:

```python
SERVICE_NAME = "rclone-gdrive.service"  # Name deiner systemd user unit
MOUNT_POINT = os.path.expanduser("~/GoogleDrive")
RC_URL = "http://127.0.0.1:5572"       # Muss zu --rc-addr in der Unit passen
MAX_MENU_TRANSFERS = 5                 # Anzahl der angezeigten Transfers im Kontextmenü

# 5 Stufen für das Bandbreitenlimit (Label, rclone-Wert)
BW_LIMITS = [
    ("Unbegrenzt", "off"),
    ("10 MB/s", "10M"),
    ("2 MB/s", "2M"),
    ("500 KB/s", "500k"),
    ("Pause (1 KB/s)", "1k"),
]
```

* **Asymmetrische Bandbreitenlimits:** In `BW_LIMITS` können auch getrennte Werte für `Download:Upload` angegeben werden (z. B. `"off:1k"` für unbegrenzten Download bei pausiertem Upload).
* **Eigene Icons:** Die drei SVG-Icons (`SVG_DRIVE_ONLINE`, `SVG_DRIVE_OFFLINE`, `SVG_DRIVE_SYNCING`) sind direkt als Strings im Skript eingebettet und werden beim ersten Start nach `~/.cache/rclone-gdrive-tray/` geschrieben.

---

## Autostart-Datei (`gdrive-tray.desktop`)

Stelle sicher, dass in `gdrive-tray.desktop` der Pfad zum Skript korrekt gesetzt ist (`.desktop`-Dateien unterstützen kein `~` oder `%h`, daher entweder den absoluten Pfad oder nur den Dateinamen verwenden, sofern `~/.local/bin` im `$PATH` liegt):
