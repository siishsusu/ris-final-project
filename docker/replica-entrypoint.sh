set -euo pipefail

PGDATA="${PGDATA:-/var/lib/postgresql/data/pgdata}"

mkdir -p "$PGDATA"

if [ ! -s "$PGDATA/PG_VERSION" ]; then
    echo "Waiting for PostgreSQL primary..."

    until pg_isready \
        -h postgres-primary \
        -p 5432 \
        -U "$REPLICATION_USER" \
        -d postgres
    do
        sleep 2
    done

    echo "Preparing replication credentials..."

    printf "postgres-primary:5432:replication:%s:%s\n" \
        "$REPLICATION_USER" \
        "$REPLICATION_PASSWORD" > /tmp/pgpass

    chmod 600 /tmp/pgpass

    export PGPASSFILE=/tmp/pgpass

    echo "Creating replica with pg_basebackup..."

    pg_basebackup \
        -h postgres-primary \
        -p 5432 \
        -D "$PGDATA" \
        -U "$REPLICATION_USER" \
        -Fp \
        -Xs \
        -P \
        -R

    cp /tmp/pgpass "$PGDATA/pgpass"

    echo "Replica initialized."
fi

echo "Fixing replication password file path..."

if [ -f "$PGDATA/pgpass" ]; then
    chown postgres:postgres "$PGDATA/pgpass"
    chmod 600 "$PGDATA/pgpass"
fi

if [ -f "$PGDATA/postgresql.auto.conf" ]; then
    sed -i \
        "s|/tmp/pgpass|$PGDATA/pgpass|g" \
        "$PGDATA/postgresql.auto.conf"
fi

echo "Setting PostgreSQL data directory ownership..."

chown -R postgres:postgres "$PGDATA"

echo "Setting PostgreSQL data directory permissions..."

chmod 700 "$PGDATA"

export PGPASSFILE="$PGDATA/pgpass"

echo "Starting PostgreSQL replica as postgres user..."

exec gosu postgres postgres \
    -D "$PGDATA" \
    -c "listen_addresses=*"
