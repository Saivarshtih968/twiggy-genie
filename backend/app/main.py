
from fastapi import FastAPI
from app.api.profile import router as profile_router
from app.config import settings
from app.api.auth import router as auth_router
from app.api.eval import router as eval_router
from app.api.commerce import router as commerce_router
from app.api.cart import router as cart_router
from app.api.orders import router as orders_router
from contextlib import asynccontextmanager
from app.mcp_server import mcp, authenticated_mcp_app
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with mcp.session_manager.run():
        yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-powered food ordering platform using MCP.",
    lifespan=lifespan
)


# Register authentication routes
app.include_router(
    auth_router,
    prefix=settings.API_PREFIX
)


# Register profile routes
app.include_router(
    profile_router,
    prefix=settings.API_PREFIX
)


# Register evaluation routes
app.include_router(
    eval_router,
    prefix=settings.API_PREFIX
)
app.include_router(commerce_router, prefix=settings.API_PREFIX)

app.include_router(cart_router, prefix=settings.API_PREFIX)

app.include_router(orders_router, prefix=settings.API_PREFIX)




FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"

app.mount(
    "/frontend",
    StaticFiles(directory=str(FRONTEND_DIR)),
    name="frontend"
)

@app.get("/")
def root():
    return FileResponse(str(FRONTEND_DIR / "index.html"))


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "application": settings.APP_NAME
    }
app.mount("/", authenticated_mcp_app)