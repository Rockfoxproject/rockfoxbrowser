#!/bin/sh
# Installs Rockfox in your home folder, with a menu entry and icons. No root needed.
#
#   install:    curl -fsSL https://raw.githubusercontent.com/Rockfoxproject/rockfoxbrowser/main/install.sh | sh
#   uninstall:  curl -fsSL https://raw.githubusercontent.com/Rockfoxproject/rockfoxbrowser/main/install.sh | sh -s -- --uninstall
#
# Rockfox updates itself, so the folder it lives in has to stay writable by you.
# Set ROCKFOX_TARBALL to a local .tar.xz to install without downloading.
set -eu

URL="https://github.com/Rockfoxproject/rockfoxbrowser/releases/latest/download/rockfox.linux-x86_64.tar.xz"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
BIN="$HOME/.local/bin"
APP="$DATA/rockfox"
DESKTOP="$DATA/applications/rockfox.desktop"
ICONS="$DATA/icons/hicolor"
SIZES="16 32 48 64 128"

say() { printf '%s\n' "$*"; }
die() { printf 'rockfox: %s\n' "$*" >&2; exit 1; }

running() {
    command -v pgrep >/dev/null 2>&1 || return 1
    pgrep -f "$APP/" >/dev/null 2>&1
}

refresh() {
    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database -q "$DATA/applications" 2>/dev/null || true
    fi
    if command -v gtk-update-icon-cache >/dev/null 2>&1; then
        gtk-update-icon-cache -q -t -f "$ICONS" 2>/dev/null || true
    fi
}

# When the new installation cannot be finished, remove it and put the old one back.
cleanup() {
    status=$?
    if [ "$status" -ne 0 ]; then
        if [ -n "${installed:-}" ]; then
            rm -rf "$APP"
        fi
        if [ -d "$tmp/old" ]; then
            mv "$tmp/old" "$APP"
        fi
    fi
    rm -rf "$tmp"
}

do_install() {
    [ "$(uname -s)" = Linux ] || die "Rockfox is for Linux only."
    [ "$(uname -m)" = x86_64 ] || die "Only x86_64 is supported for now."
    [ "$(id -u)" -ne 0 ] || die "Run this as your normal user, not as root."
    command -v xz >/dev/null 2>&1 || die "xz is needed to unpack the download."
    running && die "Rockfox is running. Close it and run this again."

    mkdir -p "$DATA/applications" "$BIN"
    tmp="$(mktemp -d "$DATA/.rockfox-install.XXXXXX")"
    trap cleanup EXIT
    trap 'exit 1' INT TERM

    if [ -n "${ROCKFOX_TARBALL:-}" ]; then
        archive="$ROCKFOX_TARBALL"
        [ -f "$archive" ] || die "$archive does not exist."
    else
        archive="$tmp/rockfox.tar.xz"
        say "Downloading Rockfox..."
        if command -v curl >/dev/null 2>&1; then
            curl -fL --progress-bar -o "$archive" "$URL"
        elif command -v wget >/dev/null 2>&1; then
            wget -q --show-progress -O "$archive" "$URL"
        else
            die "curl or wget is needed to download Rockfox."
        fi
    fi

    tar -xJf "$archive" -C "$tmp"
    [ -x "$tmp/rockfox/rockfox" ] || die "The download does not look like Rockfox."

    if [ -e "$APP" ]; then
        mv "$APP" "$tmp/old"
    fi
    mv "$tmp/rockfox" "$APP"
    installed=1
    ln -sf "$APP/rockfox" "$BIN/rockfox"

    for size in $SIZES; do
        icon="$APP/browser/chrome/icons/default/default$size.png"
        [ -f "$icon" ] || continue
        mkdir -p "$ICONS/${size}x${size}/apps"
        cp "$icon" "$ICONS/${size}x${size}/apps/rockfox.png"
    done

    cat > "$DESKTOP" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Rockfox
GenericName=Web Browser
GenericName[it]=Browser web
Comment=Browse the web
Comment[it]=Naviga in Internet
Exec="$APP/rockfox" %u
Icon=rockfox
Terminal=false
StartupNotify=true
StartupWMClass=rockfox
Categories=Network;WebBrowser;
MimeType=text/html;text/xml;application/xhtml+xml;x-scheme-handler/http;x-scheme-handler/https;
Actions=new-window;new-private-window;

[Desktop Action new-window]
Name=New Window
Name[it]=Nuova finestra
Exec="$APP/rockfox" --new-window %u

[Desktop Action new-private-window]
Name=New Private Window
Name[it]=Nuova finestra privata
Exec="$APP/rockfox" --private-window %u
EOF

    refresh
    version="$(sed -n 's/^Version=//p' "$APP/application.ini" | head -n 1)"
    say "Rockfox ${version} is installed in $APP"
    say "Open it from your application menu. It updates itself."
    say "To remove it, run this script again with --uninstall."
}

do_uninstall() {
    running && die "Rockfox is running. Close it and run this again."
    rm -rf "$APP"
    rm -f "$DESKTOP"
    if [ "$(readlink "$BIN/rockfox" 2>/dev/null || true)" = "$APP/rockfox" ]; then
        rm -f "$BIN/rockfox"
    fi
    for size in $SIZES; do
        rm -f "$ICONS/${size}x${size}/apps/rockfox.png"
    done
    refresh
    say "Rockfox is removed. Your profile in ~/.rockfox is kept; delete that folder to remove your data too."
}

case "${1:-}" in
    "") do_install ;;
    --uninstall) do_uninstall ;;
    *) die "unknown option: $1 (the only option is --uninstall)" ;;
esac
