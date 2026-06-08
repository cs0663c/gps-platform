import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.database import engine, Base
from app.core.security import hash_password
from app.api.v1.router import router as api_v1_router
from app.api.ws import router as ws_router, broadcast_redis_to_ws
from app.protocols.registry import protocol_registry
from app.protocols.jt808 import JT808Parser
from app.protocols.mqtt_parser import MQTTParser
from app.servers.tcp_server import tcp_server
from app.servers.mqtt_client import mqtt_client
from app.utils.redis_pubsub import get_redis

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
settings = get_settings()


async def seed_admin():
    """Create default admin user if none exists."""
    from sqlalchemy import select
    from app.models.user import User
    from app.core.database import async_session

    async with async_session() as db:
        result = await db.execute(select(User).where(User.role == "admin"))
        if result.scalar_one_or_none() is None:
            admin = User(
                username=settings.ADMIN_USERNAME,
                password_hash=hash_password(settings.ADMIN_PASSWORD),
                role="admin",
            )
            db.add(admin)
            await db.commit()
            logger.info(f"Default admin created: {settings.ADMIN_USERNAME}")


async def init_protocols():
    """Register protocol parsers."""
    protocol_registry.register(JT808Parser(), default=True)
    protocol_registry.register(MQTTParser())
    logger.info(f"Registered protocols: {protocol_registry.list_protocols()}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting GPS Tracking Platform...")

    # Create tables (for development; use Alembic in production)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    await seed_admin()
    await init_protocols()

    # Start TCP server for device connections
    asyncio.create_task(tcp_server.start())

    # Start MQTT client
    asyncio.create_task(mqtt_client.start())

    # Start Redis → WebSocket broadcast
    asyncio.create_task(broadcast_redis_to_ws())

    # Initialize Redis connection
    await get_redis()

    logger.info("GPS Tracking Platform started successfully")
    yield

    # Shutdown
    logger.info("Shutting down...")
    await tcp_server.stop()
    await mqtt_client.stop()
    await engine.dispose()


app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_v1_router)
app.include_router(ws_router, prefix="/ws")


@app.get("/health")
async def health_check():
    return {"status": "ok", "version": "0.1.0"}
