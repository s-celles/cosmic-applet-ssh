#!/bin/sh
set -eu
umask 077
cd "$(dirname "$0")"
id=io.github.s_celles.SSH
base=${XDG_DATA_HOME:-"$HOME/.local/share"}
case $base in
    *[!A-Za-z0-9_./-]*|'') echo "Unsupported data path" >&2; exit 1 ;;
    /*) ;;
    *) exit 1 ;;
esac
target="$base/$id"
entry="$base/applications/$id.desktop"
if [ -L "$target" ] || [ -L "$entry" ] || { [ -f "$entry" ] && ! grep -Fq "$target/applet.py" "$entry"; }; then
    echo "Unexpected installation. Preserving files." >&2
    exit 1
fi
case ${1:-install} in
  install)
    mkdir -p "$target" "$base/applications"
    install -m 600 applet.py panel.py "$target/"
    cat > "$entry" <<EOF
[Desktop Entry]
Type=Application
Name=SSH
Icon=utilities-terminal
Exec=/usr/bin/env GDK_BACKEND=wayland python3 -Bs $target/applet.py
NoDisplay=true
Terminal=false
X-CosmicApplet=true
X-HostWaylandDisplay=true
Categories=COSMIC;
X-OverflowPriority=10
EOF
    ;;
  remove)
    rm -f "$entry" "$target/applet.py" "$target/panel.py"
    rmdir "$target" ;;
  *) exit 2 ;;
esac
