#!/usr/bin/env bash
# Install and start Neo4j Enterprise directly on the host, as an alternative to
# create_neo4j_local.sh which runs it in Docker.
#
# - Installs the latest Neo4j release into neo4j_native/<version>/, with
#   neo4j_native/current pointing at it. Re-running picks up a newer release.
# - Uses the same data/, import_files/ and db_backups/ directories as the Docker
#   setup, so either can be used on the same databases (never both at once).
# - Settings match create_neo4j_local.sh and are rewritten on every run.
#
# Requires a JDK supported by the Neo4j release (see _neo4j_common.sh for the lookup).
# Stop, start and check it with neo4j_native.sh (stop | start | status).
set -e

WD="$(dirname "$(realpath "$0")")"
echo "- Workdir: $WD"
source "$WD/_neo4j_common.sh"

echo "- Reading environment variables from $WD/.env"
source "$WD/.env"
require_db_env

find_java_home
echo "- Using JDK at ${JAVA_HOME:-$(command -v java)}"

DATA="$WD/data"
IMPORT="$WD/import_files"
DB_BACKUP_DIR="$WD/db_backups"
mkdir -p "$DATA" "$IMPORT" "$DB_BACKUP_DIR" "$NEO4J_NATIVE_ROOT/tmp"

# Stop a running native instance before reinstalling or reconfiguring it
if [ -x "$NEO4J_NATIVE_HOME/bin/neo4j" ] && "$NEO4J_NATIVE_HOME/bin/neo4j" status > /dev/null 2>&1; then
	echo "- Stopping running native Neo4j"
	"$NEO4J_NATIVE_HOME/bin/neo4j" stop
fi

# The Docker container and this install share the data directory, so they must never
# run at the same time. The container publishes its ports on the host, whatever Docker
# runtime is used, so a listener on the Bolt port catches a running container as well as
# anything else in the way.
if (exec 3<> "/dev/tcp/127.0.0.1/$NEO4J_MDR_BOLT_PORT") 2> /dev/null; then
	echo "Error: port $NEO4J_MDR_BOLT_PORT is already in use. Stop the neo4j_local container (or whatever holds the port) first." 1>&2
	exit 1
fi

echo "- Looking up latest Neo4j release"
VERSION=$(curl --fail --silent --show-error "https://dist.neo4j.org/versions/v2/neo4j-versions.json" | jq -r '."dist-tags".latest')
if [ -z "$VERSION" ] || [ "$VERSION" = "null" ]; then
	echo "Error: could not determine the latest Neo4j version" 1>&2
	exit 1
fi
INSTALL_DIR="$NEO4J_NATIVE_ROOT/$VERSION"

if [ -d "$INSTALL_DIR" ]; then
	echo "- Neo4j $VERSION is already installed"
else
	echo "- Downloading Neo4j Enterprise $VERSION"
	TARBALL_URL="https://dist.neo4j.org/neo4j-enterprise-$VERSION-unix.tar.gz"
	DOWNLOAD_DIR="$(mktemp -d)"
	trap 'rm -rf "$DOWNLOAD_DIR"' EXIT
	curl --fail --location --silent --show-error --output "$DOWNLOAD_DIR/neo4j.tar.gz" "$TARBALL_URL"
	EXPECTED_SHA=$(curl --fail --location --silent --show-error "$TARBALL_URL.sha256" | awk '{print $1}')
	if command -v sha256sum > /dev/null; then
		ACTUAL_SHA=$(sha256sum "$DOWNLOAD_DIR/neo4j.tar.gz" | awk '{print $1}')
	else
		ACTUAL_SHA=$(shasum -a 256 "$DOWNLOAD_DIR/neo4j.tar.gz" | awk '{print $1}')
	fi
	if [ "$EXPECTED_SHA" != "$ACTUAL_SHA" ]; then
		echo "Error: checksum mismatch for $TARBALL_URL" 1>&2
		exit 1
	fi
	echo "- Checksum verified, unpacking"
	mkdir -p "$DOWNLOAD_DIR/unpacked"
	tar -xzf "$DOWNLOAD_DIR/neo4j.tar.gz" -C "$DOWNLOAD_DIR/unpacked" --strip-components=1
	# APOC core ships in labs/; the Docker setup enables it through NEO4J_PLUGINS
	cp "$DOWNLOAD_DIR"/unpacked/labs/apoc-*-core.jar "$DOWNLOAD_DIR/unpacked/plugins/"
	# Keep the shipped config untouched, neo4j.conf is generated from it below
	cp "$DOWNLOAD_DIR/unpacked/conf/neo4j.conf" "$DOWNLOAD_DIR/unpacked/conf/neo4j.conf.dist"
	mv "$DOWNLOAD_DIR/unpacked" "$INSTALL_DIR"
fi
ln -sfn "$VERSION" "$NEO4J_NATIVE_HOME"

echo "- Writing configuration"
# Same settings as the environment variables in create_neo4j_local.sh
NEO4J_SETTINGS=(
	"server.directories.data=$DATA"
	"server.directories.import=$IMPORT"
	"server.memory.heap.max_size=4g"
	"server.memory.heap.initial_size=4g"
	"server.memory.pagecache.size=4g"
	"dbms.memory.transaction.total.max=6g"
	"dbms.max_databases=1000"
	"server.logs.gc.enabled=false"
	"db.logs.query.enabled=OFF"
	"server.metrics.enabled=false"
	# Grow transaction logs as needed instead of allocating 256 MiB per database up front
	"db.tx_log.preallocate=false"
	"server.bolt.listen_address=localhost:$NEO4J_MDR_BOLT_PORT"
	"server.http.listen_address=localhost:$NEO4J_MDR_HTTP_PORT"
	"server.bolt.advertised_address=$NEO4J_MDR_HOST:$NEO4J_MDR_BOLT_PORT"
	"server.http.advertised_address=$NEO4J_MDR_HOST:$NEO4J_MDR_HTTP_PORT"
	"dbms.security.procedures.unrestricted=apoc.*"
	# If you see 'Unable to find the transaction entry for the given change identifier' from
	# capture_changes in data corrections, uncomment these (see create_neo4j_local.sh):
	# "db.tx_log.rotation.retention_policy=keep_all"
	# "db.tx_log.rotation.size=256M"
	# "db.checkpoint.interval.time=15m"
	# "db.checkpoint.interval.tx=100000"
)
CONF="$NEO4J_NATIVE_HOME/conf/neo4j.conf"
{
	# Drop shipped lines for keys set here, so each setting appears exactly once
	KEYS_PATTERN=$(printf '%s\n' "${NEO4J_SETTINGS[@]}" | cut -d= -f1 | sed 's/\./\\./g' | paste -sd'|' -)
	grep -vE "^($KEYS_PATTERN)=" "$NEO4J_NATIVE_HOME/conf/neo4j.conf.dist"
	echo
	echo "# Added by create_neo4j_native.sh"
	printf '%s\n' "${NEO4J_SETTINGS[@]}"
} > "$CONF"
# APOC reads its settings from apoc.conf, not neo4j.conf
cat > "$NEO4J_NATIVE_HOME/conf/apoc.conf" <<- EOF
	apoc.import.file.enabled=true
	apoc.export.file.enabled=true
	apoc.trigger.enabled=true
EOF

echo "- Accepting the Neo4j Enterprise license"
"$NEO4J_NATIVE_HOME/bin/neo4j-admin" server license --accept-commercial > /dev/null

# Only takes effect when the system database is new; an existing data/ keeps its users
"$NEO4J_NATIVE_HOME/bin/neo4j-admin" dbms set-initial-password "$NEO4J_MDR_AUTH_PASSWORD" > /dev/null 2>&1 || true

echo "- Starting Neo4j $VERSION"
ulimit -n 10000 2> /dev/null || echo "  (could not raise the open file limit to 10000)"
"$NEO4J_NATIVE_HOME/bin/neo4j" start

echo "- Waiting for Bolt on port $NEO4J_MDR_BOLT_PORT"
for _ in $(seq 1 120); do
	if "$NEO4J_NATIVE_HOME/bin/cypher-shell" -d system -u "$NEO4J_MDR_AUTH_USER" -p "$NEO4J_MDR_AUTH_PASSWORD" \
		-a "neo4j://localhost:$NEO4J_MDR_BOLT_PORT" "SHOW DEFAULT DATABASE" > /dev/null 2>&1; then
		echo "- Neo4j is up"
		exit 0
	fi
	sleep 1
done
echo "Error: Neo4j did not come up within 120 s, see $NEO4J_NATIVE_HOME/logs/neo4j.log" 1>&2
exit 1
