-- Sigree Website — Phase 1 schema
-- Raw SQL, no ORM. Run this once against your PostgreSQL database.

CREATE TABLE tenure (
    id              SERIAL PRIMARY KEY,
    label           TEXT NOT NULL UNIQUE,        -- e.g. "Sigree'25-26"
    start_date      DATE NOT NULL,
    end_date        DATE NOT NULL,
    status          TEXT NOT NULL DEFAULT 'ACTIVE'
                        CHECK (status IN ('ACTIVE', 'DORMANT', 'CLOSED')),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- One row per position per tenure. Position can be left empty (member_name NULL)
-- except 'SECRETARY', enforced at the application layer during tenure rotation.
CREATE TABLE position (
    id              SERIAL PRIMARY KEY,
    tenure_id       INTEGER NOT NULL REFERENCES tenure(id) ON DELETE CASCADE,
    role_name       TEXT NOT NULL
                        CHECK (role_name IN (
                            'SECRETARY', 'ASEC1', 'ASEC2', 'TREASURER',
                            'FRESHMAN_COORDINATOR', 'CLUB_ADVISOR',
                            'KITCHEN_LEAD', 'MARKETING_LEAD', 'LOGISTICS_LEAD',
                            'DESIGN_LEAD', 'DECOR_LEAD', 'SPONSORSHIP_LEAD'
                        )),
    member_name     TEXT,
    phone           TEXT,
    email           TEXT,
    UNIQUE (tenure_id, role_name)
);

CREATE INDEX idx_position_tenure ON position(tenure_id);
