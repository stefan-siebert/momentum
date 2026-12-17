set -eu
cd "$(dirname "${BASH_SOURCE[0]}")"
export JAVA_HOME="$PWD/runtime/jdk"
export PATH="$JAVA_HOME/bin:$PATH"
mkdir -p runtime/test-home
export HOME="$PWD/runtime/test-home" JAVA_TOOL_OPTIONS="-Duser.home=$PWD/runtime/test-home"
