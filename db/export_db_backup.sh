#!/bin/bash
set -e
if [ $# -lt 2 ]; then
	cat 1>&2 <<- EOF
		Error: not enough arguments
		Example usage, connects to the container 'database' and exports the database 'mdrdb' to a file
		named as the database name with the current date and time appended, "mdrdb-yyyy-MM-ddTHH-mm-ss.backup"
		$ ./export_db_backup.sh database mdrdb
		The backup file is placed in '/db_backup' in the neo4j container.
		A local directory should be mounted at that path.
		Use 'native' instead of a container name for the host install made by
		create_neo4j_native.sh; the backup file is then placed in db_backups/.
	EOF
	exit 2
fi
source "$(dirname "$0")/_neo4j_common.sh"
require_db_env
neo4j_target "$1"

echo "- Checking for database alias"
DBNAME=$(resolve_db_name "$2")

echo "- List existing databases"
cypher "SHOW DATABASES;"

echo "- Perform backup"
admin database backup --to-path="$BACKUP_DIR/" --type=FULL "$DBNAME"
