"""
FastAPI 主函数
"""
from fastapi import FastAPI
from contextlib import asynccontextmanager
import uvicorn

from robot.agents.main_agent import build_agent
from robot.tools.memory_device import postgres_resources
from robot.tools.session_redis import SessionRedis
from utils.redis_link import RedisManager
from utils.api_utils.db_models import init_db
from utils.db_link import PostgresServer
from utils.logger_manager import LoggerManager

from src.routes.agent_interactive import router as agent_interactive_router
from src.routes.session_management import router as session_management_router
from src.routes.memory_management import router as memory_management_router


logger = LoggerManager.get_logger(name='fastapi_main')


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI 生命周期管理
    """
    session_redis = None
    db_server = None
    try:
        session_redis = SessionRedis()
        app.state.session_redis = session_redis
        logger.info("FastAPI Session Redis 初始化完成")

        await init_db()
        db_server = PostgresServer()
        app.state.db_server = db_server
        logger.info("FastAPI Postgres 初始化完成")

        async with postgres_resources() as pg:
            app.state.store = pg.store
            app.state.checkpointer = pg.checkpointer

            agent = await build_agent(checkpointer=app.state.checkpointer, store=app.state.store)
            app.state.agent = agent

            logger.info("FastAPI Agent 初始化完成")
            logger.info("服务完成初始化，并启动服务")
            yield
    except Exception as e:
        logger.error(f"FastAPI 生命周期管理错误: {e}")
        raise RuntimeError(f"服务初始化失败: {str(e)}") from e
    finally:
        if session_redis is not None:
            await session_redis.close()
            logger.info("关闭 Session Redis 连接成功")
        if db_server is not None:
            await db_server.close()
            logger.info("关闭 Postgres 数据库连接成功")
        logger.info("关闭服务并完成资源清理")


app = FastAPI(
    title="Robot API",
    description="基于DeepAgents的机器人API",
    lifespan=lifespan,
    version="0.6.0",
)

app.include_router(agent_interactive_router)
app.include_router(session_management_router)
app.include_router(memory_management_router)


@app.get("/")
def read_root():
    return {"message": "我是Dawn机器人根目录!"}


if __name__ == "__main__":
    uvicorn.run(
        "src.fastapi_main:app",
        host="0.0.0.0",
        port=8010,
        reload=True,
        log_level="debug"
    )
    # uvicorn.run(
    #     "src.fastapi_main:app",
    #     host="0.0.0.0",
    #     port=8010,
    #     reload=False,
    #     log_level="info",
    # )

# uv run src/fastapi_main.py
