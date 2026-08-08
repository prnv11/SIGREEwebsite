from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.database import connect_db, disconnect_db
from app.routers import tenure


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()
    yield
    await disconnect_db()


app = FastAPI(title="Sigree", lifespan=lifespan)

app.include_router(tenure.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
