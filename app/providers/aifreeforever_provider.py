import json
import time
import logging
import uuid
import random
import string
import asyncio
from typing import Dict, Any, AsyncGenerator

from fastapi.responses import StreamingResponse, JSONResponse

from app.core.config import settings
from app.providers.base_provider import BaseProvider
from app.services.browser_manager import BrowserManager
from app.utils.sse_utils import create_sse_data, create_chat_completion_chunk, DONE_CHUNK

logger = logging.getLogger(__name__)

def generate_random_id(length=16):
    """Generate a random alphanumeric ID of the specified length."""
    characters = string.ascii_letters + string.digits
    return ''.join(random.choice(characters) for _ in range(length))

class AIFreeForeverProvider(BaseProvider):
    """
    v12.2 "Scalpel" implementation (syntax fix):
    - Keep the Playwright context persistent.
    - Parse the SSE stream to extract chat content.
    - Improve the JavaScript stream parser.
    - [Key change] Fix the syntax of the JavaScript passed to page.evaluate.
    """
    def __init__(self, browser_manager: BrowserManager):
        self.browser_manager = browser_manager
        self.base_url = "https://chat.aifreeforever.com"
        self.completions_url = f"{self.base_url}/api/chat"
        self.models_url = f"{self.base_url}/api/models"
        self.models_cache = None
        self.models_last_updated = 0
        logger.info("AIFreeForeverProvider (Playwright-Persistent) v12.2 initialized successfully.")

    async def chat_completion(self, request_data: Dict[str, Any]) -> StreamingResponse:
        
        async def stream_generator() -> AsyncGenerator[bytes, None]:
            request_id = f"chatcmpl-{generate_random_id(24)}"
            model_id = request_data.get("model", settings.DEFAULT_MODEL)
            page = None
            
            data_queue = asyncio.Queue()

            try:
                page = await self.browser_manager.get_page()

                async def on_stream_chunk(chunk: str):
                    await data_queue.put(chunk)

                async def on_stream_end():
                    await data_queue.put(None)

                await page.expose_function("onStreamChunk", on_stream_chunk)
                await page.expose_function("onStreamEnd", on_stream_end)
                
                payload = self._prepare_payload(request_data)
                js_code = self._get_fetch_script(self.completions_url, payload)

                # Run JS asynchronously without blocking
                js_task = asyncio.create_task(page.evaluate(js_code))
                js_task.add_done_callback(
                    lambda t: logger.error("JS evaluation task failed!", exc_info=t.exception()) if t.exception() else None
                )

                # Read and parse queued data
                while True:
                    chunk_str = await data_queue.get()
                    if chunk_str is None:
                        break
                    
                    try:
                        data = json.loads(chunk_str)
                        if data.get("type") == "text-delta":
                            delta_content = data.get("delta")
                            if delta_content is not None:
                                chunk = create_chat_completion_chunk(request_id, model_id, delta_content)
                                yield create_sse_data(chunk)
                    except json.JSONDecodeError:
                        logger.warning(f"Cannot parse a chunk from the JS stream: {chunk_str}")
                        continue
                
                final_chunk = create_chat_completion_chunk(request_id, model_id, "", "stop")
                yield create_sse_data(final_chunk)
                yield DONE_CHUNK

            except Exception as e:
                logger.error(f"Error processing the stream: {e}", exc_info=True)
                error_message = f"Internal server error: {str(e)}"
                error_chunk = create_chat_completion_chunk(request_id, model_id, error_message, "stop")
                yield create_sse_data(error_chunk)
                yield DONE_CHUNK
            finally:
                if page:
                    try:
                        # Use lambdas to replace exposed functions with no-ops
                        await page.expose_function("onStreamChunk", lambda _: None)
                        await page.expose_function("onStreamEnd", lambda: None)
                    except Exception as e:
                        logger.warning(f"Failed to remove exposed functions: {e}")
                    self.browser_manager.release_page(page)

        return StreamingResponse(stream_generator(), media_type="text/event-stream")

    def _get_fetch_script(self, url: str, payload: Dict) -> str:
        """
        [Key change] Generate browser code for a streaming fetch request in JavaScript.
        Remove the redundant trailing () to fix the "Unexpected token '('" syntax error.
        """
        return f"""
        async () => {{
            try {{
                const response = await fetch('{url}', {{
                    method: 'POST',
                    headers: {{
                        'Content-Type': 'application/json',
                        'Accept': '*/*'
                    }},
                    body: JSON.stringify({json.dumps(payload)})
                }});

                if (!response.ok) {{
                    console.error(`Fetch failed with status: ${{response.status}}`);
                    const errorBody = await response.text();
                    console.error(`Error body: ${{errorBody}}`);
                    await onStreamEnd();
                    return;
                }}

                const reader = response.body.getReader();
                const decoder = new TextDecoder();
                let buffer = '';

                while (true) {{
                    const {{ done, value }} = await reader.read();
                    
                    if (done) {{
                        if (buffer && buffer.startsWith('data:')) {{
                            const data = buffer.substring(6).trim();
                            if (data && data !== '[DONE]') {{
                                await onStreamChunk(data);
                            }}
                        }}
                        break;
                    }}

                    buffer += decoder.decode(value, {{ stream: true }});

                    let newlineIndex;
                    while ((newlineIndex = buffer.indexOf('\\n')) >= 0) {{
                        const line = buffer.substring(0, newlineIndex);
                        buffer = buffer.substring(newlineIndex + 1);

                        if (line.trim() === '') {{
                            continue;
                        }}

                        if (line.startsWith('data:')) {{
                            const data = line.substring(6).trim();
                            if (data && data !== '[DONE]') {{
                                await onStreamChunk(data);
                            }}
                        }}
                    }}
                }}
            }} catch (e) {{
                console.error('Error during fetch stream:', e);
            }} finally {{
                await onStreamEnd();
            }}
        }}
        """

    def _prepare_payload(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        openai_messages = request_data.get("messages", [])
        
        formatted_messages = []
        for msg in openai_messages:
            formatted_messages.append({
                "parts": [{"type": "text", "text": msg.get("content")}],
                "id": generate_random_id(),
                "role": msg.get("role")
            })

        return {
            "modelId": request_data.get("model", settings.DEFAULT_MODEL),
            "id": generate_random_id(),
            "messages": formatted_messages,
            "trigger": "submit-message"
        }

    async def get_models(self) -> JSONResponse:
        if self.models_cache and (time.time() - self.models_last_updated < 3600):
            return JSONResponse(content=self.models_cache)

        page = None
        try:
            page = await self.browser_manager.get_page()
            
            response_json = await page.evaluate(f"""
                async () => {{
                    const response = await fetch('{self.models_url}');
                    return await response.json();
                }}()
            """)

            formatted_data = {
                "object": "list",
                "data": [
                    {
                        "id": model.get("id"),
                        "object": "model",
                        "created": int(time.time()),
                        "owned_by": model.get("specification", {}).get("provider", "unknown")
                    }
                    for model in response_json.get("models", [])
                ]
            }
            self.models_cache = formatted_data
            self.models_last_updated = time.time()
            return JSONResponse(content=formatted_data)
        except Exception as e:
            logger.error(f"Cannot retrieve models, falling back to defaults: {e}")
            default_models = {
                "object": "list",
                "data": [
                    {"id": name, "object": "model", "created": int(time.time()), "owned_by": "lzA6-fallback"}
                    for name in settings.KNOWN_MODELS
                ]
            }
            if not self.models_cache:
                self.models_cache = default_models
            return JSONResponse(content=self.models_cache)
        finally:
            if page:
                self.browser_manager.release_page(page)
