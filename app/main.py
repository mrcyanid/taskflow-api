from fastapi import FastAPI
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from . import models
from .database import engine
from .routers import auth, tasks

# Creates the tables on first run if they don't exist yet.
# For a real production app, swap this for Alembic migrations instead.
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="TaskFlow API",
    description="A task management backend with JWT auth, pagination, "
                 "rate limiting, and background notifications.",
    version="1.0.0",
)

app.state.limiter = tasks.limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.include_router(auth.router)
app.include_router(tasks.router)


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok"}
