import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException, Depends, Header
from fastapi.responses import JSONResponse, StreamingResponse

from app.core.config import settings
from app.providers.aifreeforever_provider import AIFreeForeverProvider
from app.services.browser_manager import BrowserManager

# --- Logging configuration ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# --- Global instances ---
browser_manager: BrowserManager
provider: AIFreeForeverProvider

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI application lifecycle manager.
    """
    global browser_manager, provider
    
    logger.info(f"Starting... {settings.APP_NAME} v{settings.APP_VERSION}")
    
    # Initialize the browser manager
    browser_manager = BrowserManager(
        user_data_dir="/app/browser_data",
        target_url=settings.TARGET_URL
    )
    logger.info("Initializing the persistent browser, please wait...")
    await browser_manager.initialize()
    logger.info("Browser ready.")

    # Initialize Provider
    provider = AIFreeForeverProvider(browser_manager)
    
    logger.info(f"Service ready at http://localhost:{settings.NGINX_PORT}.")
    
    yield
    
    # Clean up on shutdown
    logger.info("Shutting down the application and closing the browser...")
    await browser_manager.shutdown()
    logger.info("Browser closed.")

# --- FastAPI application definition ---
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=settings.DESCRIPTION,
    lifespan=lifespan
)

async def verify_api_key(authorization: str = Header(None)):
    """Dependency to verify the API Key"""
    if settings.API_MASTER_KEY and settings.API_MASTER_KEY != "1":
        if not authorization or "bearer" not in authorization.lower():
            raise HTTPException(status_code=401, detail="Requires Bearer Token authentication.")
        token = authorization.split(" ")[-1]
        if token != settings.API_MASTER_KEY:
            raise HTTPException(status_code=403, detail="Invalid API Key.")

# --- API routes ---
@app.post("/v1/chat/completions", dependencies=[Depends(verify_api_key)])
async def chat_completions(request: Request) -> StreamingResponse:
    """Handle a chat completion request"""
    try:
        request_data = await request.json()
        return await provider.chat_completion(request_data)
    except Exception as e:
        logger.error(f"Unhandled chat request error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.get("/v1/models", dependencies=[Depends(verify_api_key)], response_class=JSONResponse)
async def list_models():
    """List available models"""
    return await provider.get_models()

@app.get("/", summary="Root", include_in_schema=False)
def root():
    """Report service status"""
    return {"message": f"Welcome to {settings.APP_NAME} v{settings.APP_VERSION}. Service is running."}
