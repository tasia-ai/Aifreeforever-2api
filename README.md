# Aifreeforever-2api v3.0 · Prometheus Edition

A Python proxy that accepts OpenAI-style chat requests and sends the conversation to `chat.aifreeforever.com` through a persistent browser session.

> **Unsafe for public deployment with the supplied settings.** The checked-in key disables authentication. Docker publishes an HTTP port on all interfaces. Browser certificate checks and sandboxing are disabled. Keep confidential data out of this proxy, even when running locally.

[Setup](#local-evaluation) · [API](#api) · [Development](#development) · [Upstream project](https://github.com/lzA6/Aifreeforever-2api)

## Why Prometheus?

“I saw the light, followed it, and became it.” The original authors chose Prometheus, the bringer of fire, to express their hope that AI tools could be as widely available as sunlight. They wanted individual developers and small teams to have a low-cost way to experiment with conversational models, share their work openly and build on one another’s ideas.

## Security and privacy review

| Finding | What to do before deployment |
| --- | --- |
| [Authentication](main.py#L57-L64) is skipped when the key is missing, empty or `1`. Both environment files supply `1`. | Require a strong unique key and reject startup when it is missing or a placeholder. |
| [Compose](docker-compose.yml) publishes port 8088 by default. [Nginx](nginx.conf) has no TLS or rate limits. | Bind to loopback, restrict access and configure HTTPS and request limits before allowing remote clients. |
| [Chrome](app/services/browser_manager.py#L166-L180) runs with sandbox flags disabled and accepts invalid HTTPS certificates. | Restore certificate checks and browser sandboxing. Use an isolated environment with no access to sensitive services. |
| The [provider](app/providers/aifreeforever_provider.py) sends message contents and roles to a third party. All requests share a page and a profile stored in `browser_data/`. | Use synthetic inputs only. Isolate profiles by user and protect stored cookies. |
| The browser logs challenge tokens. The provider can log malformed stream data and return exception details. | Redact logs, restrict their retention and send generic errors to clients. |
| The [Dockerfile](Dockerfile) copies the build context. The live repository tracks `.env` and lacks a Docker ignore file. Several dependencies are unpinned. | Keep secrets and browser data out of Git and image builds. Supply secrets at runtime. Review, update and lock dependencies. |

The browser uses stealth settings and monitors website security challenges. Check the upstream service’s terms and permissions before use. This source review does not establish what the remote service retains or verify the safety of third-party packages and images.

## Local evaluation

The original guide recommends Docker with Compose, at least 2 GB of free RAM and a stable connection. The image installs Google Chrome from an amd64 repository. Use a disposable, isolated test environment. These steps reduce exposure but leave the browser risks above unresolved.

1. Clone the repository and prepare a local configuration. The following commands replace the sample configuration in a fresh clone.

   ```bash
   git clone https://github.com/tasia-ai/Aifreeforever-2api.git
   cd Aifreeforever-2api
   umask 077
   printf '%s\n' '.env' 'browser_data/' '.git/' > .dockerignore
   printf '%s\n' '.env' 'browser_data/' >> .gitignore
   git rm --cached .env
   cp .env.example .env
   chmod 600 .env
   ```

2. Generate a random key with `openssl rand -hex 32`. Replace the value of `API_MASTER_KEY` in `.env` with that key. Keep it private. Set `NGINX_PORT` if you need a port other than 8088. The current implementation ignores `BROWSER_INSTANCES`.

3. In `docker-compose.yml`, replace the published port entry with the following mapping.

   ```yaml
   ports:
     - "127.0.0.1:${NGINX_PORT:-8088}:80"
   ```

4. Start the containers and check the root endpoint.

   ```bash
   docker compose up -d --build
   curl http://127.0.0.1:8088/
   ```

The root endpoint reports application status. It does not test a live chat. There is no dedicated `/health` route.

## API

Set the client base URL to `http://127.0.0.1:8088/v1`. Use the same key as in your local configuration. With authentication enabled, both versioned routes expect an `Authorization: Bearer <key>` header.

| Method | Path | Result |
| --- | --- | --- |
| GET | `/` | Public status message |
| GET | `/v1/models` | Model list, cached for up to an hour with a static fallback |
| POST | `/v1/chat/completions` | Server-sent events (SSE), even if the request omits `stream` |

For a local test in Bash, enter your API key when prompted.

```bash
read -rs -p 'Local API key: ' API_MASTER_KEY
echo
curl -N http://127.0.0.1:8088/v1/chat/completions \
  -H "Authorization: Bearer $API_MASTER_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"model":"openai/gpt-5-nano","messages":[{"role":"user","content":"Hello!"}],"stream":true}'
unset API_MASTER_KEY
```

Example event and end marker

```text
data: {"id":"chatcmpl-123","object":"chat.completion.chunk","created":1677652288,"model":"openai/gpt-5-nano","choices":[{"index":0,"delta":{"content":"Hello!"},"finish_reason":null,"logprobs":null}]}

data: [DONE]
```

## How it works

```mermaid
sequenceDiagram
    participant C as Client
    participant N as Nginx
    participant F as FastAPI
    participant B as Playwright
    participant S as Chat site
    C->>N: Chat request
    N->>F: Forward request
    F->>B: Acquire shared page and map messages
    B->>S: Send conversation
    S-->>B: Stream events
    B-->>F: Deliver text changes
    F-->>N: Format SSE chunks
    N-->>C: Stream chunks and end marker
```

FastAPI and Uvicorn serve requests. Pydantic Settings and python-dotenv load configuration. Playwright controls Chrome or falls back to Chromium. The provider uses JavaScript callbacks and an asynchronous Python queue to forward text as it arrives. Nginx disables proxy buffering. One lock serializes access to the shared page.

### Performance

The upstream README reported under 3 seconds to first response, under 100 ms between tokens, five or more concurrent sessions, over 95% uptime and about 500 MB per browser. These figures are unverified. A shared page limits concurrency. The original optimization plans included browser pooling, session reuse, caching, compression, resource cleanup, retries and health checks.

## Development

Use a virtual environment and a writable, isolated `/app/browser_data` directory. Configure the key before starting the server.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

| File | Responsibility |
| --- | --- |
| [main.py](main.py) | Application startup, authentication and routes |
| [config.py](app/core/config.py) | Settings, defaults and fallback model names |
| [base_provider.py](app/providers/base_provider.py) | Abstract provider interface |
| [aifreeforever_provider.py](app/providers/aifreeforever_provider.py) | Request mapping, streaming and model discovery |
| [browser_manager.py](app/services/browser_manager.py) | Browser startup, persistent session, locking and shutdown |
| [sse_utils.py](app/utils/sse_utils.py) | UTF-8 event encoding and completion chunks |
| [Project-source.txt](Project-source.txt) | Translated historical source snapshot. Its sample settings and file list may differ from the live files. |

To add a provider, extend `BaseProvider`, implement `chat_completion` and `get_models`, then connect it in the application lifespan handler. Check the call signature in `main.py` because the abstract class specifies an extra request parameter.

### Troubleshooting

- **Browser startup fails** — Check available memory, browser installation and write access to the profile directory.
- **Session verification fails** — Check connectivity and whether the website permits automated access.
- **Streaming stalls** — Inspect client timeouts and server load. A stalled queue can hold the shared page lock. Repeated requests may also encounter duplicate browser callback registrations.
- **Diagnostics** — Use `docker compose logs -f` locally. Redact sensitive values before sharing any output.

### Upstream roadmap

- **3.0** includes browser automation, OpenAI-style streaming and Docker deployment.
- **3.1** proposed multiple browser instances, isolated sessions, monitoring and advanced configuration.
- **3.2** proposed clustering, automatic failover, plugins and additional providers.

### Contributing

Fork the project, create a feature branch, commit and push your changes, then open a pull request. Follow PEP 8, format with Black, add type hints and test your changes.

## License and acknowledgments

See the [Apache 2.0 license](LICENSE). The upstream README also asks users to observe the website’s terms, restrict use to learning and research, and avoid commercial use and abuse.

Thanks to the Playwright and FastAPI teams and everyone who contributed code, tests and feedback. If this project helped you, consider giving it a star.

“We stand on the shoulders of giants to see farther and to let those who follow stand on ours.”

[Repository](https://github.com/tasia-ai/Aifreeforever-2api) · [Issues](https://github.com/tasia-ai/Aifreeforever-2api/issues) · [Upstream discussions](https://github.com/lzA6/Aifreeforever-2api/discussions)
