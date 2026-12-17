#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [[ ${1:-} == flatpak ]]; then
    files=$(realpath ~/.local/share/flatpak/app/org.ghidra_sre.Ghidra/current/active/files)
    export JAVA_HOME="$files/jdk"
    tmp=$(mktemp -d)
    trap 'rm -rf "$tmp"' EXIT
    g="$tmp/ghidra"
    cp -a "$files/lib/ghidra" "$g"
    cp --remove-destination "$g/support/launch.properties.orig" "$g/support/launch.properties"
    cp -r ../disasm/XAP "$g/Ghidra/Processors/"
    export HOME="$tmp" JAVA_TOOL_OPTIONS="-Duser.home=$tmp"
else
    g="$PWD/runtime/ghidra"
    export JAVA_HOME="$PWD/runtime/jdk"
fi
export PATH="$JAVA_HOME/bin:$PATH"
"$g/support/analyzeHeadless" "$PWD/runtime/project" Momentum -process vm.le -readOnly -noanalysis -scriptPath "$PWD" -postScript CheckMomentum.java >runtime/check.log 2>&1
grep 'Momentum XAP OK' runtime/check.log
