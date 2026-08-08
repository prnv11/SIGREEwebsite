from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.database import connect_db, disconnect_db
from app.scheduler import start_scheduler, stop_scheduler
from app.routers import tenure, login, event, menu, order, payment, cancellation, history


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()
    start_scheduler()
    yield
    stop_scheduler()
    await disconnect_db()


app = FastAPI(title="Sigree", lifespan=lifespan)

app.include_router(login.router)
app.include_router(tenure.router)
app.include_router(event.router)
app.include_router(menu.router)
app.include_router(order.router)
app.include_router(payment.router)
app.include_router(cancellation.router)
app.include_router(history.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
