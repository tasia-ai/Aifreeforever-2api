import asyncio
import logging
import random
import os
import json
import hashlib
from playwright.async_api import async_playwright, Browser, Page, Playwright, BrowserContext, Error, Route

from playwright_stealth import stealth_async

logger = logging.getLogger(__name__)

class BrowserManager:
    """
    Manage a single persistent browser instance.
    v33.0 "Chrome discovery": Search multiple paths for Chrome while retaining the existing stealth and interception logic.
    """
    def __init__(self, user_data_dir: str, target_url: str):
        self.user_data_dir = user_data_dir
        self.main_site_url = "https://aifreeforever.com/"
        self.target_url = target_url
        self.playwright: Playwright = None
        self.context: BrowserContext = None
        self.page: Page = None
        self._lock = asyncio.Lock()
        self.challenge_solved_event = asyncio.Event()
        # Challenge cache - disabled
        self.challenge_cache = {}
        self.cache_file_path = os.path.join(user_data_dir, "vercel_challenge_cache.json")
        # Skip the cache and start each challenge from scratch
        # self._load_challenge_cache()
        # Track successful verification
        self.is_verified = False

    def _load_challenge_cache(self):
        """Load the challenge cache"""
        try:
            if os.path.exists(self.cache_file_path):
                with open(self.cache_file_path, 'r') as f:
                    self.challenge_cache = json.load(f)
                logger.info(f"Loaded {len(self.challenge_cache)} challenge cache entries")
        except Exception as e:
            logger.error(f"Failed to load the challenge cache: {e}")
            self.challenge_cache = {}

    def _save_challenge_cache(self):
        """Save the challenge cache"""
        try:
            with open(self.cache_file_path, 'w') as f:
                json.dump(self.challenge_cache, f)
        except Exception as e:
            logger.error(f"Failed to save the challenge cache: {e}")

    def _get_cache_key(self, request):
        """Generate a cache key"""
        # Build the key from the URL and selected request headers
        key_data = {
            'url': request.url,
            'user_agent': request.headers.get('user-agent', ''),
            'origin': request.headers.get('origin', ''),
        }
        key_str = json.dumps(key_data, sort_keys=True)
        return hashlib.md5(key_str.encode()).hexdigest()

    async def _setup_network_logging(self):
        """
        Monitor challenge requests and let the browser handle them.
        """
        async def handle_route(route: Route):
            request = route.request
            
            # Allow challenge resources to load normally
            if "challenge.v2.min.js" in request.url or "challenge.v2.wasm" in request.url:
                logger.info(f"### Fetching challenge resource [{request.url}] ###")
                await route.continue_()
                return
            
            # Observe challenge requests without blocking them
            if "request-challenge" in request.url and request.method == 'POST':
                logger.info(f"### Observed challenge request [POST {request.url}] ###")
                logger.info(f"Request contains a solution: {'x-vercel-challenge-solution' in request.headers}")
                
                # Allow the request to proceed
                try:
                    # Continue the request normally
                    await route.continue_()
                    
                    # Wait briefly before checking the result
                    await asyncio.sleep(0.5)
                    
                    # Set the success flag if the request contains a solution
                    if 'x-vercel-challenge-solution' in request.headers:
                        logger.info("★★★ Challenge solution detected. Waiting for confirmation. ★★★")
                        # Give the browser time to process the request
                        asyncio.create_task(self._delayed_challenge_success())
                except Exception as e:
                    logger.error(f"Error handling challenge request: {e}")
                    await route.continue_()
                return
            
            # Handle 403 responses containing a challenge token
            if request.url == self.target_url and route.request.method == 'GET':
                try:
                    response = await route.fetch()
                    if response.status == 403 and 'x-vercel-challenge-token' in response.headers:
                        logger.info("### Detected a 403 challenge response, waiting for completion... ###")
                        challenge_token = response.headers.get('x-vercel-challenge-token')
                        logger.info(f"Challenge Token: {challenge_token}")
                        
                        # Return the response
                        await route.fulfill(
                            status=response.status,
                            headers=response.headers,
                            body=await response.body()
                        )
                        return
                except Exception as e:
                    logger.error(f"Error handling a 403 response: {e}")
            
            # Continue other requests normally
            await route.continue_()

        if self.page and not self.page.is_closed():
            await self.page.route("**/*", handle_route)

    async def _delayed_challenge_success(self):
        """Delay the success flag while the browser processes the challenge"""
        await asyncio.sleep(2)  # Wait 2 seconds for browser processing
        if not self.challenge_solved_event.is_set():
            logger.info("★★★ Setting the challenge success flag ★★★")
            self.challenge_solved_event.set()
            self.is_verified = True  # Mark as verified

    async def initialize(self):
        self.playwright = await async_playwright().start()

        # ==================== Locate Chrome ====================
        executable_path = None
        # Check common Chrome installation paths
        chrome_paths = [
            "/usr/bin/google-chrome-stable",
            "/usr/bin/google-chrome",
            "/opt/google/chrome/chrome"
        ]
        for path in chrome_paths:
            if os.path.exists(path):
                executable_path = path
                logger.info(f"Found system Google Chrome. Launching from: {executable_path}")
                break
        
        if not executable_path:
            logger.warning("Could not find system Chrome in standard locations. Falling back to the Chromium build bundled with Playwright.")
        # =======================================================

        user_agent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36'
        extra_http_headers = {
            'sec-ch-ua': '"Google Chrome";v="141", "Not?A_Brand";v="8", "Chromium";v="141"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"Windows"',
            'accept-language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'cache-control': 'max-age=0',
            'upgrade-insecure-requests': '1',
        }

        self.context = await self.playwright.chromium.launch_persistent_context(
            self.user_data_dir,
            headless=True,
            executable_path=executable_path,
            user_agent=user_agent,
            extra_http_headers=extra_http_headers,
            args=[
                '--no-sandbox', '--disable-setuid-sandbox', '--disable-infobars',
                '--disable-dev-shm-usage', '--disable-blink-features=AutomationControlled',
                '--disable-extensions',  # Disable extensions to prevent interference
                '--disable-plugins',  # Disable plugins
                '--disable-images',  # Disable image loading
                # '--disable-javascript',  # Keep JS enabled for the challenge
            ],
            ignore_https_errors=True,
        )
        
        self.page = self.context.pages[0] if self.context.pages else await self.context.new_page()
        await stealth_async(self.page)
        logger.info("'stealth' patch applied.")
        
        await self._setup_network_logging()
        await self.ensure_session_valid()

    async def ensure_session_valid(self):
        # Return immediately for a verified session
        if self.is_verified:
            logger.info("Session already verified, skipping verification")
            return
            
        try:
            logger.info(f"Opening {self.target_url} to check the session...")
            await self.page.goto(self.target_url, wait_until="domcontentloaded", timeout=30000)
            
            # Check the page state
            page_title = await self.page.title()
            page_content = await self.page.content()
            
            # Check for a valid session in the absence of a 403 or security checkpoint
            if "Security Checkpoint" not in page_title and "403" not in page_content:
                try:
                    await self.page.wait_for_selector('textarea[placeholder="Say something..."]', state="visible", timeout=5000)
                    logger.info("Session valid. No further verification required.")
                    self.is_verified = True
                    return
                except Exception:
                    # The input may still be loading
                    pass
            
            # Start verification on a 403 or security checkpoint
            logger.warning("Session invalid or expired. Starting the \"user simulation\" verification process...")
            await self._perform_verification()
            
        except Exception as e:
            logger.error(f"Error checking the session: {e}")
            logger.warning("Starting the \"user simulation\" verification process...")
            await self._perform_verification()

    async def _perform_verification(self):
        max_retries = 2
        for attempt in range(max_retries):
            try:
                self.challenge_solved_event.clear()
                logger.info(f"--- Starting verification attempt {attempt + 1}/{max_retries} ---")
                
                logger.info(f"Step 1. Visit {self.main_site_url} to warm up the session...")
                await self.page.goto(self.main_site_url, wait_until="domcontentloaded", timeout=30000)
                await asyncio.sleep(random.uniform(2, 4))

                logger.info(f"Step 2. Open the chat page {self.target_url} ...")
                await self.page.goto(self.target_url, wait_until="domcontentloaded", timeout=30000)
                
                # Wait for the page to load
                await asyncio.sleep(5)
                
                page_title = await self.page.title()
                logger.info(f"Target page title: '{page_title}'.")

                if "Security Checkpoint" in page_title or "403" in await self.page.content():
                    logger.info("### Security checkpoint detected. Waiting for the challenge to complete... ###")
                    try:
                        logger.info("Waiting for the challenge success signal (up to 60 seconds)...")
                        await asyncio.wait_for(self.challenge_solved_event.wait(), timeout=60)
                        logger.info("Success signal received. Waiting for automatic navigation...")
                        
                        # Wait for automatic navigation without sending another request
                        logger.info("Waiting for the browser to reload the page...")
                        
                        # Wait for the page title to change
                        try:
                            await self.page.wait_for_function(
                                """() => {
                                    return !document.title.includes('Security Checkpoint') && 
                                           !document.body.innerText.includes('403');
                                }""",
                                timeout=20000  # Wait 20 seconds
                            )
                            logger.info("Automatic navigation detected")
                        except Exception:
                            logger.warning("Timed out waiting for automatic navigation")
                            # Check the current page state
                            page_title = await self.page.title()
                            page_content = await self.page.content()
                            if "Security Checkpoint" not in page_title and "403" not in page_content:
                                logger.info("Navigation succeeded")
                            else:
                                logger.warning("The security checkpoint may still be active")
                                # Try a manual reload as a last resort
                                logger.info("Reloading the page manually...")
                                await self.page.reload(wait_until="domcontentloaded", timeout=30000)
                                await asyncio.sleep(3)
                        
                        # Final check
                        page_title = await self.page.title()
                        page_content = await self.page.content()
                        logger.info(f"Final page title: '{page_title}'")
                        
                        if "Security Checkpoint" not in page_title and "403" not in page_content:
                            logger.info("Verification succeeded")
                            self.is_verified = True  # Mark as verified
                        else:
                            logger.warning("Verification may be incomplete")
                    except asyncio.TimeoutError:
                        logger.error("Timed out waiting for the challenge")
                        raise Exception("Vercel Challenge Timeout")
                else:
                    # Mark the session as verified if no checkpoint appears
                    logger.info("No security checkpoint detected. Session valid")
                    self.is_verified = True
                
                logger.info("Step 3. Wait for the chat input to appear...")
                await self.page.wait_for_selector(
                    'textarea[placeholder="Say something..."]', 
                    state="visible", 
                    timeout=10000
                )
                logger.info(f"--- Verification attempt {attempt + 1} succeeded! ---")
                return

            except Exception as e:
                logger.critical(f"--- Verification attempt {attempt + 1} failed! ---")
                if attempt == max_retries - 1:
                    logger.critical("All verification attempts failed. Exiting.")
                    raise e
                else:
                    logger.info("Retrying in 5 seconds...")
                    await asyncio.sleep(5)

    async def get_page(self) -> Page:
        await self._lock.acquire()
        try:
            if self.page.is_closed(): raise Error("The shared page is closed.")
            await self.page.evaluate("1")
        except Exception as e:
            self._lock.release()
            raise Error(f"Shared page unavailable: {e}")
        return self.page

    def release_page(self, page: Page):
        if self._lock.locked(): self._lock.release()

    async def shutdown(self):
        if self.context: await self.context.close()
        if self.playwright: await self.playwright.stop()
        logger.info("Browser manager stopped.")
