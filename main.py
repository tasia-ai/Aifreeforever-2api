import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException, Depends, Header
from fastapi.responses import JSONResponse, StreamingResponse

from app.core.config import settings
from app.providers.aifreeforever_provider import AIFreeForeverProvider
from app.services.browser_manager import BrowserManager

# --- 日志配置 ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# --- 全局实例 ---
browser_manager: BrowserManager
provider: AIFreeForeverProvider

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI 应用的生命周期管理器。
    """
    global browser_manager, provider
    
    logger.info(f"应用启动中... {settings.APP_NAME} v{settings.APP_VERSION}")
    
    # 初始化浏览器管理器
    browser_manager = BrowserManager(
        user_data_dir="/app/browser_data",
        target_url=settings.TARGET_URL
    )
    logger.info("正在初始化持久化浏览器实例，请稍候...")
    await browser_manager.initialize()
    logger.info("浏览器实例初始化完毕，已准备就绪。")

    # 初始化 Provider
    provider = AIFreeForeverProvider(browser_manager)
    
    logger.info(f"服务已准备就绪，将在 http://localhost:{settings.NGINX_PORT} 上可用")
    
    yield
    
    # 应用关闭时执行清理
    logger.info("应用关闭中，正在关闭浏览器实例...")
    await browser_manager.shutdown()
    logger.info("浏览器实例已关闭。")

# --- FastAPI 应用定义 ---
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=settings.DESCRIPTION,
    lifespan=lifespan
)

async def verify_api_key(authorization: str = Header(None)):
    """依赖项：验证 API Key"""
    if settings.API_MASTER_KEY and settings.API_MASTER_KEY != "1":
        if not authorization or "bearer" not in authorization.lower():
            raise HTTPException(status_code=401, detail="需要 Bearer Token 认证。")
        token = authorization.split(" ")[-1]
        if token != settings.API_MASTER_KEY:
            raise HTTPException(status_code=403, detail="无效的 API Key。")

# --- API 路由 ---
@app.post("/v1/chat/completions", dependencies=[Depends(verify_api_key)])
async def chat_completions(request: Request) -> StreamingResponse:
    """处理聊天补全请求"""
    try:
        request_data = await request.json()
        return await provider.chat_completion(request_data)
    except Exception as e:
        logger.error(f"处理聊天请求时发生顶层错误: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"内部服务器错误: {str(e)}")

@app.get("/v1/models", dependencies=[Depends(verify_api_key)], response_class=JSONResponse)
async def list_models():
    """获取可用模型列表"""
    return await provider.get_models()

@app.get("/", summary="根路径", include_in_schema=False)
def root():
    """根路径，提供服务状态信息"""
    return {"message": f"欢迎来到 {settings.APP_NAME} v{settings.APP_VERSION}. 服务运行正常。"}
