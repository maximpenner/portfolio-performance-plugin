#!/usr/bin/env bash
# Builds a Portfolio Performance checkout and keeps the build inside it.
#
#   build.sh <pp-checkout> [arguments for Maven]
#
# Without arguments for Maven the application is built and its tests are
# skipped ("verify -DskipTests").
#
# Maven would put itself and everything it downloads, more than a gigabyte,
# into the home folder of the user (.m2). Here both go into .local-build/ of
# the checkout: Maven itself into m2/wrapper/, the downloads into
# m2/repository/. .local-build/ contains a .gitignore of its own, so git does
# not show the folder and "git clean -fd" keeps the downloads.
#
# The build needs a Java 25 JDK, in JAVA_HOME or as "java" on the path.
set -euo pipefail

die() {
    echo "build.sh: $*" >&2
    exit 1
}

[ "$#" -ge 1 ] || die "usage: build.sh <pp-checkout> [arguments for Maven]"
[ -d "$1" ] || die "not a folder: $1"

PP="$(cd "$1" && pwd)"
[ -f "$PP/portfolio-app/pom.xml" ] || die "not a Portfolio Performance checkout: $PP"
shift

if [ "$#" -eq 0 ]; then
    set -- verify -DskipTests
fi

LOCAL="$PP/.local-build"
mkdir -p "$LOCAL"
[ -f "$LOCAL/.gitignore" ] || printf '*\n' > "$LOCAL/.gitignore"

# read by mvnw: where it puts Maven itself
export MAVEN_USER_HOME="$LOCAL/m2"

# the tests of the plugin system open a browser, which keeps a cache; on Linux it is where these say
export XDG_CACHE_HOME="$LOCAL/test-browser/cache" XDG_DATA_HOME="$LOCAL/test-browser/data"

cd "$PP"
exec ./mvnw "-Dmaven.repo.local=$MAVEN_USER_HOME/repository" -f portfolio-app/pom.xml "$@"
