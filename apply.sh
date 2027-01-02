#!/usr/bin/env bash
# Applies the plugin overlay to a Portfolio Performance checkout.
#
#   apply.sh <pp-checkout>
#
# The files of overlay/ are copied into the checkout, and the patches of
# patches/ are applied. Applying twice gives the same result as applying
# once: the files are copied again, and a patch that is already applied is
# skipped. Nothing is ever taken back; to remove the overlay, reset the
# checkout with git. The script changes files only; it never stages, commits
# or unstages anything.
#
# The application is also told where this checkout is, so that it can offer the
# plugins listed in plugins/plugins.json. The path ends up in the build, and
# another one can be chosen in the application, on the page behind "Plugins".
# The version of this repository and the commits of both checkouts, which that
# page shows, end up in the build as well.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

die() {
    echo "apply.sh: $*" >&2
    exit 1
}

[ "$#" -eq 1 ] || die "usage: apply.sh <pp-checkout>"
[ -d "$1" ] || die "not a folder: $1"

PP="$(cd "$1" && pwd)"
[ -f "$PP/portfolio-app/pom.xml" ] || die "not a Portfolio Performance checkout: $PP"
git -C "$PP" rev-parse --git-dir >/dev/null 2>&1 || die "not a git checkout: $PP"

# read by PluginFolder.java
LOCATION_FILE="name.abuchen.portfolio.ui/src/name/abuchen/portfolio/ui/plugins/registry/plugins-folder.txt"
# read by Versions.java
COMMITS_FILE="name.abuchen.portfolio.ui/src/name/abuchen/portfolio/ui/plugins/registry/commits.properties"

# Git Bash on Windows writes paths its own way; the application needs the
# path as Windows writes it
FOLDER="$HERE"
if command -v cygpath >/dev/null 2>&1; then
    FOLDER="$(cygpath -w "$FOLDER")"
fi

# read line by line: the bash of macOS is too old for "mapfile"
files=()
while IFS= read -r file; do
    files+=("$file")
done < <(cd "$HERE/overlay" && find . -type f | sed 's|^\./||' | sort)

patches=()
while IFS= read -r patch; do
    patches+=("$patch")
done < <(find "$HERE/patches" -type f -name '*.patch' | sort)

[ "${#files[@]}" -gt 0 ] || die "no files in $HERE/overlay"
[ "${#patches[@]}" -gt 0 ] || die "no patches in $HERE/patches"

version="$(tr -d '[:space:]' <"$HERE/VERSION")"

tested="$(sed -n 's/^commit:[[:space:]]*//p' "$HERE/UPSTREAM")"
actual="$(git -C "$PP" rev-parse --verify -q HEAD || true)"
if [ -n "$tested" ] && [ -n "$actual" ] && [ "$actual" != "$tested" ]; then
    echo "Note: the checkout is at commit ${actual:0:10}, the overlay was tested with ${tested:0:10} (see UPSTREAM)"
fi

# The page of a repository on the internet, from the address git has for it.
# A name and a password in the address are left out, and what is no page, such
# as a folder, gives nothing.
page_of() {
    printf '%s\n' "$1" |
        sed -E -e 's|^(ssh://)?git@([^:/]+)[:/]|https://\2/|' -e 's|^https://[^/@]*@|https://|' \
            -e 's|/$||' -e 's|\.git$||' |
        grep -E '^https://[A-Za-z0-9._~/:-]+$' || true
}

# describe_commit <name> <checkout> <page of the repository>
describe_commit() {
    local hash
    hash="$(git -C "$2" rev-parse --verify -q HEAD)" || return 0
    printf '%s.commit=%s\n' "$1" "$hash"
    printf '%s.time=%s\n' "$1" "$(git -C "$2" -c log.showSignature=false log -1 --format=%cI)"
    [ -z "$3" ] || printf '%s.link=%s/commit/%s\n' "$1" "$3" "$hash"
}

describe_versions() {
    describe_commit application "$PP" "$(page_of "$(sed -n 's/^repository:[[:space:]]*//p' "$HERE/UPSTREAM")")"

    printf 'overlay.version=%s\n' "$version"
    # without git here, git would answer for a checkout around this folder
    [ -e "$HERE/.git" ] || return 0
    describe_commit overlay "$HERE" "$(page_of "$(git -C "$HERE" remote get-url origin 2>/dev/null || true)")"
    [ -z "$(git -C "$HERE" status --porcelain -- overlay patches)" ] || echo "overlay.changed=true"
}

# Everything is checked before anything is changed.

# the overlay only adds files; a change to a file of Portfolio Performance
# belongs into a patch
for file in "${files[@]}" "$LOCATION_FILE" "$COMMITS_FILE"; do
    ! git -C "$PP" cat-file -e "HEAD:$file" 2>/dev/null ||
        die "is a file of Portfolio Performance itself: $file"
done

# a patch that could be taken back is one that has been applied before
missing=()
for patch in "${patches[@]}"; do
    git -C "$PP" apply --reverse --check "$patch" 2>/dev/null || missing+=("$patch")
done

if [ "${#missing[@]}" -gt 0 ]; then
    git -C "$PP" apply --check "${missing[@]}" ||
        die "a patch does not fit: the file was changed, or this Portfolio Performance version differs from the tested one (see UPSTREAM)"
fi

for file in "${files[@]}"; do
    mkdir -p "$(dirname "$PP/$file")"
    cp -- "$HERE/overlay/$file" "$PP/$file"
done

mkdir -p "$(dirname "$PP/$LOCATION_FILE")"
printf '%s\n' "$FOLDER" >"$PP/$LOCATION_FILE"
describe_versions >"$PP/$COMMITS_FILE"

if [ "${#missing[@]}" -gt 0 ]; then
    git -C "$PP" apply "${missing[@]}"
fi

echo "Copied ${#files[@]} files to $PP"
echo "Applied ${#missing[@]} patch(es), $((${#patches[@]} - ${#missing[@]})) were already applied"
echo "Plugins are read from $FOLDER, until another folder is chosen in the application"
