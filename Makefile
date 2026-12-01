# Dateinamen im Projektordner (bei Bedarf anpassen)
SCRIPT_SRC   = gdrive_tray.py
SERVICE_SRC  = rclone-gdrive.service
DESKTOP_SRC  = gdrive-tray.desktop

# Zielverzeichnisse im Home-Verzeichnis
BIN_DIR       = $(HOME)/.local/bin
SYSTEMD_DIR   = $(HOME)/.config/systemd/user
AUTOSTART_DIR = $(HOME)/.config/autostart

# Standard-Ziel
.PHONY: all install uninstall status

all: install

install:
	@echo "Erstelle Zielverzeichnisse..."
	mkdir -p $(BIN_DIR) $(SYSTEMD_DIR) $(AUTOSTART_DIR)

	@echo "Installiere Tray-Skript (ausführbar: 755)..."
	install -m 755 $(SCRIPT_SRC) $(BIN_DIR)/$(SCRIPT_SRC)

	@echo "Installiere systemd User-Unit (644)..."
	install -m 644 $(SERVICE_SRC) $(SYSTEMD_DIR)/$(SERVICE_SRC)

	@echo "Installiere Autostart-Datei (644)..."
	install -m 644 $(DESKTOP_SRC) $(AUTOSTART_DIR)/$(DESKTOP_SRC)

	@echo "Lade systemd User-Daemon neu und aktiviere Service..."
	systemctl --user daemon-reload
	systemctl --user enable --now $(SERVICE_SRC)

	@echo "Installation abgeschlossen."

uninstall:
	@echo "Stoppe und deaktiviere systemd Service..."
	-systemctl --user disable --now $(SERVICE_SRC)

	@echo "Entferne installierte Dateien..."
	rm -f $(BIN_DIR)/$(SCRIPT_SRC)
	rm -f $(SYSTEMD_DIR)/$(SERVICE_SRC)
	rm -f $(AUTOSTART_DIR)/$(DESKTOP_SRC)

	systemctl --user daemon-reload
	@echo "Deinstallation abgeschlossen."

status:
	systemctl --user status $(SERVICE_SRC)
