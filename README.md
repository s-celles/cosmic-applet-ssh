# COSMIC Applet · SSH

Inspect the OpenSSH service, its configured lifetime and incoming TCP connections. See recognizable sessions and copy peer addresses directly from the panel.

This experimental French-language applet uses a GTK 3 Wayland surface inside the COSMIC panel.
Green indicates an active service, grey an inactive one and amber an unavailable reading.
Click the icon for a snapshot. Reopen the menu to see updated values.

## Quick start

Install Python 3.10 or later with PyGObject, GTK 3 and Pycairo, plus `wl-copy` from
wl-clipboard and systemd, an existing OpenSSH server and iproute2. Run as your desktop user.

```sh
sh install.sh
```

Open COSMIC Settings → Desktop → Panel → Applets and add **SSH**.
Reload your session if the entry is missing. Remove the applet from the panel before
running `sh install.sh remove`. No system files are installed.

See [configuration and tests](docs/usage.md) and [changes](CHANGELOG.md).
