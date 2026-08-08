# Sigree Website

Preorder + payment platform for Sigree, the culinary club. Customers place
and pay for orders ahead of events; the club manages events, tenures, and
cancellation/refund requests.

## Stack

- **Backend:** FastAPI (async), raw SQL via `asyncpg` — no ORM
- **Database:** PostgreSQL
- **Payments:** Razorpay (checkout + refunds)
- **Auth:** JWT, role-based, credentials tied to elected positions
- **Frontend:** React + Vite

## Status: all phases scaffolded and building cleanly

- [x] Phase 1: Schema, tenure/position management (Secretary-first rule enforced)
- [x] Phase 2: Events, menu items, public ordering, order-deadline enforcement
- [x] Phase 3: Razorpay checkout, payment verification, live dish-count tally
- [x] Phase 4: Cancellation state machine, refund flow, call-secretary escalation
- [x] Phase 5: Tenure rotation, dormancy detection + reminder emails, payout-account tracking
- [x] Phase 6: History page, owner-gated reactivation after dormancy

**Not yet done, and should be done before this touches real money or real
students:** end-to-end testing against a live Postgres + Razorpay test
account (only import-level checks have been run so far), a security review
of the auth layer (see `app/auth.py` docstring), and actually wiring up
SMTP + Razorpay + JWT secrets in a real `.env`. Treat this as a strong,
working first draft, not a finished production system.

## Local setup — backend

1. Create a PostgreSQL database, then run the schema:
   ```
   psql -U sigree_user -d sigree -f app/schema.sql
   ```
2. Copy `.env.example` to `.env` and fill in real values — especially
   `JWT_SECRET_KEY`, `RAZORPAY_KEY_ID`/`SECRET` (use test-mode keys first),
   and `OWNER_PASSWORD`.
3. Install dependencies:
   ```
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
   Note: the Razorpay SDK depends on `pkg_resources`, which needs
   `setuptools<81` on newer Python — install with
   `pip install "setuptools<81"` first if you hit an import error.
4. Run the API:
   ```
   uvicorn app.main:app --reload
   ```
5. Visit `http://localhost:8000/docs` for interactive API docs.

### Bootstrapping the first tenure

There's no seed data. To get started:
1. `POST /tenure` to create `Sigree'25-26`.
2. `PUT /tenure/position` with `role_name: "SECRETARY"` — this must be the
   first position filled, enforced by the API.
3. For the very first-ever secretary, insert their `credential` row
   directly via `psql` (no one can be logged in yet to call
   `/auth/set-credential`, since that endpoint itself requires a Secretary
   token). From then on, each new Secretary is set up by the outgoing one.
4. Log in as Secretary, then fill remaining positions and set payout
   account details via `PUT /tenure/payout-account` (required before
   ordering opens — see `needs_payout_update` on `tenure`).

## Local setup — frontend

```
cd frontend
npm install
npm run dev
```

Runs on `http://localhost:5173`, proxying `/api/*` to the backend on
`:8000` (see `vite.config.js`). Set `VITE_RAZORPAY_KEY_ID` in a
`frontend/.env` file for the checkout widget to load correctly.

## Design notes worth knowing before you extend this

- **No ORM, by design** — every query in `app/routers/*.py` is raw SQL via
  `asyncpg`, matching your SQL background rather than introducing an
  abstraction layer.
- **State machines, not status flags** — `app/state_machine.py` is the only
  place order/cancellation status transitions are validated. Don't set
  `.status` directly anywhere else.
- **Dormancy reactivation is intentionally manual** — the scheduler marks a
  tenure dormant automatically, but reactivating it requires the `OWNER`
  role explicitly, matching the human-approval process (new Secretary →
  Cultural Secretary → owner) rather than trying to automate a judgment call.
- **Payout account re-entry each tenure** — since Secretary rotates
  annually and settlement is tied to their KYC, `needs_payout_update` blocks
  new orders until the new Secretary re-enters payout details each tenure.
