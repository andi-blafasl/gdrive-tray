#!/usr/bin/env bash
set -euo pipefail

# Dateinamen im Projektordner (bei Bedarf anpassen)
SCRIPT_SRC="gdrive_tray.py"
SERVICE_SRC="rclone-gdrive.service"
DESKTOP_SRC="gdrive-tray.desktop"

# Zielverzeichnisse im Home-Verzeichnis
BIN_DIR="$HOME/.local/bin"
SYSTEMD_DIR="$HOME/.config/systemd/user"
AUTOSTART_DIR="$HOME/.config/autostart"

# Verzeichnis des Skripts ermitteln (funktioniert von überall aus)
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

install_app() {
    echo "Erstelle Zielverzeichnisse..."
    mkdir -p "$BIN_DIR" "$SYSTEMD_DIR" "$AUTOSTART_DIR"

    echo "Installiere Tray-Skript (755)..."
    install -m 755 "$SRC_DIR/$SCRIPT_SRC" "$BIN_DIR/$SCRIPT_SRC"

    echo "Installiere systemd User-Unit (644)..."
    install -m 644 "$SRC_DIR/$SERVICE_SRC" "$SYSTEMD_DIR/$SERVICE_SRC"

    echo "Installiere Autostart-Datei (644)..."
    install -m 644 "$SRC_DIR/$DESKTOP_SRC" "$AUTOSTART_DIR/$DESKTOP_SRC"

    echo "Lade systemd User-Daemon neu und aktiviere Service..."
    systemctl --user daemon-reload
    systemctl --user enable --now "$SERVICE_SRC"

    echo "Installation abgeschlossen."
}

uninstall_app() {
    echo "Stoppe und deaktiviere systemd Service..."
    systemctl --user disable --now "$SERVICE_SRC" 2>/dev/null || true

    echo "Entferne installierte Dateien..."
    rm -f "$BIN_DIR/$SCRIPT_SRC"
    rm -f "$SYSTEMD_DIR/$SERVICE_SRC"
    rm -f "$AUTOSTART_DIR/$DESKTOP_SRC"

    systemctl --user daemon-reload
    echo "Deinstallation abgeschlossen."
}

case "${1:-install}" in
    install)
        install_app
        ;;
    uninstall)
        uninstall_app
        ;;
    status)
        systemctl --user status "$SERVICE_SRC"
        ;;
    *)
        echo "Verwendung: $0 {install|uninstall|status}"
        exit 1
        ;;
esac