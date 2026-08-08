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

-- Phase 2 additions: auth credentials, events, menu, orders

CREATE TABLE credential (
    id              SERIAL PRIMARY KEY,
    position_id     INTEGER NOT NULL UNIQUE REFERENCES position(id) ON DELETE CASCADE,
    email           TEXT NOT NULL UNIQUE,
    password_hash   TEXT NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE event (
    id                    SERIAL PRIMARY KEY,
    tenure_id             INTEGER NOT NULL REFERENCES tenure(id) ON DELETE CASCADE,
    name                  TEXT NOT NULL,
    event_date            DATE NOT NULL,
    order_deadline        TIMESTAMPTZ NOT NULL,
    cancellation_allowed  BOOLEAN NOT NULL DEFAULT true,
    color_theme           TEXT,
    design_notes          TEXT,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE menu_item (
    id              SERIAL PRIMARY KEY,
    event_id        INTEGER NOT NULL REFERENCES event(id) ON DELETE CASCADE,
    name            TEXT NOT NULL,
    price           NUMERIC(10, 2) NOT NULL,
    description     TEXT
);

CREATE TABLE customer_order (
    id                  SERIAL PRIMARY KEY,
    event_id            INTEGER NOT NULL REFERENCES event(id),
    customer_name       TEXT NOT NULL,
    customer_id         TEXT NOT NULL,
    customer_phone      TEXT NOT NULL,
    status              TEXT NOT NULL DEFAULT 'PLACED'
                            CHECK (status IN (
                                'PLACED', 'CONFIRMED', 'CANCEL_REQUESTED', 'CANCELLED'
                            )),
    total_amount        NUMERIC(10, 2) NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE order_item (
    id              SERIAL PRIMARY KEY,
    order_id        INTEGER NOT NULL REFERENCES customer_order(id) ON DELETE CASCADE,
    menu_item_id    INTEGER NOT NULL REFERENCES menu_item(id),
    quantity        INTEGER NOT NULL CHECK (quantity > 0)
);

CREATE INDEX idx_order_event ON customer_order(event_id);
CREATE INDEX idx_order_item_order ON order_item(order_id);
CREATE INDEX idx_event_tenure ON event(tenure_id);

-- Phase 3 addition: payment transactions (Razorpay)

CREATE TABLE payment_transaction (
    id                      SERIAL PRIMARY KEY,
    order_id                INTEGER NOT NULL REFERENCES customer_order(id),
    razorpay_order_id       TEXT,
    razorpay_payment_id     TEXT,
    razorpay_refund_id      TEXT,
    amount                  NUMERIC(10, 2) NOT NULL,
    status                  TEXT NOT NULL DEFAULT 'PENDING'
                                CHECK (status IN ('PENDING', 'PAID', 'REFUNDED', 'FAILED')),
    created_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_payment_order ON payment_transaction(order_id);

-- Phase 4 addition: cancellation requests

CREATE TABLE cancellation_request (
    id              SERIAL PRIMARY KEY,
    order_id        INTEGER NOT NULL REFERENCES customer_order(id) ON DELETE CASCADE,
    reason          TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'PENDING'
                        CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED', 'ESCALATED')),
    decided_by      INTEGER REFERENCES position(id),
    decided_at      TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_cancellation_order ON cancellation_request(order_id);

-- Phase 5 additions: payout account tracking, tenure dormancy fields

ALTER TABLE tenure ADD COLUMN needs_payout_update BOOLEAN NOT NULL DEFAULT true;
ALTER TABLE tenure ADD COLUMN reminder_sent BOOLEAN NOT NULL DEFAULT false;

CREATE TABLE payout_account (
    id                  SERIAL PRIMARY KEY,
    tenure_id           INTEGER NOT NULL UNIQUE REFERENCES tenure(id) ON DELETE CASCADE,
    account_holder_name TEXT NOT NULL,
    account_number      TEXT NOT NULL,
    ifsc                TEXT NOT NULL,
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);
