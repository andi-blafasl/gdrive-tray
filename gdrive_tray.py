#!/usr/bin/env python3
import json
import os
import subprocess
import threading
import time
import urllib.error
import urllib.request
import gi

gi.require_version('Gtk', '3.0')
gi.require_version('Notify', '0.7')

try:
    gi.require_version('AyatanaAppIndicator3', '0.1')
    from gi.repository import AyatanaAppIndicator3 as appindicator
except ValueError:
    gi.require_version('AppIndicator3', '0.1')
    from gi.repository import AppIndicator3 as appindicator

from gi.repository import Gtk, GLib, Notify

# --- KONFIGURATION ---
SERVICE_NAME = "rclone-gdrive.service"  # Name deiner systemd user unit
MOUNT_POINT = os.path.expanduser("~/GoogleDrive")
RC_URL = "http://127.0.0.1:5572"       # rclone --rc Adresse
APP_ID = "rclone-gdrive-tray"
ICON_CACHE_DIR = os.path.expanduser("~/.cache/rclone-gdrive-tray")
MAX_MENU_TRANSFERS = 5

# 5 Stufen für das Bandbreitenlimit (Upload + Download gleichzeitig)
BW_LIMITS = [
    ("Unbegrenzt", "off"),
    ("10 MB/s", "10M"),
    ("2 MB/s", "2M"),
    ("500 KB/s", "500k"),
    ("Pause (1 KB/s)", "1k"),
]

# --- EMBEDDED SVG ICONS ---
SVG_DRIVE_ONLINE = """<svg xmlns="http://www.w3.org/2000/svg" width="192" height="192" viewBox="0 0 192 192" fill="none">
  <mask id="gdrive-2026-mask-on" width="168" height="154" x="12" y="18" maskUnits="userSpaceOnUse" style="mask-type:alpha">
    <path fill="#b43333" d="M63.09 37c14.626-25.333 51.193-25.334 65.819 0l45.033 78c14.626 25.334-3.657 57.001-32.91 57.001H50.967c-29.253 0-47.536-31.667-32.91-57.001z"/>
  </mask>
  <g mask="url(#gdrive-2026-mask-on)">
    <path fill="url(#gdrive-2026-grad-1-on)" d="M206.905 172.02h-91.888l-19.015-32.934 45.944-79.578z"/>
    <path fill="url(#gdrive-2026-grad-2-on)" d="M-14.919 172.006 50.04 59.494v.002L31.032 92.422h38.02L115 172.004l-129.918.001z"/>
    <path fill="url(#gdrive-2026-grad-3-on)" d="M96.007-20.085 141.954 59.5l-19.011 32.928H31.048z"/>
  </g>
  <circle cx="150" cy="150" r="36" fill="#16a34a" stroke="#ffffff" stroke-width="8"/>
  <path d="M134 150l11 11 22-22" stroke="#ffffff" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>
  <defs>
    <linearGradient id="gdrive-2026-grad-1-on" x1="193.6" x2="103.09" y1="165.6" y2="111.21" gradientUnits="userSpaceOnUse">
      <stop offset=".09" stop-color="#ffe921"/>
      <stop offset="1" stop-color="#fec700"/>
    </linearGradient>
    <linearGradient id="gdrive-2026-grad-2-on" x1="114.4" x2="15.53" y1="181.61" y2="121.8" gradientUnits="userSpaceOnUse">
      <stop offset=".15" stop-color="#a9a8ff"/>
      <stop offset=".33" stop-color="#6d97ff"/>
      <stop offset=".48" stop-color="#3186ff"/>
    </linearGradient>
    <linearGradient id="gdrive-2026-grad-3-on" x1="128.88" x2="28.7" y1="37.88" y2="84.64" gradientUnits="userSpaceOnUse">
      <stop offset=".55" stop-color="#0ebc5f"/>
      <stop offset=".85" stop-color="#78c9ff"/>
    </linearGradient>
  </defs>
</svg>"""

SVG_DRIVE_OFFLINE = """<svg xmlns="http://www.w3.org/2000/svg" width="192" height="192" viewBox="0 0 192 192" fill="none">
  <mask id="gdrive-2026-mask-off" width="168" height="154" x="12" y="18" maskUnits="userSpaceOnUse" style="mask-type:alpha">
    <path fill="#b43333" d="M63.09 37c14.626-25.333 51.193-25.334 65.819 0l45.033 78c14.626 25.334-3.657 57.001-32.91 57.001H50.967c-29.253 0-47.536-31.667-32.91-57.001z"/>
  </mask>
  <g mask="url(#gdrive-2026-mask-off)">
    <path fill="url(#gdrive-2026-grad-1-off)" d="M206.905 172.02h-91.888l-19.015-32.934 45.944-79.578z"/>
    <path fill="url(#gdrive-2026-grad-2-off)" d="M-14.919 172.006 50.04 59.494v.002L31.032 92.422h38.02L115 172.004l-129.918.001z"/>
    <path fill="url(#gdrive-2026-grad-3-off)" d="M96.007-20.085 141.954 59.5l-19.011 32.928H31.048z"/>
  </g>
  <circle cx="150" cy="150" r="36" fill="#dc2626" stroke="#ffffff" stroke-width="8"/>
  <path d="M138 138l24 24M162 138l-24 24" stroke="#ffffff" stroke-width="9" stroke-linecap="round"/>
  <defs>
    <linearGradient id="gdrive-2026-grad-1-off" x1="193.6" x2="103.09" y1="165.6" y2="111.21" gradientUnits="userSpaceOnUse">
      <stop offset=".09" stop-color="#ffe921"/>
      <stop offset="1" stop-color="#fec700"/>
    </linearGradient>
    <linearGradient id="gdrive-2026-grad-2-off" x1="114.4" x2="15.53" y1="181.61" y2="121.8" gradientUnits="userSpaceOnUse">
      <stop offset=".15" stop-color="#a9a8ff"/>
      <stop offset=".33" stop-color="#6d97ff"/>
      <stop offset=".48" stop-color="#3186ff"/>
    </linearGradient>
    <linearGradient id="gdrive-2026-grad-3-off" x1="128.88" x2="28.7" y1="37.88" y2="84.64" gradientUnits="userSpaceOnUse">
      <stop offset=".55" stop-color="#0ebc5f"/>
      <stop offset=".85" stop-color="#78c9ff"/>
    </linearGradient>
  </defs>
</svg>"""

SVG_DRIVE_SYNCING = """<svg xmlns="http://www.w3.org/2000/svg" width="192" height="192" viewBox="0 0 192 192" fill="none">
  <mask id="gdrive-2026-mask-sync" width="168" height="154" x="12" y="18" maskUnits="userSpaceOnUse" style="mask-type:alpha">
    <path fill="#b43333" d="M63.09 37c14.626-25.333 51.193-25.334 65.819 0l45.033 78c14.626 25.334-3.657 57.001-32.91 57.001H50.967c-29.253 0-47.536-31.667-32.91-57.001z"/>
  </mask>
  <g mask="url(#gdrive-2026-mask-sync)">
    <path fill="url(#gdrive-2026-grad-1-sync)" d="M206.905 172.02h-91.888l-19.015-32.934 45.944-79.578z"/>
    <path fill="url(#gdrive-2026-grad-2-sync)" d="M-14.919 172.006 50.04 59.494v.002L31.032 92.422h38.02L115 172.004l-129.918.001z"/>
    <path fill="url(#gdrive-2026-grad-3-sync)" d="M96.007-20.085 141.954 59.5l-19.011 32.928H31.048z"/>
  </g>
  <circle cx="150" cy="150" r="36" fill="#2563eb" stroke="#ffffff" stroke-width="8"/>
  <path d="M137 146a14 14 0 0 1 23-6l3 3m0-8v8h-8M163 154a14 14 0 0 1-23 6l-3-3m0 8v-8h8" stroke="#ffffff" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>
  <defs>
    <linearGradient id="gdrive-2026-grad-1-sync" x1="193.6" x2="103.09" y1="165.6" y2="111.21" gradientUnits="userSpaceOnUse">
      <stop offset=".09" stop-color="#ffe921"/>
      <stop offset="1" stop-color="#fec700"/>
    </linearGradient>
    <linearGradient id="gdrive-2026-grad-2-sync" x1="114.4" x2="15.53" y1="181.61" y2="121.8" gradientUnits="userSpaceOnUse">
      <stop offset=".15" stop-color="#a9a8ff"/>
      <stop offset=".33" stop-color="#6d97ff"/>
      <stop offset=".48" stop-color="#3186ff"/>
    </linearGradient>
    <linearGradient id="gdrive-2026-grad-3-sync" x1="128.88" x2="28.7" y1="37.88" y2="84.64" gradientUnits="userSpaceOnUse">
      <stop offset=".55" stop-color="#0ebc5f"/>
      <stop offset=".85" stop-color="#78c9ff"/>
    </linearGradient>
  </defs>
</svg>"""


def format_bytes(num_bytes):
    """Formatiert Bytes in lesbare Einheiten (KB, MB, GB)."""
    if not num_bytes or num_bytes <= 0:
        return "0 B"
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if num_bytes < 1024.0:
            return f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024.0
    return f"{num_bytes:.1f} PB"


def format_eta(seconds):
    """Formatiert Sekunden in mm:ss oder hh:mm:ss."""
    if seconds is None or seconds < 0:
        return "—"
    seconds = int(seconds)
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours:d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


class RcloneSystemdTray:
    def __init__(self):
        self.current_state = "offline"  # "offline", "idle", "syncing"
        self.current_label = "Status: Prüfe..."
        self.current_bw_rate = "off"
        self.ignore_bw_signal = False
        self.latest_sync_data = self._empty_sync_data()
        self.data_lock = threading.Lock()
        self.sync_window = None

        self.icons = self.prepare_icons()

        # Desktop-Benachrichtigungen initialisieren
        Notify.init("Google Drive (rclone)")

        # System-Tray-Indicator einrichten
        self.indicator = appindicator.Indicator.new(
            APP_ID,
            self.icons["offline"],
            appindicator.IndicatorCategory.APPLICATION_STATUS
        )
        self.indicator.set_status(appindicator.IndicatorStatus.ACTIVE)
        self.indicator.set_menu(self.build_menu())

        # Hintergrund-Thread zur Statusüberwachung starten
        self.monitor_thread = threading.Thread(target=self.monitor_status, daemon=True)
        self.monitor_thread.start()

    @staticmethod
    def _empty_sync_data():
        return {
            "is_syncing": False,
            "summary": "Verbunden (aktuell)",
            "transfers": [],
            "speed": 0.0,
            "queued": 0,
            "in_progress": 0,
            "errors": 0,
        }

    def prepare_icons(self):
        """Schreibt die eingebetteten SVG-Strings in den Cache-Ordner."""
        os.makedirs(ICON_CACHE_DIR, exist_ok=True)
        icon_files = {
            "idle": ("gdrive-online.svg", SVG_DRIVE_ONLINE),
            "offline": ("gdrive-offline.svg", SVG_DRIVE_OFFLINE),
            "syncing": ("gdrive-syncing.svg", SVG_DRIVE_SYNCING),
        }
        paths = {}
        for state, (filename, svg_content) in icon_files.items():
            full_path = os.path.join(ICON_CACHE_DIR, filename)
            with open(full_path, "w", encoding="utf-8") as f:
                f.write(svg_content)
            paths[state] = full_path
        return paths

    def build_menu(self):
        menu = Gtk.Menu()

        # Haupt-Status-Anzeige
        self.status_item = Gtk.MenuItem(label=self.current_label)
        self.status_item.set_sensitive(False)
        menu.append(self.status_item)

        # Bis zu 5 vorangelegte Menü-Slots für aktive Sync-Vorgänge
        self.transfer_items = []
        for _ in range(MAX_MENU_TRANSFERS):
            item = Gtk.MenuItem(label="")
            item.set_sensitive(False)
            item.set_no_show_all(True)
            item.hide()
            menu.append(item)
            self.transfer_items.append(item)

        # Hinweis, falls mehr als 5 Dateien gleichzeitig übertragen werden
        self.more_transfers_item = Gtk.MenuItem(label="")
        self.more_transfers_item.set_sensitive(False)
        self.more_transfers_item.set_no_show_all(True)
        self.more_transfers_item.hide()
        menu.append(self.more_transfers_item)

        menu.append(Gtk.SeparatorMenuItem())

        # Klickbarer Eintrag für das detaillierte Sync-Fenster
        self.sync_details_item = Gtk.MenuItem(label="Aktive Sync-Vorgänge…")
        self.sync_details_item.connect("activate", self.show_sync_window)
        menu.append(self.sync_details_item)

        # Untermenü für Bandbreitenlimit (5 Stufen)
        self.bw_menu_item = Gtk.MenuItem(label="Bandbreite (Up/Down)")
        bw_submenu = Gtk.Menu()
        self.bw_radio_items = {}
        radio_group = None

        for label, rate in BW_LIMITS:
            radio = Gtk.RadioMenuItem(group=radio_group, label=label)
            if radio_group is None:
                radio_group = radio
                radio.set_active(True)
            radio.connect("toggled", self.on_bw_limit_selected, rate)
            bw_submenu.append(radio)
            self.bw_radio_items[rate] = radio

        self.bw_menu_item.set_submenu(bw_submenu)
        menu.append(self.bw_menu_item)

        menu.append(Gtk.SeparatorMenuItem())

        # Service-Steuerung
        self.start_item = Gtk.MenuItem(label="Service starten (Mount)")
        self.start_item.connect("activate", self.start_service)
        menu.append(self.start_item)

        self.stop_item = Gtk.MenuItem(label="Service stoppen (Unmount)")
        self.stop_item.connect("activate", self.stop_service)
        menu.append(self.stop_item)

        self.restart_item = Gtk.MenuItem(label="Neu starten")
        self.restart_item.connect("activate", self.restart_service)
        menu.append(self.restart_item)

        menu.append(Gtk.SeparatorMenuItem())

        # Ordner & Logs
        self.open_item = Gtk.MenuItem(label="Ordner öffnen")
        self.open_item.connect("activate", self.open_folder)
        menu.append(self.open_item)

        self.log_item = Gtk.MenuItem(label="Live-Logs anzeigen")
        self.log_item.connect("activate", self.show_logs)
        menu.append(self.log_item)

        menu.append(Gtk.SeparatorMenuItem())

        # Tray-App beenden
        quit_item = Gtk.MenuItem(label="Tray-Icon schließen")
        quit_item.connect("activate", self.quit_app)
        menu.append(quit_item)

        menu.show_all()
        return menu

    def on_bw_limit_selected(self, widget, rate):
        """Setzt das globale Bandbreitenlimit über rclone RC (core/bwlimit)."""
        if self.ignore_bw_signal or not widget.get_active():
            return

        self.current_bw_rate = rate

        def send_limit():
            try:
                payload = json.dumps({"rate": rate}).encode("utf-8")
                req = urllib.request.Request(
                    f"{RC_URL}/core/bwlimit",
                    data=payload,
                    headers={"Content-Type": "application/json"},
                    method="POST"
                )
                with urllib.request.urlopen(req, timeout=1.5):
                    pass
            except (urllib.error.URLError, TimeoutError) as e:
                print(f"Fehler beim Setzen des Bandbreitenlimits ({rate}): {e}")

        threading.Thread(target=send_limit, daemon=True).start()

    def sync_bw_menu_from_rc(self):
        """Liest das aktuell aktive Bandbreitenlimit aus rclone aus."""
        try:
            req = urllib.request.Request(f"{RC_URL}/core/bwlimit", data=b"{}", method="POST")
            with urllib.request.urlopen(req, timeout=1.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            rate = data.get("rate", "off")
            # rclone gibt bei symmetrischem Limit z. B. "10M" oder "off" zurück
            if rate in self.bw_radio_items and rate != self.current_bw_rate:
                self.current_bw_rate = rate
                GLib.idle_add(self._set_bw_radio_quietly, rate)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            pass

    def _set_bw_radio_quietly(self, rate):
        self.ignore_bw_signal = True
        try:
            self.bw_radio_items[rate].set_active(True)
        finally:
            self.ignore_bw_signal = False
        return False

    def start_service(self, _):
        subprocess.Popen(["systemctl", "--user", "start", SERVICE_NAME])

    def stop_service(self, _):
        subprocess.Popen(["systemctl", "--user", "stop", SERVICE_NAME])

    def restart_service(self, _):
        subprocess.Popen(["systemctl", "--user", "restart", SERVICE_NAME])

    def open_folder(self, _):
        subprocess.Popen(["xdg-open", MOUNT_POINT])

    def send_notification(self, title, message, icon_path):
        notification = Notify.Notification.new(title, message, icon_path)
        notification.set_urgency(Notify.Urgency.NORMAL)
        notification.show()

    def show_sync_window(self, _):
        """Öffnet ein Fenster mit allen aktiven Sync-Vorgängen inkl. Live-Update."""
        if self.sync_window and self.sync_window.get_visible():
            self.sync_window.present()
            return

        win = Gtk.Window(title="Aktive Sync-Vorgänge (rclone)")
        win.set_default_size(780, 400)
        win.set_border_width(12)
        self.sync_window = win

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        win.add(vbox)

        header_label = Gtk.Label(xalign=0)
        vbox.pack_start(header_label, False, False, 0)

        liststore = Gtk.ListStore(str, int, str, str, str, str)
        treeview = Gtk.TreeView(model=liststore)
        treeview.set_headers_visible(True)

        renderer_text = Gtk.CellRendererText()
        col_file = Gtk.TreeViewColumn("Datei", renderer_text, text=0)
        col_file.set_expand(True)
        col_file.set_resizable(True)
        treeview.append_column(col_file)

        renderer_prog = Gtk.CellRendererProgress()
        col_prog = Gtk.TreeViewColumn("Fortschritt", renderer_prog, value=1, text=2)
        col_prog.set_min_width(140)
        treeview.append_column(col_prog)

        col_size = Gtk.TreeViewColumn("Größe", renderer_text, text=3)
        col_size.set_min_width(130)
        treeview.append_column(col_size)

        col_speed = Gtk.TreeViewColumn("Geschw.", renderer_text, text=4)
        col_speed.set_min_width(100)
        treeview.append_column(col_speed)

        col_eta = Gtk.TreeViewColumn("Restzeit", renderer_text, text=5)
        col_eta.set_min_width(80)
        treeview.append_column(col_eta)

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_shadow_type(Gtk.ShadowType.IN)
        scrolled.add(treeview)
        vbox.pack_start(scrolled, True, True, 0)

        footer_label = Gtk.Label(xalign=0)
        vbox.pack_start(footer_label, False, False, 0)

        def refresh_table():
            if not win.get_visible():
                return False

            with self.data_lock:
                data = dict(self.latest_sync_data)
                transfers = list(data["transfers"])

            state = self.current_state
            if state == "offline":
                header_label.set_markup("<b>Status:</b> Getrennt (Service nicht aktiv)")
                footer_label.set_text("Keine Verbindung zu Google Drive.")
                liststore.clear()
                return True

            total_speed = format_bytes(data["speed"]) + "/s"
            queued = data["queued"]
            in_prog = data["in_progress"]
            errors = data["errors"]
            limit_info = self.current_bw_rate if self.current_bw_rate != "off" else "Unbegrenzt"

            header_label.set_markup(
                f"<b>Aktive Transfers:</b> {len(transfers)}   |   "
                f"<b>Gesamtgeschw.:</b> {total_speed}   |   "
                f"<b>Limit:</b> {limit_info}   |   "
                f"<b>Warteschlange:</b> {queued} ({in_prog} aktiv)   |   "
                f"<b>Fehler:</b> {errors}"
            )

            liststore.clear()
            for t in transfers:
                name = t.get("name", "Unbekannt")
                pct = int(t.get("percentage", 0))
                pct_str = f"{pct} %"
                done_b = format_bytes(t.get("bytes", 0))
                total_b = format_bytes(t.get("size", 0))
                size_str = f"{done_b} / {total_b}"
                speed_str = format_bytes(t.get("speed", 0)) + "/s"
                eta_str = format_eta(t.get("eta"))
                liststore.append([name, pct, pct_str, size_str, speed_str, eta_str])

            if not transfers:
                if queued > 0:
                    footer_label.set_text(
                        f"Dateien im lokalen Cache warten auf Upload-Slot ({queued} in Warteschlange)…"
                    )
                else:
                    footer_label.set_text("Alle Dateien sind synchronisiert. Keine aktiven Übertragungen.")
            else:
                footer_label.set_text("")

            return True

        def on_close(*args):
            self.sync_window = None
            return False

        win.connect("delete-event", on_close)
        refresh_table()
        GLib.timeout_add(1000, refresh_table)
        win.show_all()

    def show_logs(self, _):
        log_window = Gtk.Window(title=f"Logs: {SERVICE_NAME}")
        log_window.set_default_size(800, 450)

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)

        textview = Gtk.TextView()
        textview.set_editable(False)
        textview.set_cursor_visible(False)
        textview.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)

        css_provider = Gtk.CssProvider()
        css_provider.load_from_data(b"textview { font-family: monospace; font-size: 10pt; }")
        textview.get_style_context().add_provider(
            css_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        textbuffer = textview.get_buffer()
        scrolled.add(textview)
        log_window.add(scrolled)

        log_proc = subprocess.Popen(
            ["journalctl", "--user", "-u", SERVICE_NAME, "-n", "50", "-f"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1
        )

        def read_logs():
            if log_proc.stdout:
                for line in iter(log_proc.stdout.readline, ''):
                    GLib.idle_add(append_text, line)

        def append_text(line):
            if not log_window.get_visible():
                return False
            end_iter = textbuffer.get_end_iter()
            textbuffer.insert(end_iter, line)
            mark = textbuffer.create_mark(None, textbuffer.get_end_iter(), False)
            textview.scroll_to_mark(mark, 0.0, True, 0.0, 1.0)
            return False

        def on_close(*args):
            log_proc.terminate()
            return False

        log_window.connect("delete-event", on_close)

        threading.Thread(target=read_logs, daemon=True).start()
        log_window.show_all()

    def check_mounted(self):
        res = subprocess.run(
            ["systemctl", "--user", "is-active", SERVICE_NAME],
            capture_output=True,
            text=True
        )
        service_running = (res.stdout.strip() == "active")
        return service_running and os.path.ismount(MOUNT_POINT)

    def fetch_sync_data(self):
        """Fragt rclone RC-API ab und gibt ein strukturiertes Status-Dict zurück."""
        try:
            req = urllib.request.Request(f"{RC_URL}/core/stats", data=b"{}", method="POST")
            with urllib.request.urlopen(req, timeout=1.0) as resp:
                core_data = json.loads(resp.read().decode("utf-8"))

            transferring = core_data.get("transferring") or []
            speed = core_data.get("speed", 0.0)
            errors = core_data.get("errors", 0)

            req_vfs = urllib.request.Request(f"{RC_URL}/vfs/stats", data=b"{}", method="POST")
            with urllib.request.urlopen(req_vfs, timeout=1.0) as resp_vfs:
                vfs_data = json.loads(resp_vfs.read().decode("utf-8"))

            disk_cache = vfs_data.get("diskCache") or {}
            queued = disk_cache.get("uploadsQueued", 0)
            in_progress = disk_cache.get("uploadsInProgress", 0)

            active_count = max(len(transferring), in_progress + queued)
            is_syncing = active_count > 0

            if is_syncing:
                speed_str = format_bytes(speed) + "/s"
                summary = f"Synchronisiere ({active_count} aktiv, {speed_str})"
            else:
                summary = "Verbunden (aktuell)"

            return {
                "is_syncing": is_syncing,
                "summary": summary,
                "transfers": transferring,
                "speed": speed,
                "queued": queued,
                "in_progress": in_progress,
                "errors": errors,
            }

        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            data = self._empty_sync_data()
            data["summary"] = "Verbunden (aktiv)"
            return data

    def monitor_status(self):
        first_run = True
        while True:
            mounted = self.check_mounted()
            if not mounted:
                sync_data = self._empty_sync_data()
                new_state = "offline"
                new_label = "Status: Getrennt (inaktiv)"
            else:
                sync_data = self.fetch_sync_data()
                new_state = "syncing" if sync_data["is_syncing"] else "idle"
                new_label = f"Status: {sync_data['summary']}"
                # Beim ersten Verbinden aktuelles Limit aus rclone synchronisieren
                if self.current_state == "offline" or first_run:
                    self.sync_bw_menu_from_rc()

            with self.data_lock:
                self.latest_sync_data = sync_data

            prev_state = self.current_state
            self.current_state = new_state
            self.current_label = new_label

            was_offline = (prev_state == "offline")
            is_now_offline = (new_state == "offline")
            should_notify = (not first_run) and (was_offline != is_now_offline)

            first_run = False
            GLib.idle_add(self.update_ui, new_state, new_label, sync_data, should_notify)

            time.sleep(1 if new_state == "syncing" else 2)

    def update_ui(self, state, label, sync_data, should_notify=False):
        # Aktives Bandbreitenlimit im Hauptstatus vermerken, falls gedrosselt
        if state != "offline" and self.current_bw_rate != "off":
            label = f"{label} [Limit: {self.current_bw_rate}]"
        self.status_item.set_label(label)

        # Bis zu 5 aktive Transfers im Kontextmenü aktualisieren
        transfers = sync_data.get("transfers") or []
        for idx, item in enumerate(self.transfer_items):
            if idx < len(transfers):
                t = transfers[idx]
                fname = os.path.basename(t.get("name", "Datei"))
                if len(fname) > 28:
                    fname = fname[:25] + "…"
                pct = int(t.get("percentage", 0))
                spd = format_bytes(t.get("speed", 0)) + "/s"
                item.set_label(f"  ↳ {fname} ({pct}% – {spd})")
                item.show()
            else:
                item.hide()

        # Hinweis anzeigen, falls noch weitere Dateien laufen/warten
        extra_transfers = max(0, len(transfers) - MAX_MENU_TRANSFERS)
        queued = sync_data.get("queued", 0)
        if extra_transfers > 0 or (len(transfers) == 0 and queued > 0):
            total_more = extra_transfers + queued
            self.more_transfers_item.set_label(f"  … und {total_more} weitere in Warteschlange")
            self.more_transfers_item.show()
        else:
            self.more_transfers_item.hide()

        if state in ("idle", "syncing"):
            desc = "Synchronisiert" if state == "syncing" else "Verbunden"
            self.indicator.set_icon_full(self.icons[state], desc)
            self.start_item.set_sensitive(False)
            self.stop_item.set_sensitive(True)
            self.restart_item.set_sensitive(True)
            self.open_item.set_sensitive(True)
            self.sync_details_item.set_sensitive(True)
            self.bw_menu_item.set_sensitive(True)

            if should_notify:
                self.send_notification(
                    "Google Drive verbunden",
                    f"Eingehängt unter {MOUNT_POINT}",
                    self.icons["idle"]
                )
        else:
            self.indicator.set_icon_full(self.icons["offline"], "Getrennt")
            self.start_item.set_sensitive(True)
            self.stop_item.set_sensitive(False)
            self.restart_item.set_sensitive(False)
            self.open_item.set_sensitive(False)
            self.sync_details_item.set_sensitive(False)
            self.bw_menu_item.set_sensitive(False)

            if should_notify:
                self.send_notification(
                    "Google Drive getrennt",
                    "Die Verbindung zum Remote-Laufwerk wurde beendet.",
                    self.icons["offline"]
                )

        return False

    def quit_app(self, _):
        Notify.uninit()
        Gtk.main_quit()


if __name__ == "__main__":
    app = RcloneSystemdTray()
    Gtk.main()