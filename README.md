# Travel Planner with Agno Workflows and Langfuse Observability

A single-page Streamlit travel planner powered by a multi-agent Agno workflow. Three
researchers gather current destination, stay, and activity information in parallel; a
planner writes a practical itinerary; a manager reviews it; and the approved plan comes
back with a review summary and optional refinement.

## Features

- **Single-page Streamlit flow** — describe a trip, watch a live progress timeline, then
  read, download, or refine the plan.
- **Parallel research team** — destination, accommodation, and activity agents run at
  the same time with Agno `TavilyTools`.
- **Manager review loop** — the critic returns structured feedback; the planner gets at
  most one revision before the latest draft is finalized.
- **GPT-6 Luna** — one model, four reasoning-effort levels, no temperature.
- **Langfuse observability** — a root run span plus Agno agent, tool, and model spans
  through OpenInference/OpenTelemetry.
- **Session-only history** — the last 10 plans stay available until the tab closes.
- **Markdown and PDF export** — download the plan with its brief, effort, review
  status, and trace ID as a `.md` file or a formatted A4 PDF. PDF rendering uses
  bundled DejaVu fonts, so no system packages are required.
- **Excel planning workbook** — build an editable `.xlsx` on demand with itinerary,
  budget, bookings, stay comparison, transport, checklist, and sources. Building it
  uses one extra model call and follows the plan text, so a refinement invalidates it.
- **Graceful degradation** — missing Langfuse credentials disable tracing without
  breaking planning; missing OpenAI/Tavily credentials block the run with a clear message.

## Model

| Model      | Provider | Model ID     | Effort levels           | Default |
| ---------- | -------- | ------------ | ----------------------- | ------- |
| GPT-6 Luna | OpenAI   | `gpt-6-luna` | None, Low, Medium, High | Low     |

The app uses the OpenAI **Responses API**, sends `reasoning_effort` and
`max_output_tokens`, and never sends `temperature` or `max_tokens`. The Responses API is
required because chat completions rejects tool calls with a non-none reasoning effort for
`gpt-6-luna`. Higher effort is slower and costs more.

## Workflow

```mermaid
graph TD
    Start([Trip brief]) --> Seed[Seed per-run state]
    Seed --> Research[Parallel research team]
    Research --> Destination[Destination researcher]
    Research --> Stays[Stay finder]
    Research --> Activities[Activities researcher]
    Destination --> Sync[Synthesize research]
    Stays --> Sync
    Activities --> Sync
    Sync --> Draft[Draft itinerary]
    Draft --> Review[Manager review]
    Review --> Decision{Approved?}
    Decision -->|No, up to 2 drafts| Draft
    Decision -->|Yes| Final[Finalize latest draft]
    Final --> End([Plan, review, trace])
```

Each research result is written to the workflow run's session state, so the planner gets
all three outputs even though `Parallel` only forwards the last one. The review loop
uses the structured `CritiqueResult` and stops when `is_approved` is true or after two
drafts. Finalization is a function step, not another LLM call, so the approved text is
preserved.

## Project Structure

```text
streamlit_app.py                 # composition root
travelplanner/
  config.py                      # paths, constants, env/secrets lookup
  logging_config.py              # console + best-effort file logging
  models.py                      # GPT-6 Luna and effort validation
  schemas.py                     # research, critique, and final-plan models
  prompts.py                     # agent instructions and prompt builders
  agents.py                      # research, planner, critic, refiner factories
  workflow.py                    # Parallel + Loop workflow and per-run state
  runner.py                      # streaming events, progress, refinement
  tracing.py                     # Langfuse + OpenInference initialization
  runtime.py                     # Streamlit-cached resources
  session.py                     # plan records and session history
  ui.py                          # badges, progress, and formatting helpers
  export.py                      # Markdown to PDF rendering (fpdf2)
  excel_export.py                # workbook orchestration and source URL extraction
  excel_sheets.py                # start, overview, itinerary, and budget sheets
  excel_tracking.py              # bookings, stays, transport, checklist, and sources
  excel_theme.py                 # shared workbook styling and cell helpers
  views/
    sidebar.py                   # effort, history, About
    brief.py                     # trip brief and inline run
    plan.py                      # plan, review, refine, download
tests/                           # offline unit and AppTest smoke tests
.streamlit/config.toml           # native Teal & Parchment theme
```

## Setup

### 1. Requirements

- Python **3.14.3** (the project uses the interpreter already available at
  `C:\Python314` on this machine).
- [uv](https://docs.astral.sh/uv/).

### 2. Install

```powershell
uv sync --python C:\Python314\python.exe
```

On macOS/Linux, `uv sync` is enough. Do not install another Python version and do not
install Rust; the current lockfile resolves prebuilt wheels for Python 3.14.

### 3. Configure credentials

Copy `.env.example` to `.env` and fill in the values:

```env
OPENAI_API_KEY=sk-proj-...
TAVILY_API_KEY=tvly-...
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_BASE_URL=https://cloud.langfuse.com
```

- **OpenAI** — required for GPT-6 Luna.
- **Tavily** — required for the research agents.
- **Langfuse** — optional. If the public/secret keys are missing or invalid, the app
  runs with tracing disabled.

### 4. Run

```powershell
uv run streamlit run streamlit_app.py
```

Open `http://localhost:8501`.

## Using the app

1. Describe the trip in the brief card, or pick one of the example prompts.
2. Choose the reasoning effort in the sidebar.
3. Click **Build my plan** and watch the research, drafting, and review steps update.
4. Review the plan, the manager's feedback, and the research notes.
5. Download the plan as Markdown or PDF. Click **Build Excel workbook** for an
   editable planning workbook; building it uses one extra model call. A refinement
   invalidates the workbook, so build it again if you need the updated version.
6. Ask for a revision in the **What should change?** form.
7. Use **Recent plans** in the sidebar to reopen a plan from this browser session.

A refinement replaces the plan text and marks it **Refined — not re-reviewed** because
the critic did not see the edited version; the stale approval, critique, and trace ID are
cleared. Plans are session-only. Closing the tab clears them; there is no database or
login.

## Observability

When Langfuse is configured, the runner opens a root `Travel planning` observation and
propagates the trace name, browser session ID, user label, effort tag, and workflow
metadata. Agno agent and model calls are instrumented with OpenInference. The trace ID is
shown above the plan and included in the Markdown export.

To disable tracing for offline demos or tests:

```powershell
$env:TRAVELPLANNER_DISABLE_TRACING="1"
uv run streamlit run streamlit_app.py
```

## Testing and linting

```powershell
uv run pytest -q
uv run ruff check .
```

The test suite covers model/effort validation, prompt contents, workflow state and
approval parsing, retry-safe draft counting, empty-draft rejection, partial research,
session history, tracing fallbacks, user-safe provider errors, UI formatting, PDF export
headings, bullet and table layout, Unicode text, page numbering, long-URL wrapping,
per-plan PDF caching, Excel workbook sheets, budget formulas, status validation, empty
fallbacks, workbook caching and invalidation, log-noise filtering, a real Agno
`Workflow` integration test with fake agents, and Streamlit `AppTest` checks for missing
keys, failed-run retry, the idle view, the plan view (including Markdown, PDF, and Excel
actions), workbook build failure, and refine failure.

## Troubleshooting

### `uv add -r requirements.txt` fails with “can't find Rust compiler”

The old `uv.lock` was generated under Python 3.12 and pinned `tiktoken 0.7.0`, which has
no Python 3.14 wheel. uv fell back to a source build and needed Rust. This repository now
uses a fresh lockfile:

```powershell
Remove-Item .\uv.lock -Force
uv sync --python C:\Python314\python.exe
```

`uv sync` is the primary workflow; `requirements.txt` is kept aligned for deployment
compatibility.

### “OPENAI_API_KEY is not configured” or “TAVILY_API_KEY is not configured”

Add the missing value to `.env` (or Streamlit secrets in a deployed app) and restart the
app. The planner blocks before making a provider call.

### “Langfuse tracing is off”

The app works without tracing. Add `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY`, or
unset `TRAVELPLANNER_DISABLE_TRACING`.

### “Received no response from server” / “Code: 1ST” on Community Cloud

This is Streamlit Cloud's own control-plane error: `1ST` means a Cloud API request
received no response. The planner itself is usually fine — check the Langfuse trace to
confirm the run completed. Reboot the app from **Manage app** → **Reboot**. If the error
returns, check [streamlitstatus.com](https://streamlitstatus.com) and report it to
Streamlit support.

### The plan is taking a while

A full run makes three research calls plus drafting and review. Higher effort is slower.
The progress timeline shows the active step; if a research call fails, the planner
continues with partial research and shows a warning.

## Tech Stack

- **Streamlit** — single-page UI and native theming.
- **Agno** — agents, `Parallel`, `Loop`, and workflow orchestration.
- **OpenAI GPT-6 Luna** — planning, research, review, and refinement.
- **Tavily** — live web research.
- **fpdf2 + markdown-it-py** — Markdown to PDF export with bundled DejaVu fonts.
- **openpyxl** — on-demand Excel planning workbook rendering.
- **Langfuse + OpenInference** — tracing and evaluation visibility.
- **Pydantic** — structured research and critique outputs.
