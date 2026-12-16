#!/bin/bash
set -e
if [ $# -lt 3 ]; then
	cat 1>&2 <<- EOF
		Error: not enough arguments.
		Example usage, connects to the container 'database' and imports the data dump in 'filename.dump' into the database 'mdrdb'.
		$ ./import_db_dump.sh database mdrdb filename.dump
		This script assumes that the file 'filename.dump' exists in the directory
		'/db_backup' in the neo4j container.
		A local directory should be mounted at that path.
		Use 'native' instead of a container name for the host install made by
		create_neo4j_native.sh; the dump file is then read from db_backups/.
	EOF
	exit 2
fi
source "$(dirname "$0")/_neo4j_common.sh"
require_db_env
neo4j_target "$1"

echo "- Checking for database alias"
DBNAME=$(resolve_db_name "$2")

echo "- Checking that database $DBNAME exists"
DBLISTING=$(cypher "SHOW DATABASE \`$DBNAME\` YIELD *")
if [ -z "$DBLISTING" ]
then
	echo "Error, database $DBNAME does not exist"
	exit 1
fi

echo "- Link to dump file"
target_exec mkdir -p "$TARGET_TMP/load"
target_exec ln -sf "$BACKUP_DIR/$3" "$TARGET_TMP/load/$DBNAME.dump"

echo "- Stop database"
cypher "STOP DATABASE \`$DBNAME\`;"
echo "- Load dump"
admin database load --from-path="$TARGET_TMP/load/" --overwrite-destination=true "$DBNAME"
echo "- Create database if not already existing"
cypher "CREATE DATABASE \`$DBNAME\` IF NOT EXISTS;"
echo "- Start database"
cypher "START DATABASE \`$DBNAME\`;"
echo "- List existing databases"
cypher "SHOW DATABASES;"
