-- Schéma minimal + données FICTIVES (exécuté une seule fois, à l'init du volume)
\getenv app_db_user APP_DB_USER
\getenv app_db_password APP_DB_PASSWORD
\getenv app_db_name POSTGRES_DB

SELECT format(
    'CREATE ROLE %I LOGIN PASSWORD %L',
    :'app_db_user',
    :'app_db_password'
) \gexec

CREATE TABLE IF NOT EXISTS ambulances (
    id         SERIAL PRIMARY KEY,
    plate      TEXT NOT NULL UNIQUE,
    status     TEXT NOT NULL DEFAULT 'available'
               CHECK (status IN ('available', 'busy', 'offline')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS positions (
    id           BIGSERIAL PRIMARY KEY,
    ambulance_id INT NOT NULL REFERENCES ambulances(id) ON DELETE CASCADE,
    lat          DOUBLE PRECISION NOT NULL CHECK (lat BETWEEN -90 AND 90),
    lon          DOUBLE PRECISION NOT NULL CHECK (lon BETWEEN -180 AND 180),
    recorded_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_positions_ambulance_time
    ON positions (ambulance_id, recorded_at DESC);

INSERT INTO ambulances (plate, status) VALUES
    ('TUN-0001', 'available'),
    ('TUN-0002', 'busy'),
    ('TUN-0003', 'offline')
ON CONFLICT (plate) DO NOTHING;

GRANT CONNECT ON DATABASE :"app_db_name" TO :"app_db_user";
GRANT USAGE ON SCHEMA public TO :"app_db_user";
GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA public TO :"app_db_user";
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO :"app_db_user";
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT, INSERT ON TABLES TO :"app_db_user";
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO :"app_db_user";
