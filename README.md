# Sunrise Library Assistant

A small **agentic AI** web app. Students ask questions in plain English, such as *"Is there a room for 8 people on Thursday?"* or *"I have 3 books that are 10 days late, how much do I owe?"*. An LLM agent (Google Gemini, orchestrated with Haystack) decides which tool to call, runs it on real library data, and answers using only the tool results.

The app is packaged as two Docker containers (Streamlit frontend + FastAPI backend) and published on Docker Hub, so it starts with one command and needs no local Python setup.

![Library Assistant screenshot](docs/screenshot.png)

---

## Architecture

```mermaid
flowchart TD
    U([User in browser]) -->|"http://localhost:8501"| FE
    subgraph frontend ["frontend container · port 8501"]
        FE[Streamlit chat page<br/>app.py]
    end
    FE -->|"POST /ask {text}"| API
    subgraph backend ["backend container · port 8000"]
        API[FastAPI<br/>api.py] --> AG[Haystack Agent<br/>agent.py]
        AG -->|"tool call"| T1[find_free_room]
        AG -->|"tool call"| T2[calculate_late_fee]
        T1 --> CSV[(rooms.csv)]
    end
    AG <-->|"prompt + tool schemas / tool calls + answer"| LLM[Google Gemini API<br/>3 models with fallback]
    API -->|"{answer, tools_used}"| FE
```

<details>
<summary>Plain-text version</summary>

```
 Browser ──► Streamlit page (frontend, :8501)
                 │  POST http://backend:8000/ask  {"text": "..."}
                 ▼
             FastAPI (backend, :8000)
                 │
                 ▼
             Haystack Agent ◄──► Gemini (decides which tool to call)
               │          │
               ▼          ▼
     find_free_room   calculate_late_fee
       (rooms.csv)     (RM0.50/book/day)
```
</details>

**How a question flows**

1. The user types a question on the Streamlit page.
2. Streamlit sends it to the FastAPI endpoint `POST /ask`.
3. The Haystack `Agent` sends the question plus the tool descriptions to Gemini.
4. Gemini replies with a **tool call** (for example `find_free_room(day="Thursday", people=8)`). The agent runs the Python function and sends the result back to Gemini.
5. Steps 3 and 4 repeat until Gemini writes a final answer (the agent stops after at most 10 steps).
6. FastAPI returns `{"answer": ..., "tools_used": [...]}` and Streamlit shows the answer.

## Tools

| Tool | Input | What it does |
|---|---|---|
| `find_free_room` | `day`, `people` | Filters `rooms.csv` for rooms free on that day with enough capacity |
| `calculate_late_fee` | `books`, `days_late` | RM0.50 per book per day, and warns when the fee is over RM20 (borrowing is blocked) |

The system prompt tells the agent to answer **only from tool results**. Any other question gets *"I can only help with rooms and late fees."* instead of a made-up answer.

**Example conversation** (real output, shown in the screenshot above):

| Question | Tools the agent called | Answer |
|---|---|---|
| Is there a room for 8 people on Thursday? | `find_free_room` | L3-04 (fits 8) is free 09:00-11:00 |
| I returned 4 books 12 days late, and I also need a room for 6 people on Wednesday. | `calculate_late_fee` + `find_free_room` | Late fee RM24.00 (over RM20, so borrowing is blocked). L3-02 is free 10:00-12:00 and L3-03 is free 16:00-18:00 |
| I have 3 books 10 days late and my friend has 5 books 9 days late. Who is blocked from borrowing? | `calculate_late_fee` twice | The friend is blocked (RM22.50). Yours is RM15.00 |

The last two questions show the agent planning: it splits one message into several tool calls and then combines the results.

---|---|---|
| Is there a room for 8 people on Thursday? | `find_free_room("Thursday", 8)` | L3-04 (fits 8) is free 09:00-11:00 |
| 3 books, 10 days late? | `calculate_late_fee(3, 10)` | Late fee: RM15.00. |
| 5 books, 10 days late? | `calculate_late_fee(5, 10)` | Late fee: RM25.00. More than RM20, so the student cannot borrow new books until it is paid. |

---

## Run it

All options need a free **Gemini API key** from [Google AI Studio](https://aistudio.google.com/apikey).

### Option 1: From Docker Hub (fastest, no source code needed)

Requires [Docker Desktop](https://www.docker.com/products/docker-desktop).

1. Make an empty folder and save [`compose.hub.yaml`](compose.hub.yaml) in it as `compose.yaml`.
2. In the same folder, create a file named `.env`:
   ```
   GOOGLE_API_KEY=your-gemini-api-key-here
   ```
3. Start it:
   ```bash
   docker compose pull
   docker compose up -d
   ```
4. Open **http://localhost:8501**. API docs are at **http://localhost:8000/docs**.
5. Stop it with `docker compose down`.

Images: [`fayz0924/library-api`](https://hub.docker.com/r/fayz0924/library-api) and [`fayz0924/library-page`](https://hub.docker.com/r/fayz0924/library-page)

### Option 2: Build from source with Docker Compose

```bash
git clone <this-repo-url>
cd library_app
cp backend/.env.example backend/.env    # then put your key in backend/.env
docker compose up -d --build
```

Open http://localhost:8501. If you edit `rooms.csv` or the code, run `docker compose up -d --build` again. Only the changed layers are rebuilt.

### Option 3: Without Docker (Python 3.12)

```bash
# Terminal 1: backend
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export GOOGLE_API_KEY=your-gemini-api-key-here
uvicorn api:app --port 8000      # run from backend/ so rooms.csv is found

# Terminal 2: frontend
cd frontend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py             # defaults to http://127.0.0.1:8000/ask
```

---

## API

| Method | Path | Body | Response |
|---|---|---|---|
| GET | `/health` | none | `{"status": "ok"}` |
| POST | `/ask` | `{"text": "Is there a room for 8 people on Thursday?"}` | `{"answer": "...", "tools_used": ["find_free_room"]}` |

```bash
curl -X POST http://localhost:8000/ask \
     -H "Content-Type: application/json" \
     -d '{"text": "Is there a room for 8 people on Thursday?"}'
```

Interactive docs (Swagger UI): http://localhost:8000/docs

---

## Project structure

```
library_app/
├── backend/
│   ├── agent.py            # tools + Haystack Agent + Gemini fallback chain
│   ├── api.py              # FastAPI app: /health, /ask
│   ├── rooms.csv           # discussion room availability
│   ├── requirements.txt
│   ├── .env.example        # template for GOOGLE_API_KEY
│   ├── .dockerignore       # keeps .env out of the image
│   └── Dockerfile
├── frontend/
│   ├── app.py              # Streamlit chat page (reads API_URL env var)
│   ├── requirements.txt
│   └── Dockerfile
├── compose.yaml            # build both images locally
└── compose.hub.yaml        # run the published images from Docker Hub
```

## Design decisions

- **The API key is never leaked into an image.** `.dockerignore` excludes `.env`, and the key is injected at run time (`env_file` / `${GOOGLE_API_KEY}`). That makes the public Docker Hub images safe to share.
- **Model fallback.** `FallbackChatGenerator` tries three Gemini models in order, so the app keeps working when one model is busy or out of free quota.
- **Grounded answers.** The agent may only answer from tool output, which prevents hallucinated room numbers or fees.
- **Service discovery.** Inside Compose, the frontend reaches the backend at `http://backend:8000` (the service name), because `127.0.0.1` inside a container is the container itself. `API_URL` is configurable, so the same frontend code works with and without Docker.
- **Layer caching.** Each Dockerfile copies `requirements.txt` and installs packages before copying the code, so a code or data change rebuilds in seconds.

## Tech stack

Python 3.12 · Haystack 3 (Agent, tools) · Google Gemini · FastAPI + Uvicorn · Streamlit · pandas · Docker + Docker Compose · Docker Hub

---

Built for SWE402 Data Mining at Xiamen University Malaysia (Tutorials 12 and 13).
