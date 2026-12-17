#!/usr/bin/env bash
# Control the host install made by create_neo4j_native.sh.
# Passes its arguments to neo4j, after locating a JDK, e.g.:
#   ./neo4j_native.sh status
#   ./neo4j_native.sh stop
#   ./neo4j_native.sh start
set -e
source "$(dirname "$(realpath "$0")")/_neo4j_common.sh"
if [ ! -x "$NEO4J_NATIVE_HOME/bin/neo4j" ]; then
	echo "Error: no native install at $NEO4J_NATIVE_HOME, run create_neo4j_native.sh first" 1>&2
	exit 2
fi
find_java_home
if [ "$1" = "start" ]; then
	ulimit -n 10000 2> /dev/null || true
fi
exec "$NEO4J_NATIVE_HOME/bin/neo4j" "$@"
