# shellcheck shell=bash
# shellcheck disable=SC2034  # variables set here are used by the scripts that source it
# Shared helpers for the database scripts in this directory. Source it, don't run it.
#
# The import/export scripts take a target as their first argument:
#   - the name of a Docker container running Neo4j (e.g. neo4j_local), or
#   - "native" for the host install made by create_neo4j_native.sh.
#
# After neo4j_target "$1", the scripts use:
#   target_exec CMD...   run a command where the database runs
#   cypher QUERY         run a query against the system database with cypher-shell
#   admin ARGS...        run neo4j-admin
#   $BACKUP_DIR          the db_backups directory, as seen by the target
#   $TARGET_TMP          a scratch directory, as seen by the target

DB_SCRIPTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Where create_neo4j_native.sh installs Neo4j. "current" is a symlink to the active version.
NEO4J_NATIVE_ROOT="${NEO4J_NATIVE_ROOT:-$DB_SCRIPTS_DIR/neo4j_native}"
NEO4J_NATIVE_HOME="$NEO4J_NATIVE_ROOT/current"

# Make sure a usable JDK is found: JAVA_HOME, or a working java on PATH (Neo4j uses
# either). On macOS /usr/bin/java is only a stub that fails without a JDK, and
# Homebrew's openjdk formulae are keg-only, so look for those explicitly.
find_java_home() {
	if [ -n "$JAVA_HOME" ] && [ -x "$JAVA_HOME/bin/java" ]; then
		return 0
	fi
	if command -v java > /dev/null && java -version > /dev/null 2>&1; then
		return 0
	fi
	local candidate
	if command -v brew > /dev/null; then
		for formula in openjdk@25 openjdk; do
			candidate="$(brew --prefix "$formula" 2> /dev/null)/libexec/openjdk.jdk/Contents/Home"
			if [ -x "$candidate/bin/java" ]; then
				export JAVA_HOME="$candidate"
				return 0
			fi
		done
	fi
	if [ -x /usr/libexec/java_home ] && candidate="$(/usr/libexec/java_home 2> /dev/null)" && [ -x "$candidate/bin/java" ]; then
		export JAVA_HOME="$candidate"
		return 0
	fi
	echo "Error: no JDK found. Install one (e.g. 'brew install openjdk@25') or set JAVA_HOME." 1>&2
	return 1
}

neo4j_target() {
	if [ "$1" = "native" ]; then
		if [ ! -x "$NEO4J_NATIVE_HOME/bin/neo4j" ]; then
			echo "Error: no native install at $NEO4J_NATIVE_HOME, run create_neo4j_native.sh first" 1>&2
			exit 2
		fi
		find_java_home || exit 2
		NEO4J_BIN="$NEO4J_NATIVE_HOME/bin"
		BACKUP_DIR="$DB_SCRIPTS_DIR/db_backups"
		TARGET_TMP="$NEO4J_NATIVE_ROOT/tmp"
		target_exec() { "$@"; }
	else
		CONTAINER="$1"
		NEO4J_BIN="/var/lib/neo4j/bin"
		BACKUP_DIR="/db_backup"
		TARGET_TMP="/tmp"
		target_exec() { docker exec "$CONTAINER" "$@"; }
	fi
}

cypher() {
	target_exec "$NEO4J_BIN/cypher-shell" -d system -u "$NEO4J_MDR_AUTH_USER" -p "$NEO4J_MDR_AUTH_PASSWORD" -a "neo4j://localhost:$NEO4J_MDR_BOLT_PORT" "$@"
}

admin() {
	target_exec "$NEO4J_BIN/neo4j-admin" "$@"
}

require_db_env() {
	if [ -z "$NEO4J_MDR_AUTH_USER" ] || [ -z "$NEO4J_MDR_AUTH_PASSWORD" ] || [ -z "$NEO4J_MDR_BOLT_PORT" ]; then
		echo "Missing one or several environment variables for db connection, needed: NEO4J_MDR_AUTH_USER, NEO4J_MDR_AUTH_PASSWORD, NEO4J_MDR_BOLT_PORT"
		exit 2
	fi
}

# Resolve an alias to the database it points at, or echo the name unchanged.
resolve_db_name() {
	local name
	name=$(cypher "SHOW ALIASES FOR DATABASE YIELD * WHERE name=\"$1\" RETURN database" | tail -n 1 | tr -d '"')
	if [ -z "$name" ]; then
		echo "$1"
	else
		echo "$1 is an alias for database $name" 1>&2
		echo "$name"
	fi
}
