# Neo4j Database

Utilities and scripts for setting up and managing the Neo4j MDR database.

Prerequisites (Docker, Python 3.14, uv) are documented in the
[repository root README](../README.md#prerequisites). Install those first.

---
## Setup environment variables
Create `.env` file (in the root of cloned repository). Use the `.env.example` file as a template and adjust as needed.

---
## Least-privileged roles for the API apps (Enterprise only)

Optionally, `init_neo4j.py` provisions two Neo4j roles so that once a connection is
authenticated as one or the other, it cannot see the other half's data: an `mdr` role
that can see everything except `:CDISCStaging` nodes, and a `staging` role that can
only see `:CDISCStaging` nodes. This is fine-grained RBAC, a **Neo4j Enterprise**
feature — on Community, or if the env vars below are left unset, provisioning is
silently skipped and every connection keeps using the admin user exactly as before.
This is defence in depth, not something the apps depend on for correctness.

Add these to the same `.env` if you want the two API apps (`clinical_mdr_api` and
`standards_import`) to connect with less-privileged users instead of the admin one:
```
NEO4J_MDR_ROLE_USER=mdr_user
NEO4J_MDR_ROLE_PASSWORD=<a-different-password>
NEO4J_STAGING_ROLE_USER=staging_user
NEO4J_STAGING_ROLE_PASSWORD=<a-different-password>
```
Point each app's `NEO4J_DSN`/`STANDARDS_IMPORT_STAGING_DSN` at the matching user once
provisioned (see `api/.env.example`). Everything else — migrations,
`db_schema_migration`, `verifications`, NeoDash, `export` — keeps connecting as the
admin user for now; only the two API apps use these roles.

---
## Create container
Create/re-create and start the `neo4j_local` container. Run this from the `db`
directory:

```sh
$ ./create_neo4j_local.sh
```

The `create_neo4j_local.sh` script uses variables from the `.env` file.

**Note:** After creating the database container, it can be started and stopped with `docker start neo4j_local` and `docker stop neo4j_local`.

**Note:**
On very first run of `create_neo4j_local.sh` at the beginning of command output you may see an error message `Error: No such container: neo4j_local` which is perfectly normal at very first run.

**Warning:**
You may notice from there that after starting the docker container for the neo4j database, some folder of the project are not anymore owned by your user.
Then you will have to change them back before working with the neo4j_local!

---
## Verify container is running
In order to verify that the neo4j_local docker is running, you can run the following:
```sh
$ docker ps
```
You will get a docker table of running container

---
## Running Neo4j on the host instead of Docker

Neo4j is a Java application and can also run directly on the host, on macOS, Linux or
WSL, with no Docker needed at all. That is simpler where running Docker is a hassle, such
as WSL, and faster on macOS, where Docker runs containers in a Linux VM.

```sh
$ ./create_neo4j_native.sh
```

The script downloads the latest Neo4j Enterprise release (checksum verified) into
`neo4j_native/<version>/`, points `neo4j_native/current` at it, writes the same settings
that `create_neo4j_local.sh` passes to the container, and starts Neo4j. Re-running it
reconfigures and restarts, and picks up a newer release when there is one. It needs `jq`
and a JDK supported by that release: `JAVA_HOME` or `java` on `PATH` is used, and on
macOS a Homebrew JDK (`brew install openjdk@25`) is found as well.

It uses the same `data/`, `import_files/` and `db_backups/` directories as the container,
so both setups work on the same databases. They must never run at the same time; the
script refuses to start while something listens on the Bolt port. A newer release
migrates the store when it opens it, so after using the native install, update the image
(`docker pull neo4j:enterprise`) before going back to the container.

Stop and start it with `./neo4j_native.sh stop` and `./neo4j_native.sh start`
(`./neo4j_native.sh status` shows whether it runs). The wrapper locates the JDK and passes
its arguments to `neo4j`. Logs are in `neo4j_native/current/logs/`.

Measured on one Apple Silicon Mac against the Docker setup (Colima, virtiofs), with the
same data: a trivial query round trip takes about 0.3 ms instead of 0.75 ms, and
`neo4j-admin` dump and load are 3 to 10 times faster. Small write transactions are
slower (about 4.3 ms instead of 2.65 ms per commit), because on macOS the JVM forces
each commit to the physical disk (`F_FULLFSYNC`) while the VM does not. Neither Neo4j nor
the JVM has a setting to turn that off.

## Neo4j MCP server for AI assistants

The repository ships a root-level `.mcp.json` that registers the official
[`mcp-neo4j-cypher`](https://github.com/neo4j-contrib/mcp-neo4j) MCP server
(read-only), so MCP-aware tools (Claude Code, Copilot CLI, ...) can inspect the graph schema and run
read Cypher queries against your local database. It needs [`uv`](https://docs.astral.sh/uv/) (for `uvx`).

No setup is needed: `_tools/neo4j_mcp.py` (started by `.mcp.json`) reads `NEO4J_DSN` from your
existing `api/.env` (or the environment) and derives URI, user, password and database from it.
The database name is the DSN path (default `neo4j`); `NEO4J_DATABASE` is ignored.

To check what will be used without starting the server (the password is shown only as set/empty):

```sh
python3 _tools/neo4j_mcp.py --dry-run
```

The server runs with `NEO4J_READ_ONLY=true`; do not disable it against shared databases.

## Reading container logs
The standard output from the container can be read with the logs command:
```sh
$ docker logs neo4j_local
```

The log can be followed by adding the `--follow` flag:
```sh
$ docker logs neo4j_local --follow
```
Stop following with ctrl-C.

Other log files are stored inside the container and can be read like this (assuming the container is running):
```sh
$ docker exec neo4j_local cat /var/lib/neo4j/logs/debug.log | less
```
See the neo4j documentation for what log files are available.

---
## Folders mounted in the docker container

The `create_neo4j_local.sh` script creates and mounts several directories in the container.

- `import_files`: Files placed here become available for loading with Cypher queries such as:

  ```LOAD CSV WITH HEADERS FROM 'file:///my_file.csv'```

- `load_scripts`. Place .cypher files here to make them available for running with `cypher-shell`:

   ```docker exec neo4j_local bin/cypher-shell --file load_scripts/my_script.cypher --database neo4j --user neo4j --password <your-neo4j-password> --fail-at-end```.

- `db_import` and `db_export`: Used to export and import databases backups. 

## Initial setup - After installation of Docker
---
### Sync dependencies with uv

Create or update the virtual environment by running:

```
$ uv sync --group dev
```

### Initiate neo4j database

#### Keeping or clearing existing data
The initialization script uses two environment varaibles to determine how to handle any
existing database:
```
NEO4J_MDR_CLEAR_DATABASE=false
NEO4J_MDR_BACKUP_DATABASE=false
```

If `NEO4J_MDR_CLEAR_DATABASE` is set to `false`, then the database is left as is.
If it's set to `true`, it clears the database.
When clearing, the existing database can be kept as a backup.
To do this, set `NEO4J_MDR_BACKUP_DATABASE` to `true`.
Then the existing database will be kept under a different name.

This desired database name is given by the `NEO4J_MDR_DATABASE` environment variable. 
This name will be created as an alias that points at the actual database.
This is done in order to work around the limitation that a database in neo4j cannot be renamed.
Using aliases makes it possible to keep a backup copy of the database when clearing.
The actual database name can be controlled via the `NEO4J_MDR_DATABASE_DBNAME` environment variable. 
```
NEO4J_MDR_DATABASE_DBNAME=some-name
```
If this variable is set to a value that does not start with "auto", it will be used as the database name.
Note that the name must follow the neo4j
[database naming rules](https://neo4j.com/docs/cypher-manual/current/databases/#administration-databases-create-database),
meaning that the name must start with a letter and can only contain letters, numbers, dots and dashes.
Underscores and other special characters are not allowed.
If the variable is not set, or set to something starting with "auto", the database name will be generated
by appending the current date and time to the value of `NEO4J_MDR_DATABASE`,
for example "mydbname-2022.08.15-12.25"

#### Running initialization

Initiate the database using uv:

```
$ uv run poe init_neo4j
```

#### Choosing which schema to create

The indexes and constraints are split in two groups, defined in `db_schema.py`:

- `mdr`: the OpenStudyBuilder domain data (`INDEXES`, `TEXT_INDEXES`, `FULLTEXT_INDEXES`, `REL_INDEXES`, `CONSTRAINTS`).
- `staging`: the CDISC staging data carrying the `:CDISCStaging` marker label (`STAGING_*`).

Use the `--schema` option to select which group is created. The default is `all`.

```
$ uv run poe init_neo4j                      # same as --schema all
$ uv run poe init_neo4j --schema mdr
$ uv run poe init_neo4j --schema staging
```

Notes:
- The MDR seed data (`TemplateParameter` tree, `NA` template parameter value, `:Counter` nodes)
  is only loaded with `all` or `mdr`.
- Database/alias creation and role provisioning are not affected by this option.

---
### Verify setup is correctly done

Verify that neo4j browser/database is accessible on `http://localhost:5074` (user: `neo4j`, password: the value of `NEO4J_MDR_AUTH_PASSWORD` from your `.env`)

---

# Populate the database
Before OpenStudyBuilder can be used, the database must be populated.
The database should have been initialized as part of the build steps above.
If not, see [Initiate neo4j database](#initiate-neo4j-database). 

Populating the database consists of two steps that must be performed in order:

1. **CDISC standards**

   Imports all CDISC terms. Writes directly to Neo4j; the API does not need to
   be running. See [`import_standards/README.md`](../import_standards/README.md).

2. **Sponsor library**

   Creates the sponsor codelists and a set of mock data for example projects
   and studies. Imports through the API, so the API must be running first —
   see [`api/README.md`](../api/README.md).
   Then follow [`import_sponsor_data/README.md`](../import_sponsor_data/README.md).

The full order, including this database initialisation step, is in the
[root README](../README.md#populate-the-database).

---

# Exporting a database backup

The backup and dump scripts below take the container name as their first argument.
For the host install made by `create_neo4j_native.sh`, pass `native` instead, e.g.
`./export_db_backup.sh native neo4j`. The files are read from and written to `./db_backups/`
in both cases.

The script `export_db_backup.sh` can be used to back the contents of a database.

For example, this connects to the container `neo4j_local` and exports the database `neo4j` to the file `./db_backups/neo4j-{timestamp}.backup`.
```sh
$ export $(grep -v '^#' .env | xargs)
$ ./export_db_backup.sh neo4j_local neo4j
```


# Importing a database backup

The script `import_db_backup.sh` can be used to import a backup into a database.

For example, this connects to the container `neo4j_local` and imports the file `./db_backups/neo4j-{timestamp}.backup` into the database `neo4j`.
```sh
$ export $(grep -v '^#' .env | xargs)
$ ./import_db_backup.sh neo4j_local neo4j neo4j-{timestamp}.backup
```
This replaces any existing content in the database `neo4j` with the data stored in the file `./db_backups/neo4j-{timestamp}.backup`.

# Importing a database dump

In case you have a dump instead of a backup, the script `import_db_dump.sh` can be used instead.

```sh
$ ./import_db_dump.sh neo4j_local neo4j filename.dump
```

---

# Exporting a database as Cypher statements

The script `export_to_cypher.py` can be used to back up the contents of a database.
Compared to the `export_db_backup.sh` script, this method can export from any database
that can be accessed via bolt.
The downside is that it takes considerably longer to run.

A read-only account is sufficient.

It connects to the database specified by the same environment variables as the init script:
```
NEO4J_MDR_DATABASE
NEO4J_MDR_HOST
NEO4J_MDR_BOLT_PORT
NEO4J_MDR_AUTH_USER
NEO4J_MDR_AUTH_PASSWORD
```

Run it with uv:
```
$ uv run poe export_to_cypher
```

This dumps all the data in the database as Cyper statements.
The filename is set to `dump_{NEO4J_MDR_DATABASE}.cypher`.

# Importing a database from Cypher statements

The script `import_from_cypher.py` can be used to import a file with Cypher statements.
Compared to the `import_db_backup.sh` script, this method can import into any database
that can be accessed via bolt.
The downside is that it takes considerably longer to run.

An account with write access and database management privileges is required.

It connects to the database specified by the same environment variables as the init script:
```
NEO4J_MDR_DATABASE
NEO4J_MDR_HOST
NEO4J_MDR_BOLT_PORT
NEO4J_MDR_AUTH_USER
NEO4J_MDR_AUTH_PASSWORD
```


Run it with uv, specifying the filename to read from:
```
$ uv run poe import_from_cypher dump_example.cypher
```

The database is created if it doesn't already exist.
If it does exist, it should be empty to avoid any errors due to conflicts.

# Import NeoDash reports
The script `import_reports` can be used to import pre-built NeoDash reports into the Neo4j database. That way, anyone connecting to the database using NeoDash will see a list of available reports to browse.

It connects to the database specified by the same environment variables as the init script:
```
NEO4J_MDR_DATABASE
NEO4J_MDR_HOST
NEO4J_MDR_BOLT_PORT
NEO4J_MDR_AUTH_USER
NEO4J_MDR_AUTH_PASSWORD
```
Run it with uv, specifying the directory where the reports JSON files are stored:
```
$ uv run poe import_reports "neodash_reports"
```

## How to Connect to NeoDash  

NeoDash can be accessed in two ways:  
1. Directly from the **Neo4j Browser**.  
2. Through the standalone site: [http://neodash.graphapp.io/](http://neodash.graphapp.io/).  

### Connecting to the Standalone Site  
To connect via the standalone site, follow these steps:  

1. **Ensure you are using HTTP, not HTTPS.** NeoDash requires an HTTP connection, so make sure the URL starts with `http://` instead of `https://`.  
2. Once on the NeoDash site, enter the following database connection details:  
   - **Host:** `NEO4J_MDR_HOST`  
   - **Bolt Port:** `NEO4J_MDR_BOLT_PORT`  
   - **Database Name:** `NEO4J_MDR_DATABASE`  
   - **Password:** `NEO4J_MDR_AUTH_PASSWORD`  
3. Click **Connect** to log in.  

### Accessing or Creating Dashboards  
- If you have already imported NeoDash reports in the previous step, you will see the existing dashboards.  
- To create a new dashboard, click **New Dashboard** and start building your reports.  

# Clear staging data
The script `clear_staging` deletes every node carrying the `:CDISCStaging` marker label
(and every relationship attached to those nodes). MDR data — nodes without that label —
is completely untouched.

This is useful during local development when you want to re-run a staging import from
scratch without resetting the entire MDR database.

```sh
$ pipenv run clear_staging
```

The target database is read from `STANDARDS_IMPORT_STAGING_DSN` (same env var the
standards-import API uses). In the merged deployment that resolves to the same Neo4j
database as `NEO4J_DSN`; in a split deployment it can point at a separate server or
database. If `STANDARDS_IMPORT_STAGING_DSN` is not set the script falls back to
`NEO4J_DSN`.

The script is idempotent: safe to run on an already-empty database, and will print
before/after node counts so you can confirm what was deleted.

---

# Update CT stats
The script `update_ct_stats` loops through all CT packages to update the counters of added, modified and removed terms and codelists.
This is intended to be run periodically to keep these counters up to date.

The script reuses a fair bit of code from the API.
A future improvement could be to build this update functionality directy into the API.
