#!/bin/bash
set -eu
cd "$(dirname "$0")"
g=$(echo ~/.local/share/flatpak/app/org.ghidra*/current/active/files/lib/ghidra)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp -a "$g" "$tmp/ghidra"
cp --remove-destination "$g/support/launch.properties.orig" "$tmp/ghidra/support/launch.properties"
cp -r XAP "$tmp/ghidra/Ghidra/Processors/"
export JAVA_TOOL_OPTIONS="-Duser.home=$tmp"
export JAVA_HOME=$(realpath "$g/../../jdk")
export PATH="$JAVA_HOME/bin:$PATH"
export HOME=$tmp
if [[ ${1:-} == gui ]]; then
    "$tmp/ghidra/support/launch.sh" fg jdk Ghidra "" "" ghidra.GhidraRun "$PWD/project/Momentum.gpr"
    exit
fi
"$tmp/ghidra/support/analyzeHeadless" "$PWD/project" Momentum -import vm.le -processor xap:LE:32:default -noanalysis -scriptPath "$PWD" -postScript Listing.java "$PWD/vm.asm"
