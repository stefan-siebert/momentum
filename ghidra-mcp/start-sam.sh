#!/bin/bash
set -eu
cd "$(dirname "$0")/runtime"
export JAVA_HOME="$PWD/jdk"
export PATH="$JAVA_HOME/bin:$PATH"
exec ./ghidra/ghidraRun "$PWD/comparison/SamXAP2.gpr"
