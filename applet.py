"""Status and menu model for an OpenSSH server in the COSMIC panel."""
import argparse
from dataclasses import dataclass
import ipaddress
from pathlib import Path
import re
import subprocess
import time


@dataclass(frozen=True)
class Status:
    active: bool
    title: str
    remaining: int | None = None
    connections: tuple = ()
    sessions: tuple | None = None


def summary(unit, duration, now, connections, sessions=None):
    info = dict(line.split("=", 1) for line in unit.splitlines() if "=" in line)
    state = info.get("ActiveState")
    if not state:
        raise ValueError("Missing unit state")
    if state != "active":
        return Status(False, "Arrêté" if state == "inactive" else "À vérifier")
    remaining = None
    if duration:
        since = int(info["ActiveEnterTimestampMonotonic"]) / 1_000_000
        remaining = max(0, duration - int(max(0, now - since)))
    return Status(True, "Actif", remaining, tuple(connections), sessions)


def session_names(group):
    # Inspect only sshd processes in this unit. Never expose command arguments.
    if not group or not group.startswith("/") or ".." in group.split("/"):
        return None
    try:
        pids = (Path("/sys/fs/cgroup") / group[1:] / "cgroup.procs").read_text().split()
    except OSError:
        return None
    result = []
    for pid in pids:
        path = Path("/proc") / pid
        try:
            if (path / "comm").read_text().strip() not in ("sshd", "sshd-session"):
                continue
            title = (path / "cmdline").read_bytes().split(b"\0", 1)[0].decode(errors="replace")
        except FileNotFoundError:
            continue
        except OSError:
            return None
        match = re.fullmatch(r"sshd(?:-session)?: ([\w.-]+@(?:pts/\d+|notty)) *", title)
        if match:
            result.append(match[1])
    return tuple(sorted(result))


def read_status(unit, port, duration):
    props = subprocess.check_output(
        ["systemctl", "show", "-p", "ActiveState,ActiveEnterTimestampMonotonic,ControlGroup",
         "--", unit], text=True, timeout=3, stderr=subprocess.DEVNULL)
    now = time.monotonic()
    if "ActiveState=active" not in props.splitlines():
        return summary(props, duration, now, [])
    group = next((s.split("=", 1)[1] for s in props.splitlines() if s.startswith("ControlGroup=")), "")
    sockets = subprocess.check_output(
        ["ss", "-Htn", "state", "established", "sport", "=", ":" + str(port)],
        text=True, timeout=3, stderr=subprocess.DEVNULL)
    peers = []
    for line in sockets.splitlines():
        addr = line.split()[-1].rsplit(":", 1)[0].strip("[]")
        peers.append(str(ipaddress.ip_address(addr)))
    return summary(props, duration, now, peers, session_names(group))


def run():
    from panel import Panel
    parser = argparse.ArgumentParser()
    parser.add_argument("--unit", default="sshd.service")
    parser.add_argument("--port", type=int, default=22)
    parser.add_argument("--duration", type=int, help="Configured lifetime in seconds")
    parser.add_argument("--manager", help="Absolute path of a settings launcher")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535 or (args.duration is not None and args.duration < 1):
        parser.error("Invalid port or duration")

    def menu(panel, status):
        panel.heading(f"SSH   ·   Port {args.port}")
        if status:
            title = status.title
            if status.remaining is not None:
                title += "   ·   %02d min %02d s" % divmod(status.remaining, 60)
            panel.heading(title)
        if status and status.active:
            if status.sessions is None:
                panel.heading("Sessions non lisibles")
            else:
                panel.heading(f"Sessions reconnues   {len(status.sessions)}")
                for name in status.sessions:
                    panel.heading(name)
            panel.heading(f"Connexions TCP   {len(status.connections)}")
            for ip in status.connections:
                panel.copy_item("Copier", ip)
        if args.manager:
            panel.separator()
            panel.action("Accès et clés autorisées…", lambda: panel.launch(args.manager))

    Panel("SSH", lambda: read_status(args.unit, args.port, args.duration), menu, draw).start()


def draw(cr):
    cr.rectangle(2.5, 4, 19, 16)
    cr.move_to(6.5, 8)
    cr.line_to(10.5, 12)
    cr.line_to(6.5, 16)
    cr.move_to(13, 16)
    cr.line_to(17.5, 16)
    cr.stroke()


if __name__ == "__main__":
    run()
