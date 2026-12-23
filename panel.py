"""Small XDG toplevel for the Wayland socket supplied by cosmic-panel."""
import os
import subprocess
import threading
import gi
import cairo

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Atk", "1.0")
gi.require_foreign("cairo")
from gi.repository import Atk, Gdk, GLib, Gtk


class Panel(Gtk.Window):
    def __init__(self, title, read, menu, icon):
        super().__init__(title=title, decorated=False, resizable=False)
        self.read, self.build, self.icon = read, menu, icon
        self.snapshot = None
        self.busy = False
        self.notice = ""
        self.outcome = ""
        self.menu = None
        css = Gtk.CssProvider()
        css.load_from_data(b"""
            menu { background: #191d20; border: 1px solid #44494c; border-radius: 12px;
                   padding: 6px; box-shadow: none; }
            menuitem { color: #eef0f1; padding: 8px 13px; border-radius: 7px; }
            menuitem:disabled { color: #c0c6c7; }
            menuitem:first-child:disabled { color: #afff00; font-weight: bold; }
            menuitem:hover { background: #afff00; color: #142000; }
            separator { background: #42494b; margin: 4px 10px; }
        """)
        Gtk.StyleContext.add_provider_for_screen(self.get_screen(), css,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.set_app_paintable(True)
        visual = self.get_screen().get_rgba_visual()
        if visual:
            self.set_visual(visual)
        size = {"XS": 28, "S": 32, "M": 36, "L": 42, "XL": 52}.get(
            os.getenv("COSMIC_PANEL_SIZE"), 28)
        self.set_size_request(size, size)
        self.get_accessible().set_name(title)
        self.get_accessible().set_role(Atk.Role.PUSH_BUTTON)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.ENTER_NOTIFY_MASK |
                        Gdk.EventMask.LEAVE_NOTIFY_MASK)
        self.connect("draw", self.paint)
        self.connect("button-press-event", self.popup)
        self.connect("key-press-event", self.key)
        self.connect("destroy", Gtk.main_quit)
        self.hover = False
        self.connect("enter-notify-event", self.highlight, True)
        self.connect("leave-notify-event", self.highlight, False)

    def start(self):
        self.show_all()
        self.refresh()
        GLib.timeout_add_seconds(5, self.refresh)
        Gtk.main()

    def highlight(self, _, event, value):
        self.hover = value
        self.queue_draw()

    def paint(self, _, cr):
        cr.set_operator(cairo.OPERATOR_CLEAR)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        size = min(self.get_allocated_width(), self.get_allocated_height())
        cr.translate(size/2, size/2)
        if self.hover:
            cr.set_source_rgba(.55, .55, .55, .28)
            cr.arc(0, 0, size/2 - 1, 0, 6.284)
            cr.fill()
        cr.scale(size/34, size/34)
        cr.translate(-12, -12)
        cr.set_line_width(3.8)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_source_rgba(.05, .07, .08, .74)
        self.icon(cr)
        cr.set_line_width(2)
        color = (.686, 1, 0) if self.snapshot and self.snapshot.active else (.91, .93, .95)
        cr.set_source_rgb(*color if self.snapshot else (1, .71, .27))
        self.icon(cr)
        return True

    def refresh(self):
        if not self.busy:
            self.busy = True
            threading.Thread(target=self.worker, daemon=True).start()
        return True

    def worker(self, command=None):
        value = None
        notice = ""
        try:
            if command:
                subprocess.run(command, timeout=20, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, check=True)
            value = self.read()
        except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError):
            notice = "Action refusée ou incomplète" if command else "État indisponible"
        if command:
            self.outcome = notice
        GLib.idle_add(self.update, value, notice)

    def update(self, value, notice):
        self.busy = False
        self.snapshot = value
        self.notice = notice
        self.get_accessible().set_name(self.get_title() + " · " + (notice or value.title))
        self.queue_draw()

    def command(self, args):
        if not self.busy:
            self.busy = True
            threading.Thread(target=self.worker, args=(args,), daemon=True).start()

    @staticmethod
    def host_env():
        return {k: v for k, v in os.environ.items()
                if k not in ("WAYLAND_SOCKET", "X_PRIVILEGED_WAYLAND_SOCKET")}

    def launch(self, path):
        if not os.path.isabs(path):
            raise ValueError("An absolute launcher path is required")
        env = self.host_env()
        env["COSMIC_ACCESS_SECTION"] = self.get_title()
        subprocess.Popen([path], env=env, close_fds=True)

    def key(self, _, event):
        if event.keyval in (Gdk.KEY_Return, Gdk.KEY_space):
            return self.popup(self, event)
        return False

    def popup(self, _, event):
        if self.menu:
            self.menu.destroy()
        self.menu = Gtk.Menu()
        self.menu.attach_to_widget(self, None)
        if self.notice or self.outcome or not self.snapshot:
            self.heading(self.notice or self.outcome or "Lecture en cours…")
            self.outcome = ""
        self.build(self, self.snapshot)
        self.menu.show_all()
        self.menu.popup_at_widget(self, Gdk.Gravity.SOUTH_WEST, Gdk.Gravity.NORTH_WEST, event)
        return True

    def separator(self):
        self.menu.append(Gtk.SeparatorMenuItem())

    def action(self, label, callback):
        item = Gtk.MenuItem.new_with_label(label)
        item.connect("activate", lambda _: callback())
        self.menu.append(item)

    def copy_item(self, title, ip):
        def copy():
            # Write to the desktop clipboard, outside the panel's nested seat.
            try:
                subprocess.run(["wl-copy", "--type", "text/plain"], input=ip, text=True,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               timeout=2, check=True, env=self.host_env())
                self.outcome = "Adresse copiée"
            except (OSError, subprocess.SubprocessError):
                self.outcome = "Copie impossible · vérifier wl-copy"
        self.action(f"{title}     {ip}", copy)

    def heading(self, text):
        item = Gtk.MenuItem.new_with_label(text)
        item.set_sensitive(False)
        self.menu.append(item)
