# Sigree Website

Preorder + payment platform for Sigree, the culinary club. Customers place and
pay for orders ahead of events; the club manages events, tenures, and
cancellation/refund requests.

## Stack

- **Backend:** FastAPI (async), raw SQL via `asyncpg` — no ORM
- **Database:** PostgreSQL
- **Payments:** Razorpay (checkout + refunds)
- **Frontend:** React (added in a later phase)

## Phase 1 — done

- Schema: `tenure`, `position`, `event`, `menu_item`, `customer_order`,
  `order_item`, `cancellation_request`, `payment_transaction`
- Tenure + position endpoints, with the rule that **Secretary must be filled
  before any other position** in a tenure

## Local setup

1. Create a PostgreSQL database and user, then run the schema:
   ```
   psql -U sigree_user -d sigree -f app/schema.sql
   ```
2. Copy `.env.example` to `.env` and fill in your local `DATABASE_URL`.
3. Install dependencies:
   ```
   python -m venv .venv
   source .venv/bin/activate   # .venv\Scripts\activate on Windows
   pip install -r requirements.txt
   ```
4. Run the API:
   ```
   uvicorn app.main:app --reload
   ```
5. Visit `http://localhost:8000/docs` for the interactive API docs.

## Roadmap

- [x] Phase 1: Schema, tenure/position management
- [ ] Phase 2: Event + menu management, public ordering page, order deadline enforcement
- [ ] Phase 3: Razorpay checkout integration, live dish-count dashboard
- [ ] Phase 4: Cancellation state machine, refund flow, call-secretary escalation
- [ ] Phase 5: Tenure rotation automation, dormancy detection, payout-detail reminders
- [ ] Phase 6: History page, deployment
