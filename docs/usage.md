# SSH configuration

The per-user desktop file is `$XDG_DATA_HOME/applications/io.github.s_celles.SSH.desktop`.
The default data directory is `~/.local/share`. Change the end of the `Exec` line to
add arguments, then reopen the session. Reinstalling replaces this file.

By default the applet observes `sshd.service` and TCP port 22. For a different configuration
append `--unit ssh.service --port 2222` to the desktop entry. For a temporary unit with
a known lifetime in seconds add `--duration 1800`. The countdown is an estimate based on
systemd's monotonic start timestamp. The service manager is responsible for any time limit.

TCP connections on this port can include unauthenticated connections. Session names are
best-effort OpenSSH process titles in the service's cgroup. Hidden processes, multiplexing
and cgroup delegation can make the list incomplete. The applet never starts the server or
edits authorized keys on its own. Supply `--manager` for your trusted access settings GUI.

## Settings integration

`--manager /absolute/path/to/launcher` opens a trusted local executable as the desktop
user. It receives `COSMIC_ACCESS_SECTION=SSH` and no arguments. The manager runs outside
the nested panel surface. The desktop clipboard helper receives only the selected IP on stdin.

## Tests

Run `just test` for offline tests against synthetic data and a temporary installation.
Run `just docs` to regenerate the plain text indexes. For a panel test use a disposable
Wayland session, verify the icon and menu, select a test address, then compare the desktop
clipboard. The panel test during development used cosmic-panel 1.0.13 on a nested compositor.
