#!/bin/bash
source "$(dirname "$0")/env-compare.sh"
mkdir -p runtime/comparison comparison
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp -a runtime/project/Momentum.{gpr,rep} "$tmp/"
run_check(){
    runtime/ghidra/support/analyzeHeadless "$@" -noanalysis -scriptPath "$PWD" -postScript CompareXap.java "$PWD"
}
run_check "$tmp" Momentum -process vm.le -readOnly >runtime/old.log 2>&1
if [[ -f runtime/comparison/SamXAP2.gpr ]]; then
    runtime/ghidra/support/analyzeHeadless "$PWD/runtime/comparison" SamXAP2 -process vm.le -readOnly -noanalysis -scriptPath "$PWD" -postScript CompareXap.java "$PWD" verify >runtime/sam.log 2>&1
else
    run_check "$PWD/runtime/comparison" SamXAP2 -import "$PWD/../disasm/vm.le" -processor xap2:LE:16:default >runtime/sam.log 2>&1
fi
grep 'Comparison complete' runtime/old.log
grep 'Comparison complete' runtime/sam.log
