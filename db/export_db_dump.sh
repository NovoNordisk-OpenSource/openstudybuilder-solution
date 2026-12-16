#!/bin/bash
set -e
if [ $# -lt 3 ]; then
	cat 1>&2 <<- EOF
		Error: not enough arguments.
		Example usage, connects to the container 'database' and dumps the database 'mdrdb'
		to a file named 'filename.dump'.
		$ ./export_db_dump.sh database mdrdb filename.dump
		The dump file is placed in '/db_backup' in the neo4j container.
		A local directory should be mounted at that path.
		Use 'native' instead of a container name for the host install made by
		create_neo4j_native.sh; the dump file is then placed in db_backups/.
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

target_exec mkdir -p "$TARGET_TMP/dump"

echo "- Stop database"
cypher "STOP DATABASE \`$DBNAME\`;"

echo "- Perform dump"
admin database dump --to-path="$TARGET_TMP/dump/" --overwrite-destination=true "$DBNAME"

echo "- Start database"
cypher "START DATABASE \`$DBNAME\`;"

echo "- List existing databases"
cypher "SHOW DATABASES;"

echo "- Move and rename dump file"
target_exec mv "$TARGET_TMP/dump/$DBNAME.dump" "$BACKUP_DIR/$3"
