FROM postgres:15

# Copy initialization scripts (run once)
COPY init.sql /docker-entrypoint-initdb.d/01-init.sql
COPY seed.sql /docker-entrypoint-initdb.d/02-seed.sql

# Optional: copy custom pg_hba.conf (safe)
COPY pg_hba.conf /etc/postgresql/pg_hba.conf

# Install extensions
RUN apt-get update && apt-get install -y \
    postgresql-contrib \
    && rm -rf /var/lib/apt/lists/*
