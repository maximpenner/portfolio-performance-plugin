#!/usr/bin/env bash
# Collects the built Portfolio Performance in one place: writes a launcher
# for every operating system and architecture into bin/ of the checkout.
#
#   make-launchers.sh <pp-checkout>
#
# An optional step after building. The build puts the application for each
# system deep into portfolio-product/target/. A launcher starts it from
# there with a double click; the application itself is not copied, because
# it needs the folders next to it.
#
#   Linux     a link to the program: file managers run a program on a
#             double click, but open a script as text
#   macOS     a link to the application (.app)
#   Windows   a .cmd file
#
# Running the script twice gives the same result as running it once. A
# launcher of a system that is not built is removed. bin/ contains a
# .gitignore of its own, so git does not show the folder.
set -euo pipefail

die() {
    echo "make-launchers.sh: $*" >&2
    exit 1
}

[ "$#" -eq 1 ] || die "usage: make-launchers.sh <pp-checkout>"
[ -d "$1" ] || die "not a folder: $1"

PP="$(cd "$1" && pwd)"
[ -f "$PP/portfolio-app/pom.xml" ] || die "not a Portfolio Performance checkout: $PP"

# where the build puts the application, as seen from the checkout
PRODUCTS="portfolio-product/target/products/name.abuchen.portfolio.product"
BIN="$PP/bin"

# Git Bash on Windows copies instead of linking, and a copy does not start
CAN_LINK=true
if command -v cygpath >/dev/null 2>&1; then
    CAN_LINK=false
fi

written=()
skipped=()

# launcher <name> <application, below PRODUCTS> <"link" or "cmd">
launcher() {
    local name="$1" application="$PRODUCTS/$2" kind="$3"

    # the one of an earlier run; a link is never followed here
    rm -f -- "$BIN/$name"

    [ -e "$PP/$application" ] || return 0

    if [ "$kind" = "link" ] && [ "$CAN_LINK" = false ]; then
        skipped+=("$name")
        return 0
    fi

    mkdir -p "$BIN"

    # the path is relative to the launcher: the checkout can be moved
    if [ "$kind" = "link" ]; then
        ln -s "../$application" "$BIN/$name"
    else
        # the command prompt of Windows wants its own line ends and separators
        printf '%s\r\n' \
            '@echo off' \
            'rem Starts the Portfolio Performance built in this checkout.' \
            'rem Written by make-launchers.sh of portfolio-performance-plugin.' \
            "start \"\" \"%~dp0..\\${application//\//\\}\" %*" \
            >"$BIN/$name"
    fi

    written+=("$name")
}

launcher PortfolioPerformance-linux-x86_64 linux/gtk/x86_64/portfolio/PortfolioPerformance link
launcher PortfolioPerformance-linux-aarch64 linux/gtk/aarch64/portfolio/PortfolioPerformance link
launcher PortfolioPerformance-macos-x86_64.app macosx/cocoa/x86_64/PortfolioPerformance.app link
launcher PortfolioPerformance-macos-aarch64.app macosx/cocoa/aarch64/PortfolioPerformance.app link
launcher PortfolioPerformance-windows-x86_64.cmd win32/win32/x86_64/portfolio/PortfolioPerformance.exe cmd
launcher PortfolioPerformance-windows-aarch64.cmd win32/win32/aarch64/portfolio/PortfolioPerformance.exe cmd

[ "${#written[@]}" -gt 0 ] || die "nothing built in $PP/$PRODUCTS: build Portfolio Performance first"

# Portfolio Performance does not ignore the folder itself
printf '%s\n' '*' >"$BIN/.gitignore"

echo "Wrote ${#written[@]} launcher(s) to $BIN:"
for name in "${written[@]}"; do
    echo "  $name"
done

# "${skipped[@]}" of an empty list is an error in the bash of macOS
if [ "${#skipped[@]}" -gt 0 ]; then
    echo "Left out, because links cannot be made here:"
    for name in "${skipped[@]}"; do
        echo "  $name"
    done
fi
