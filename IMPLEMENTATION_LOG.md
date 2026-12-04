# EE Calculator — Implementation Log & Handover Guide

This document records the exact architectural decisions, technical agreements, step-by-step progress, and verification procedures for Phase 1 (Nyquist Plot, backend only). Any future agent or developer can reference this document to understand the codebase structure, how decisions were reached, and how to verify or extend the system.

---

## 1. Project Context & Scope

- **Project:** EE Calculator (Modular monolith backend for electrical engineering calculations).
- **Phase 1 Scope:** 
  - Deliver **Nyquist Plot** (`control.nyquist`) end-to-end.
  - Implement minimum shared foundations: FastAPI skeleton, directory layout, calculator registry, discovery endpoint, response envelope, custom error handling, and shared control engine.
  - Computation is synchronous, executed out-of-process via terminable worker pool (`pebble.ProcessPool`).
  - No frontend work in this phase.
  - Python runtime: **Python 3.12 exclusively** (do not use Python 3.14).

---

## 2. Agreed Architectural & Mathematical Decisions

| Question / Area | Decision / Rule | Rationale / Contract Reference |
|---|---|---|
| **Python Runtime** | Python 3.12 via `uv venv --python 3.12` | Python 3.12 is baseline; 3.14 compatibility deferred until dependencies are validated. |
| **Execution Model** | Out-of-process via `pebble.ProcessPool`, `spawn` context | Architecture §5.2: Computation never runs in web event loop; terminable worker ensures timeout enforcement. |
| **Sync Timeout** | 30 seconds default | Contract §5.7: Terminates worker process on expiry, returns HTTP 504 `CALCULATION_TIMEOUT`. |
| **Response Envelope** | Fixed 6 keys: `status`, `calculator`, `results`, `plots`, `tables`, `warnings` | Contract §3: All 6 fields always present; `tables` and `warnings` are empty arrays if not applicable. |
| **Error Envelope** | Top-level `error: {code, message, fields?}` | Contract §4: Custom handlers strip `body` prefix, keep integer row indices, map Pydantic errors cleanly. |
| **Plot Schema (Q1, Q2)** | `positive_branch` & `negative_branch` as separate objects with `omega`, `real`, `imag` | User approval: Separate branches returned directly for clear frontend rendering. |
| **Frequency Range (Q3)** | Auto-selected by `python-control`, overridable by user (`omega_start`, `omega_end`, `num_points`) | Sensible default without arbitrary clipping; customizable by client. |
| **Poles on jω Axis (Q4)** | Handled by `python-control` indentation; `inf`/`nan` converted to `null`; warning issued | Math convention: Indentation around origin/axis; non-finite numbers sanitized to `null` per Contract §3.5. |
| **Discrete Systems (Q5)** | Supported continuous-time ($s$-domain) and discrete-time ($z$-domain) via `dt` parameter | Unified SISO control engine. |
| **Results & Stability (Q6)** | Return `poles`, `zeros`, `num_open_loop_rhp_poles`, `num_encirclements`, `is_stable`, `gain_margin_db`, `phase_margin_deg`, and frequencies | Comprehensive analytical results for educational value. |
| **System Input Forms (Q7)** | Discriminated union on `type: "tf"` or `type: "ss"` | Clean schema validation for transfer function polynomials or state-space matrices. |

---

## 3. Architecture & File Layout

```text
ee_calc/
├── IMPLEMENTATION_LOG.md                      # This handover & audit log
├── README.md                                  # Setup, run, and test documentation
├── requirements.txt                           # Pinned dependencies
├── .env.example                               # Environment variable template
├── contracts/
│   └── fixtures/
│       └── nyquist_contract_fixture.json      # Committed contract fixture for frontend validation
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                            # FastAPI app, lifespan, middleware, exception handlers
│   │   ├── config.py                          # Application settings (Pydantic BaseSettings)
│   │   ├── logging_config.py                  # Standard human-readable logging
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   └── v1/
│   │   │       ├── __init__.py
│   │   │       ├── router.py                  # API v1 router mounting calculators and discovery
│   │   │       └── discovery.py               # GET /api/v1/calculators endpoint
│   │   ├── registry/
│   │   │   ├── __init__.py
│   │   │   └── calculator_registry.py         # Registry storing calculator metadata and routers
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── errors.py                      # Error codes and custom FastAPI exception handlers
│   │   │   ├── schemas.py                     # Response envelope, warning, and complex number models
│   │   │   ├── control_engine.py              # Shared control logic (TF, SS, poles, zeros)
│   │   │   └── execution/
│   │   │       ├── __init__.py
│   │   │       ├── pools.py                   # Pebble ProcessPool manager with spawn context
│   │   │       └── worker.py                  # Picklable worker entry point
│   │   └── calculators/
│   │       ├── __init__.py
│   │       └── control/
│   │           ├── __init__.py
│   │           └── nyquist/
│   │               ├── __init__.py
│   │               ├── metadata.py            # Metadata definition (ID: control.nyquist, sync)
│   │               ├── schemas.py             # Request, PlotData, and Result schemas
│   │               ├── logic.py               # Pure mathematical computation (runs in worker)
│   │               └── router.py              # POST /api/v1/control/nyquist
│   └── tests/
│       ├── __init__.py
│       ├── conftest.py                        # Test client and fixtures
│       ├── unit/
│       │   ├── test_control_engine.py         # Unit tests for control engine
│       │   └── test_nyquist_logic.py          # Unit tests for Nyquist mathematics
│       ├── reference/
│       │   └── test_nyquist_reference.py      # Textbook reference checks
│       ├── api/
│       │   ├── test_nyquist_api.py            # API endpoint integration tests
│       │   ├── test_discovery_api.py          # Discovery endpoint tests
│       │   └── test_error_handling.py         # 422, 404, 500 error format tests
│       └── contracts/
│           └── test_nyquist_contract.py       # Envelope and fixture compliance tests
```

---

## 4. Implementation Steps & Execution Checklist

### Step 1: Environment & Dependency Setup
- [x] Initialize Python 3.12 virtual environment: `uv venv --python 3.12`
- [x] Create `requirements.txt` with pinned dependencies:
  - `fastapi`, `uvicorn`, `pydantic`, `pydantic-settings`, `pebble`, `numpy`, `scipy`, `control`, `pytest`, `httpx`
- [x] Install dependencies in `.venv` using `uv pip install -r requirements.txt`
- [x] Create `.env.example`

### Step 2: Core Foundation & Shared Plumbing
- [x] `backend/app/config.py`: Settings model (CORS origins, pool size, timeouts).
- [x] `backend/app/logging_config.py`: Standard logging.
- [x] `backend/app/core/schemas.py`: Common models (`ResponseEnvelope`, `WarningItem`, `ComplexNumber`, `PlotWrapper`).
- [x] `backend/app/core/errors.py`: Contract error codes, custom exceptions, and FastAPI exception handlers for `RequestValidationError`, `HTTPException`, and generic 500.
- [x] `backend/app/core/execution/pools.py` & `worker.py`: Terminable `pebble.ProcessPool` setup using `spawn` context.

### Step 3: Calculator Registry & Discovery
- [x] `backend/app/registry/calculator_registry.py`: Registry mechanism enforcing metadata validation at startup.
- [x] `backend/app/api/v1/discovery.py`: Implementation of `GET /api/v1/calculators`.

### Step 4: Shared Control Systems Engine
- [x] `backend/app/core/control_engine.py`:
  - Input parsing for Transfer Function (`tf`) and State Space (`ss`).
  - Conversion of state-space to SISO transfer function.
  - Continuous-time ($s$-domain) and discrete-time ($z$-domain) handling.
  - Pole and zero extraction, stability analysis (RHP pole counts).

### Step 5: Nyquist Calculator Feature Module
- [x] `backend/app/calculators/control/nyquist/metadata.py`: ID `control.nyquist`, category `control`, execution `sync`.
- [x] `backend/app/calculators/control/nyquist/schemas.py`: Request model with discriminated system union, PlotData model with positive and negative branches, Results model with encirclement/margins.
- [x] `backend/app/calculators/control/nyquist/logic.py`: Frequency grid calculation, frequency response evaluation, encirclement counting, margin calculation, imaginary-axis pole detection and warning generation.
- [x] `backend/app/calculators/control/nyquist/router.py`: Worker dispatch, execution timeout handling, and envelope packaging.

### Step 6: FastAPI Application Assembly
- [x] `backend/app/api/v1/router.py`: Aggregates discovery router and registry-registered calculator routers.
- [x] `backend/app/main.py`: Creates FastAPI app, registers exception handlers, manages lifespan (process pool startup/shutdown), and mounts CORS and `/api/v1` routes.

### Step 7: Comprehensive Test Suite
- [x] `backend/tests/conftest.py`: TestClient fixture, pool management.
- [x] `backend/tests/unit/test_control_engine.py`: Unit tests for input parsing, TF/SS conversion.
- [x] `backend/tests/unit/test_nyquist_logic.py`: Unit tests for Nyquist math and NaN/Inf sanitization.
- [x] `backend/tests/reference/test_nyquist_reference.py`: Textbook examples (1st order lag, 3rd order system with known critical gain, integrator at origin, discrete system).
- [x] `backend/tests/api/test_discovery_api.py`: Discovery schema and endpoint check.
- [x] `backend/tests/api/test_nyquist_api.py`: Valid TF and SS requests.
- [x] `backend/tests/api/test_error_handling.py`: Custom error formatting, field path sanitation (no `body` prefix), 404, limit exceeded.
- [x] `backend/tests/contracts/test_nyquist_contract.py`: Envelope check and generation/validation of `contracts/fixtures/nyquist_contract_fixture.json`.

### Step 8: Verification & Documentation
- [x] Run test suite with pytest (20/20 tests passing).
- [x] Verify endpoint using direct HTTP curl request.
- [x] Create `README.md` with full setup, run, and test instructions.

---

## 5. How to Run & Verify

```bash
# 1. Activate Python 3.12 virtual environment
source .venv/bin/activate

# 2. Run all tests
pytest backend/tests -v

# 3. Start development server
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload

# 4. Query Discovery Endpoint
curl -X GET http://127.0.0.1:8000/api/v1/calculators

# 5. Query Nyquist Endpoint
curl -X POST http://127.0.0.1:8000/api/v1/control/nyquist \
  -H "Content-Type: application/json" \
  -d '{
    "system": {
      "type": "tf",
      "numerator": [1],
      "denominator": [1, 2, 1]
    }
  }'
```

---

## 6. Phase 1 Frontend — Architecture & Styling Specifications

### Agreed Decisions
- **Stack:** React + Vite + TypeScript, React Router 6, Axios, Plotly.js (`plotly.js-basic-dist-min`), KaTeX for math rendering.
- **Styling & Theme:**
  - Minimal shadcn/ui-inspired component architecture with Tailwind CSS.
  - Base palette: Strictly neutral (black, grey, white). Light and dark themes via CSS variables.
  - Top-left: Dedicated **Home** button navigation.
  - Top-right: Unified **Theme & Accent selector popup menu** providing Light/Dark/System modes and 6 curated accent colors (Blue, Violet, Emerald, Rose, Amber, Cyan).
  - Accent color applies dynamically to buttons, active navigation, focus rings, selected tabs, and the primary plot line.
  - Calculator cards on the home page smoothly scale up slightly (`scale-[1.02]`) with an accent border highlight on hover.
  - No flash of unstyled theme on initial load (persisted in `localStorage` and set on `document.documentElement` before render).
- **Nyquist Page Layout:**
  - Desktop 2-column layout:
    - Left Column: System input card (TF coefficient list or SS matrix stepper grid with $n=1..6$), Continuous/Discrete ($dt$) toggle, KaTeX live mathematical preview, and Advanced frequency options.
### Frontend Implementation Checklist
- [x] Initialized React + Vite + TypeScript application in `frontend/`.
- [x] Configured Tailwind CSS with neutral tokens and dynamic CSS variables for 6 accent colors.
- [x] Built ThemeContext with Light/Dark/System theme switching and 6 curated accent color presets.
- [x] Implemented pre-paint theme initializer script in `index.html` preventing theme flash.
- [x] Built top bar `Header` with dedicated top-left **Home** button and top-right **Theme & Accent selector popup menu**.
- [x] Built `CatalogPage` and `CalculatorCard` with smooth hover scale (`scale-[1.02]`) and accent border highlight.
- [x] Built `SystemInputForm` supporting continuous and discrete ($dt$) models, TF coefficient rows with add/remove, and SS matrix grid with dimension stepper ($n=1..6$).
- [x] Built `MathView` with KaTeX live mathematical preview for $G(s)$ and $G(z)$.
- [x] Built `AdvancedOptions` with frequency range overrides ($\text{rad/s}$ vs. $\text{Hz}$), density point limits, and calculate/reset actions.
- [x] Built `NyquistPlot` with Plotly.js supporting interactive pan/zoom/reset, equal aspect ratio, solid positive branch, dashed mirror branch, and red critical point marker $(-1 + 0j)$.
- [x] Built `NyquistResultsTable` displaying stability verdict, Nyquist count equation ($Z = P + N$), gain/phase margins, and open-loop poles/zeros.
- [x] Verified full production build (`npm run build` passing with zero errors).
- [x] Verified frontend Vitest suite (7/7 tests passing).
- [x] Verified end-to-end against live running backend.

---

## 7. Phase 2: Calculator 1 — Bode Plot (`control.bode`)

### What Was Built
- **Backend Module:** `backend/app/calculators/control/bode/`
  - `metadata.py`: Registered `id: "control.bode"`, endpoint `"/control/bode"`, `execution: "sync"`.
  - `schemas.py`: `BodeRequest` (taking `SystemInput`, `omega_start`, `omega_end`, `num_points`), `BodePlotData` (`frequency`, `magnitude_db`, `phase_deg`), and `BodeResults` (`gain_margin_db`, `gain_margin_freq`, `phase_margin_deg`, `phase_margin_freq`, `bandwidth_freq`, `is_stable`, `poles`, `zeros`).
  - `logic.py`: Evaluates frequency response via `control.frequency_response`, computes exact margins via `control.margin`, calculates $-3\text{ dB}$ closed-loop bandwidth via numerical interpolation, sanitizes non-finite values to `null`, and generates standard warnings (`INFINITE_GAIN_MARGIN`, `INFINITE_PHASE_MARGIN`, `IMAGINARY_AXIS_POLE`, `OPEN_LOOP_UNSTABLE`, `HIDDEN_MODES_CANCELLED`).
  - `router.py`: Async endpoint mounted at `POST /api/v1/control/bode` running out-of-process in `pebble.ProcessPool`.
- **Shared Core Enhancements:**
  - `backend/app/core/control_engine.py`: Added `detect_ss_hidden_modes()` to detect cancelled unobservable or uncontrollable modes when state-space inputs are converted to transfer functions.
  - Promoted `SystemInputForm` and `MatrixGridInput` to `frontend/src/features/control/components/` while maintaining backward-compatible re-exports in `nyquist/components/`.
  - Created `ComplexNumberView` and `ComplexListWithConverter` in `frontend/src/features/control/components/` supporting Rectangular vs. Polar ($r \angle \theta$) and Degrees vs. Radians converters.
- **Frontend Module:** `frontend/src/features/control/bode/`
  - `BodePlot.tsx`: Plotly component with 2 vertically stacked synchronized subplots (Magnitude $\text{dB}$ vs. $\log_{10} \omega$ and Phase $\text{deg}$ vs. $\log_{10} \omega$), zero/$-180^\circ$ reference lines, and crossover markers ($\omega_{gc}$ and $\omega_{pc}$).
  - `BodeResultsTable.tsx`: Stability verdict banner, 3-card metrics grid (Gain Margin, Phase Margin, $-3\text{ dB}$ Bandwidth), and converter-enabled Open-Loop Poles and Zeros.
  - `useBodeCalculation.ts`: State management hook with client-side $\text{Hz} \to \text{rad/s}$ conversion.
  - `BodePage.tsx`: Complete 2-column page matching Nyquist layout and styling tokens.
  - Router: Mounted `/control/bode` in `frontend/src/app/router.tsx`.
- **Contract & Fixtures:**
  - Generated and validated `contracts/fixtures/bode_contract_fixture.json`.
- **Testing & Verification:**
  - Backend: 32/32 tests passing (`test_bode_logic.py`, `test_bode_reference.py`, `test_bode_api.py`, `test_bode_contract.py`).
  - Frontend: 11/11 tests passing (`bodeRequestBuilder.test.ts`), production build verified (`npm run build` succeeds).
  - UI Polish: Resolved dark mode hoverlabel contrast (dark background `#18181b` with crisp light text `#f4f4f5`), vertical dashed guide lines across both magnitude & phase for $\omega_{gc}$ and $\omega_{pc}$, and parameterized `calculateLabel` in `AdvancedOptions` displaying "Calculate Bode" and "Calculate Nyquist" respectively.

---

## 8. Phase 3: Calculator 2 — Pole-Zero Plot (`control.pole-zero`)

### What Was Built
- **Backend Module:** `backend/app/calculators/control/pole_zero/`
  - `metadata.py`: Registered `id: "control.pole-zero"`, endpoint `"/control/pole-zero"`, `execution: "sync"`.
  - `schemas.py`: `PoleZeroRequest` (taking `SystemInput` with per-calculator limits: max 50 polynomial coefficients and max state-space order $n \le 20$ mapping to `422 LIMIT_EXCEEDED`), `PoleZeroPlotData` (`domain`, `dt`, `poles`, `zeros`), and `PoleZeroResults` (`domain`, `dt`, `stability_status`, `is_stable`, `poles`, `zeros`, `num_poles`, `num_zeros`, `unstable_pole_count`, `boundary_pole_count`).
  - `logic.py`: Extracts poles/zeros (applying `control.minreal` for state-space inputs so cancelled hidden modes are removed and reported via `HIDDEN_MODES_CANCELLED`, while preserving explicit TF cancellations), classifies stability (`stable` / `marginally_stable` / `unstable`, treating repeated boundary poles as `unstable`), computes grouped multiplicities, damping ratios $\zeta$, and natural frequencies $\omega_n$ into `tables[0]`, and emits warnings (`HIDDEN_MODES_CANCELLED`, `OPEN_LOOP_UNSTABLE`, `REPEATED_BOUNDARY_POLE`, `IMAGINARY_AXIS_POLE`, `IMPROPER_TRANSFER_FUNCTION`, `POLE_ZERO_CANCELLATION`, `NO_POLES_OR_ZEROS`).
  - `router.py`: Mounted at `POST /api/v1/control/pole-zero` running out-of-process in `pebble.ProcessPool`.
  - Registered in `backend/app/api/v1/router.py` and `backend/app/core/execution/worker.py`.
- **Shared Frontend UI Updates:**
  - `frontend/src/components/ui/badge.tsx`: Added `"warning"` variant for marginally stable verdicts.
- **Frontend Module:** `frontend/src/features/control/pole_zero/`
  - `PoleZeroPlot.tsx`: Interactive Plotly $s$-plane / $z$-plane map with `×` pole markers, `○` zero markers, equal aspect ratio, stability boundary shading ($j\omega$-axis for continuous, unit circle $|z|=1$ for discrete), and dark-mode `hoverlabel` styling.
  - `PoleZeroResultsTable.tsx`: Stability verdict banner (`Stable` / `Marginally Stable` / `Unstable`), `ComplexListWithConverter` for poles and zeros (Rect/Polar, Deg/Rad), and the summary table with multiplicity, $\zeta$, and $\omega_n$ plus angle unit toggle.
  - `usePoleZeroCalculation.ts` & `PoleZeroPage.tsx`: Reuses `SystemInputForm` in the 2-column workspace, mounted at `/control/pole-zero` in `frontend/src/app/router.tsx`.
- **Contract & Fixtures:**
  - Updated `ee_calculator_api_contract.md` (§13) with `control.bode` and `control.pole-zero` schemas and warning codes.
  - Generated and validated `contracts/fixtures/pole_zero_contract_fixture.json`.
- **Testing & Verification:**
  - Backend: 50/50 tests passing (`test_pole_zero_logic.py`, `test_pole_zero_reference.py`, `test_pole_zero_api.py`, `test_pole_zero_contract.py`).
  - Frontend: 14/14 tests passing (`poleZero.test.ts`), production build verified (`npm run build` succeeds).

---

## 9. Phase 4: Calculator 3 — Routh-Hurwitz Stability (`control.routh-hurwitz`)

### What Was Built
- **Backend Module:** `backend/app/calculators/control/routh_hurwitz/`
  - `metadata.py`: Registered `id: "control.routh-hurwitz"`, endpoint `"/control/routh-hurwitz"`, `execution: "sync"`.
  - `schemas.py`: `RouthHurwitzRequest` (taking `SystemInput` with continuous-only validation rejecting `dt > 0` with `422 VALIDATION_ERROR` at `["system", "dt"]`, optional `characteristic_target: "denominator" | "closed_loop"`, and per-calculator limits: max 30 polynomial coefficients and max state-space order $n \le 15$ returning `422 LIMIT_EXCEEDED`), and `RouthHurwitzResults` (`characteristic_target`, `characteristic_polynomial`, `stability_status`, `is_stable`, `sign_changes`, `rhp_root_count`, `lhp_root_count`, `jw_root_count`, `special_cases`, `first_column`, `auxiliary_polynomials`).
  - `logic.py`: Exact rational-in-$\varepsilon$ ($\varepsilon \to 0^+$) arithmetic for Special Case 1 (zero in first column), auxiliary polynomial derivative substitution for Special Case 2 (row of zeros, including $s=0$ and repeated $j\omega$-axis root detection), state-space minimal realization with `HIDDEN_MODES_CANCELLED` warning, polynomial text/LaTeX formatting, and structured Routh array table (`tables[0]`).
  - `router.py`: Mounted at `POST /api/v1/control/routh-hurwitz` running out-of-process in `pebble.ProcessPool`, and registered in `v1/router.py` and `worker.py`.
- **Shared Frontend UI Updates:**
  - `frontend/src/features/control/components/SystemInputForm.tsx`: Added optional `allowDiscrete?: boolean` prop (default `true`) so continuous-only calculators cleanly disable the discrete option without affecting Nyquist, Bode, or Pole-Zero.
- **Frontend Module:** `frontend/src/features/control/routh_hurwitz/`
  - `RouthHurwitzResults.tsx`: Verdict banner (`Stable` / `Marginally Stable` / `Unstable`), root counts, KaTeX characteristic and auxiliary polynomials, special-case badges, and Routh array table highlighting first-column entries and sign flips.
  - `useRouthHurwitzCalculation.ts` & `RouthHurwitzPage.tsx`: Reuses `SystemInputForm` with `allowDiscrete={false}` and `characteristic_target` toggle, mounted at `/control/routh-hurwitz` in `frontend/src/app/router.tsx`.
- **Contract & Fixtures:**
  - Updated `ee_calculator_api_contract.md` (§13.3) with `control.routh-hurwitz` schema and warning codes.
  - Generated and validated `contracts/fixtures/routh_hurwitz_contract_fixture.json`.
- **Testing & Verification:**
  - Backend: 68/68 tests passing (`test_routh_hurwitz_logic.py`, `test_routh_hurwitz_reference.py`, `test_routh_hurwitz_api.py`, `test_routh_hurwitz_contract.py`).
  - Frontend: 17/17 tests passing (`routhHurwitz.test.ts`), production build verified (`npm run build` succeeds).

---

## 10. Phase 5: Calculator 4 — Root Locus (`control.root-locus`)

### What Was Built
- **Backend Module:** `backend/app/calculators/control/root_locus/`
  - `metadata.py`: Registered `id: "control.root-locus"`, endpoint `"/control/root-locus"`, `execution: "sync"`.
  - `schemas.py`: `RootLocusRequest` (`SystemInput`, optional `gain_start`, `gain_end`, `num_points`, with per-calculator limits: max 25 polynomial coefficients, max state-space order $n \le 15$, and `10 <= num_points <= 5000` returning `422 LIMIT_EXCEEDED`), `RootLocusPlotData` (`type: "root_locus"`), and `RootLocusResults` (`domain`, `dt`, `open_loop_poles`, `open_loop_zeros`, `num_branches`, `asymptotes`, `breakaway_points`, `imaginary_axis_crossings`, `stability_boundary_crossings`, `gain_range`).
  - `logic.py`: Evaluates branches via `control.root_locus_map`, applies `control.minreal` on state-space inputs with `HIDDEN_MODES_CANCELLED` warning, computes asymptotes (centroid & angles), solves $N(s)D'(s) - D(s)N'(s) = 0$ for breakaway/break-in points ($K \ge 0$), solves exact algebraic $j\omega$-axis crossings and discrete unit-circle ($|z|=1$) crossings via Möbius bilinear substitution $z = (1+ju)/(1-ju)$ plus $z=-1$, and handles improper / static-gain systems cleanly with `200 OK` warnings.
  - `router.py`: Mounted at `POST /api/v1/control/root-locus` running out-of-process in `pebble.ProcessPool`, and registered in `v1/router.py` and `worker.py`.
- **Frontend Module:** `frontend/src/features/control/root_locus/`
  - `RootLocusPlot.tsx`: Interactive Plotly $s$-plane / $z$-plane plot displaying colored locus branches with gain $K$ hover tooltips, open-loop poles (`×`), zeros (`○`), dashed asymptote rays, breakaway/break-in diamonds, stability-boundary crossing stars, and unit circle ($|z|=1$) for discrete systems.
  - `RootLocusResultsTable.tsx`: Asymptote summary with `°`/`rad` toggle, gain range summary, breakaway/crossing cards with Rect/Polar + Deg/Rad converters, and `ComplexListWithConverter` for open-loop poles and zeros.
  - `useRootLocusCalculation.ts` & `RootLocusPage.tsx`: Reuses `SystemInputForm` with collapsible gain-range options, mounted at `/control/root-locus` in `frontend/src/app/router.tsx`.
- **Contract & Fixtures:**
  - Updated `ee_calculator_api_contract.md` (§13.4) with `control.root-locus` schema and warning codes.
  - Generated and validated `contracts/fixtures/root_locus_contract_fixture.json`.
- **Testing & Verification:**
  - Backend: 83/83 tests passing (`test_root_locus_logic.py`, `test_root_locus_reference.py`, `test_root_locus_api.py`, `test_root_locus_contract.py`).
  - Frontend: 20/20 tests passing (`rootLocus.test.ts`), production build verified (`npm run build` succeeds).

---

## 11. Phase 6: Calculator 5 — State Space to Transfer Function (`control.state-space-to-transfer-function`)

### What Was Built
- **Backend Module:** `backend/app/calculators/control/state_space_to_transfer_function/`
  - `metadata.py`: Registered `id: "control.state-space-to-transfer-function"`, endpoint `"/control/state-space-to-transfer-function"`, `execution: "sync"`.
  - `schemas.py`: `StateSpaceToTfRequest` (accepts `SystemInput` but requires `type == "ss"`, rejecting `type == "tf"` with `422 VALIDATION_ERROR` at `["system", "type"]`, and enforces `MAX_SS_ORDER = 15` returning `422 LIMIT_EXCEEDED`), `SymbolicExpression` (`text`, `latex`), and `StateSpaceToTfResults` (`domain`, `dt`, `state_order`, `tf_order`, `numerator`, `denominator`, `expression`, `poles`, `zeros`, `hidden_modes`, `dc_gain`).
  - `logic.py`: Converts state space to minimal monic-denominator transfer function via `control.minreal`, formats readable text and LaTeX `G(s)`/`G(z)` expressions, detects cancelled hidden modes (`HIDDEN_MODES_CANCELLED`), computes DC gain (`INFINITE_DC_GAIN` if pole at $s=0$ or $z=1$), and handles zero-coupling models (`ZERO_TRANSFER_FUNCTION`).
  - `router.py`: Mounted at `POST /api/v1/control/state-space-to-transfer-function` running out-of-process in `pebble.ProcessPool`, and registered in `v1/router.py` and `worker.py`.
- **Shared Frontend UI Updates:**
  - `frontend/src/features/control/components/SystemInputForm.tsx`: Added optional `allowedSystemTypes?: ("tf" | "ss")[]` prop (default `["tf", "ss"]`) and discrete state-space LaTeX preview ($x[k+1] = Ax[k] + Bu[k]$).
- **Frontend Module:** `frontend/src/features/control/state_space_to_transfer_function/`
  - `StateSpaceToTfResults.tsx`: KaTeX transfer function banner with plain-text form, order reduction card, DC gain, coefficient lists, and `ComplexListWithConverter` for poles, zeros, and cancelled hidden modes.
  - `useStateSpaceToTfCalculation.ts` & `StateSpaceToTfPage.tsx`: Reuses `SystemInputForm` locked to `["ss"]`, mounted at `/control/state-space-to-transfer-function` in `frontend/src/app/router.tsx`.
- **Contract & Fixtures:**
  - Updated `ee_calculator_api_contract.md` (§13.5) with `control.state-space-to-transfer-function` schema and warning codes.
  - Generated and validated `contracts/fixtures/ss_to_tf_contract_fixture.json`.
- **Testing & Verification:**
  - Backend: 95/95 tests passing (`test_ss_to_tf_logic.py`, `test_ss_to_tf_reference.py`, `test_ss_to_tf_api.py`, `test_ss_to_tf_contract.py`).
  - Frontend: 22/22 tests passing (`ssToTf.test.ts`), production build verified (`npm run build` succeeds).

---

## 12. Phase 7: Calculator 6 — Time-Domain Response (`control.time-domain`)

### What Was Built
- **Shared Expression & Dependencies:**
  - Installed `sympy==1.14.0` (`mpmath==1.3.0`) into Python 3.12 `.venv` and updated `requirements.txt`.
  - Created `backend/app/core/expressions.py`: Safe tokenizer + SymPy `parse_expr` compiler enforcing Contract §6.1 limits (max 500 chars, nesting depth 20, 300 tokens -> `422 LIMIT_EXCEEDED`), rejecting scientific notation (`1e-6`, `2.5E3`, `2e3`), supporting `t` (and `k` in discrete), `u(t)`/`step(t)`, `ramp(t)`, `impulse(t)`/`delta(t)`, `sinc`, trig, hyperbolic, `exp`, `ln`/`log`, `sqrt`, `abs`, and `sign`.
- **Backend Module:** `backend/app/calculators/control/time_domain/`
  - `metadata.py`: Registered `id: "control.time-domain"`, endpoint `"/control/time-domain"`, `execution: "sync"`.
  - `schemas.py`: `TimeDomainRequest` (`SystemInput`, `loop_mode`, discriminated `InputSignal` union, `initial_state` restricted to state-space systems, `t_start`, `t_end`, `num_points` with `422 LIMIT_EXCEEDED` and boundary expression validation), `TimeDomainPlotData` (`type: "time_response"`), `TimeDomainMetrics` (`rise_time`, `settling_time`, `peak_time`, `peak_value`, `overshoot_pct`, `steady_state_value`, `steady_state_error`), and `TimeDomainResults`.
  - `logic.py`: Simulates continuous and discrete TF/SS models (`dt=0` passed to `python-control` for continuous systems so `isdtime() == False`), applies `initial_state` on full state-space representations, computes all 5 standard step metrics plus applicable impulse/ramp/waveform metrics, handles improper/unstable systems with `200 OK` warnings, and emits `IMPULSE_NUMERICAL_APPROXIMATION` when `impulse(t)`/`delta(t)` is used in custom expressions.
  - `router.py`: Mounted at `POST /api/v1/control/time-domain` running out-of-process in `pebble.ProcessPool`, and registered in `v1/router.py` and `worker.py`.
- **Frontend Module:** `frontend/src/features/control/time_domain/`
  - `TimeDomainPlot.tsx`: Interactive Plotly chart plotting `y(t)` (smooth line for continuous, `hv` step+markers for discrete), reference excitation `u(t)`, steady-state dashed line, and peak marker.
  - `TimeDomainResultsTable.tsx`: Stability/mode badges, parsed SymPy expression KaTeX card, and 5-card performance metrics grid.
  - `useTimeDomainCalculation.ts` & `TimeDomainPage.tsx`: Reuses `SystemInputForm`, adds `loop_mode` selector, state-space `x(0)` inputs, Signal Builder tabs (`Step`, `Impulse`, `Ramp`, `Sine`, `Square`, `Custom`), and collapsible time horizon options, mounted at `/control/time-domain` in `frontend/src/app/router.tsx`.
- **Contract & Fixtures:**
  - Updated `ee_calculator_api_contract.md` (§13.6) with `control.time-domain` schema and warning codes.
  - Generated and validated `contracts/fixtures/time_domain_contract_fixture.json`.
- **Testing & Verification:**
  - Backend: 115/115 tests passing (`test_expressions.py`, `test_time_domain_logic.py`, `test_time_domain_reference.py`, `test_time_domain_api.py`, `test_time_domain_contract.py`).
  - Frontend: 25/25 tests passing (`timeDomain.test.ts`), production build verified (`npm run build` succeeds).

---

## 13. Phase 8: Shared Async Job Infrastructure & Signals Calculator 1 — Convolution Response (`signals.convolution`)

### What Was Built
- **Backend Shared Async Execution & Job Management:**
  - `backend/app/config.py` & `backend/app/core/execution/pools.py`: Added an isolated terminable `pebble.ProcessPool` (`spawn` context) for async execution alongside the sync pool, sharing `_execute_on_pool(...)` timeout/kill handling (`ASYNC_TIMEOUT_SECONDS = 120`, `SYNC_TIMEOUT_SECONDS = 30`).
  - `backend/app/jobs/models.py` & `backend/app/jobs/manager.py`: Implemented `JobManager` with atomic FIFO pending queue admission capped at `JOB_QUEUE_MAX_PENDING = 10` (`429 QUEUE_FULL` + `Retry-After: 10`), strict `queued` -> `running` -> `completed` | `failed` lifecycle transitions, 30-minute (`1800s`) fixed retention for both `completed` and `failed` jobs without extending expiry on access, and automatic reaper cleanup.
  - `backend/app/api/v1/jobs.py`, `backend/app/api/v1/router.py`, `backend/app/main.py`: Mounted `GET /api/v1/jobs/{job_id}` (`200` status or `410 JOB_UNAVAILABLE`) and wired `JobManager` startup/shutdown cleanly into FastAPI `lifespan`.
  - `backend/app/core/expressions.py`: Extended `parse_time_expression` with `primary_var` and `alias_vars`, and added `parse_discrete_expression` supporting variable `n` (with `k` alias) for finite-horizon discrete expressions.
  - `backend/app/core/errors.py`: Updated `clean_path` to strip top-level union discriminator tags (`continuous`, `discrete`) on validated paths.
- **Backend Convolution Module (`backend/app/calculators/signals/convolution/`):**
  - `metadata.py`: Registered `id: "signals.convolution"`, `endpoint: "/signals/convolution"`, `mode_field: "mode"`, modes `continuous` (`async`) and `discrete` (`sync`).
  - `schemas.py`: Discriminated `ConvolutionRequest` (`ContinuousConvolutionRequest`, `DiscreteConvolutionRequest`) validating presets, expressions, bounds, and limits (`422 LIMIT_EXCEEDED` / `VALIDATION_ERROR`) synchronously before async job submission.
  - `logic.py`: Continuous Riemann convolution (`dt * np.convolve`, aligned via `np.interp`) with `CONTINUOUS_NUMERICAL_APPROXIMATION`, `BOUNDARY_TRUNCATION_WARNING`, and `IMPULSE_NUMERICAL_APPROXIMATION` warnings; exact discrete convolution (`np.convolve`) with `y_start_index = x_start + h_start`, summary metrics (`peak_value`, `peak_at`, `area_or_sum`, `energy`), `type: "convolution"` 3-signal plot payload, and 100-row sample table (`TRUNCATED_TABLE_SAMPLES` when exceeded).
  - `router.py`: Mounted `POST /api/v1/signals/convolution` returning `202 Accepted` (`AcceptedJobResponse`) for continuous mode and `200 OK` (`ConvolutionResponse`) for discrete mode.
- **Frontend Shared Async Polling & Convolution UI:**
  - `frontend/src/api/jobs.ts`, `frontend/src/api/convolution.ts`, `frontend/src/api/types.ts`: Added shared async job & convolution API types and clients.
  - `frontend/src/hooks/useAsyncJob.ts`: Reusable 2-second polling hook with unmount cleanup, transient network/5xx retry notices, `localStorage` draft & `job_id` persistence without auto-resuming on page reload, manual `checkPreviousJob()` lookup, and `429 QUEUE_FULL` (`Retry-After`) / `410 JOB_UNAVAILABLE` error mapping.
  - `frontend/src/features/signals/convolution/`: Built `useConvolutionCalculation.ts`, `ConvolutionPlot.tsx` (3 vertically stacked, x-axis-synchronized Plotly subplots supporting smooth continuous curves and discrete lollipop stems), `ConvolutionResultsTable.tsx`, and `ConvolutionPage.tsx` mounted at `/signals/convolution` in `frontend/src/app/router.tsx`.
- **Contract & Fixtures:**
  - Updated `ee_calculator_api_contract.md` (§13.7) with `signals.convolution` & `GET /api/v1/jobs/{job_id}` specification.
  - Generated and validated `contracts/fixtures/convolution_continuous_contract_fixture.json` and `contracts/fixtures/convolution_discrete_contract_fixture.json`.
- **Testing & Verification:**
  - Backend: 136/136 tests passing (includes Contract §9 async job tests in `test_async_jobs.py`, unit, reference, API, and contract fixture tests in `test_convolution_logic.py`, `test_convolution_reference.py`, `test_convolution_api.py`, `test_convolution_contract.py`).
  - Frontend: 29/29 tests passing (`convolution.test.ts` across 10 test files) and `npm --prefix frontend run build` succeeds.

---

## 14. Phase 9: Signals Calculator 2 — Fourier Series Calculator (`signals.fourier-series`)

### What Was Built
- **Backend Module (`backend/app/calculators/signals/fourier_series/`):**
  - `metadata.py`: Registered `id: "signals.fourier-series"`, endpoint `"/signals/fourier-series"`, `execution: "sync"`.
  - `schemas.py`: Discriminated `FourierSignalInput` (`piecewise` period + segments table `<= 20` segments, validating expressions via `parse_time_expression`, rejecting overlaps, out-of-period ranges, and impulses; `preset` supporting `square`, `triangle`, `sawtooth`, `half_wave`, `full_wave`), `num_harmonics` in `[1, 50]` (default `10`), and `num_plot_points` in `[100, 3000]` (default `800`).
  - `logic.py`: Unified segment-based composite Gauss-Legendre quadrature (order 16 per panel strictly inside smooth breakpoints), computing `a0`, `an`, `bn`, harmonic magnitudes/phases, symmetry classification (`even`, `odd`, `half_wave`, `none`), RMS & Parseval energy ratio, KaTeX series preview, 2-period reconstruction plot (`fourier_reconstruction`), harmonic stem spectrum (`fourier_spectrum`), and full coefficient table (`fourier-coefficients`) with `PIECEWISE_GAP_ZERO_FILLED` and `GIBBS_DISCONTINUITY_WARNING` warnings.
  - `router.py`: Mounted `POST /api/v1/signals/fourier-series` executing in `execution_pool_manager.execute_sync` and registered in `v1/router.py` and `worker.py`.
- **Frontend Module (`frontend/src/features/signals/fourier_series/`):**
  - `frontend/src/api/fourierSeries.ts` & `frontend/src/api/types.ts`: Added API client and Fourier Series TypeScript interfaces.
  - `useFourierSeriesCalculation.ts`: Draft persistence in `localStorage`, segment/preset request builder, and synchronous API execution.
  - `FourierPlot.tsx`: Tabbed Plotly charts for 2-period waveform vs partial-sum reconstruction and harmonic magnitude/phase stem spectrum.
  - `FourierResultsTable.tsx` & `FourierSeriesPage.tsx`: Symmetry badge, KaTeX trigonometric series banner, DC/RMS/Parseval metric cards, dynamic piecewise table editor, and harmonic table mounted at `/signals/fourier-series` in `frontend/src/app/router.tsx`.
- **Contract & Fixtures:**
  - Updated `ee_calculator_api_contract.md` (§13.8) and generated `contracts/fixtures/fourier_series_contract_fixture.json`.
- **Testing & Verification:**
  - Backend: 149/149 tests passing (`test_fourier_series_logic.py`, `test_fourier_series_reference.py`, `test_fourier_series_api.py`, `test_fourier_series_contract.py`).
  - Frontend: 32/32 tests passing (`fourierSeries.test.ts` across 11 test files) and `npm --prefix frontend run build` succeeds.

---

## 15. Phase 10: Signals Calculator 3 — Laplace Transform (`signals.laplace`)

### What Was Built
- **Shared Expression Support:**
  - Extended `backend/app/core/expressions.py` with `parse_transform_expression(expr_str, var_name="s")` to validate complex-frequency expressions while rejecting time-domain distribution helpers (`u`, `step`, `ramp`, `delta`, `impulse`).
- **Backend Module (`backend/app/calculators/signals/laplace/`):**
  - `metadata.py`: Registered `id: "signals.laplace"`, endpoint `"/signals/laplace"`, `mode_field: "operation"`, modes `forward` (`sync`) and `inverse` (`sync`).
  - `schemas.py`: Discriminated `LaplaceRequest` supporting `forward` (`expression` in `t` or `preset`: `impulse`, `step`, `ramp`, `exp_decay`, `damped_sine`, `damped_cosine`, `shifted_step`) and `inverse` (`expression` in `s` or `rational` descending coefficients + `delay >= 0`), enforcing expression and polynomial limits (`422 LIMIT_EXCEEDED`).
  - `logic.py`: SymPy unilateral `laplace_transform` & `inverse_laplace_transform` computation, partial fraction expansion, exact SymPy root extraction (avoiding repeated-pole jitter for low-degree denominators), ROC computation, Initial Value Theorem & Final Value Theorem evaluation, poles/zeros table (`poles-zeros`), and causal time-domain waveform evaluation (`laplace_waveform`) with `TRANSFORM_UNEVALUATED`, `IMPULSE_NUMERICAL_APPROXIMATION`, and `CAUSAL_UNILATERAL_ASSUMPTION` warnings.
  - `router.py`: Mounted `POST /api/v1/signals/laplace` executing in `execution_pool_manager.execute_sync` and registered in `v1/router.py` and `worker.py`.
- **Frontend Module (`frontend/src/features/signals/laplace/`):**
  - `frontend/src/api/laplace.ts` & `frontend/src/api/types.ts`: Added Laplace API client and request/response types.
  - `useLaplaceCalculation.ts`: Draft persistence in `localStorage` and forward/inverse request builders.
  - `LaplaceResultsTable.tsx`, `LaplacePlot.tsx`, & `LaplacePage.tsx`: Forward/inverse mode switcher, expression/preset and rational coefficient forms, KaTeX input/output/partial-fraction cards, ROC badge, IVT/FVT summary cards, poles/zeros table, and Plotly time-domain plot mounted at `/signals/laplace` in `frontend/src/app/router.tsx`.
- **Contract & Fixtures:**
  - Updated `ee_calculator_api_contract.md` (§13.9) and generated `contracts/fixtures/laplace_forward_contract_fixture.json` and `contracts/fixtures/laplace_inverse_contract_fixture.json`.
- **Testing & Verification:**
  - Backend: 161/161 tests passing (`test_laplace_logic.py`, `test_laplace_reference.py`, `test_laplace_api.py`, `test_laplace_contract.py`).
  - Frontend: 34/34 tests passing (`laplace.test.ts` across 12 test files) and `npm --prefix frontend run build` succeeds.

---

## 16. Phase 11: Signals Calculator 4 — Z-Transform (`signals.z-transform`)

### What Was Built
- **Backend Module (`backend/app/calculators/signals/z_transform/`):**
  - `metadata.py`: Registered `id: "signals.z-transform"`, endpoint `"/signals/z-transform"`, `mode_field: "operation"`, modes `forward` (`sync`) and `inverse` (`sync`).
  - `schemas.py`: Discriminated `ZTransformRequest` supporting `forward` (`expression` in `n` via `parse_discrete_expression`, `preset`: `impulse`, `step`, `ramp`, `exponential`, `damped_sine`, `damped_cosine`, `shifted_step`, and finite `sequence` arrays) and `inverse` (`expression` in `z` via `parse_transform_expression`, or `rational` `numerator`/`denominator` supporting `"z_inv"` and `"z"` conventions), enforcing horizon and polynomial limits (`422 LIMIT_EXCEEDED`).
  - `logic.py`: Fast exact symbolic causal unilateral Z-transform via geometric/binomial series and trigonometric identities, DSP $X(z)/z$ partial fraction decomposition (using rational denominator approximation without algebraic-radical hangs), symbolic inverse $x[n]$ pairing complex-conjugate poles cleanly, exact numerical sequence impulse response via `scipy.signal.lfilter`, unit-circle BIBO stability check, ROC $|z| > r_{\max}$, IVT/FVT, stem sequence & unit-circle pole-zero plots (`z_sequence`, `z_pole_zero`), and `z-samples` / `z-poles-zeros` tables.
  - `router.py`: Mounted `POST /api/v1/signals/z-transform` executing in `execution_pool_manager.execute_sync` and registered in `v1/router.py` and `worker.py`.
- **Frontend Module (`frontend/src/features/signals/z_transform/`):**
  - `frontend/src/api/zTransform.ts` & `frontend/src/api/types.ts`: Added Z-transform API client and TypeScript types.
  - `useZTransformCalculation.ts`: Draft persistence in `localStorage` and request builder (`buildZTransformRequest`).
  - `ZTransformPlot.tsx`, `ZTransformResultsTable.tsx`, & `ZTransformPage.tsx`: Forward/inverse switcher, expression/preset/sequence and DSP `z⁻¹`/`z` coefficient builders, BIBO stability & ROC badges, KaTeX input/output/PFE cards, IVT/FVT metrics, tables, and tabbed stem sequence vs. unit-circle pole-zero Plotly plot mounted at `/signals/z-transform` in `frontend/src/app/router.tsx`.
- **Contract & Fixtures:**
  - Updated `ee_calculator_api_contract.md` (§13.10) and generated `contracts/fixtures/z_transform_forward_contract_fixture.json` and `contracts/fixtures/z_transform_inverse_contract_fixture.json`.
- **Testing & Verification:**
  - Backend: 173/173 tests passing (`test_z_transform_logic.py`, `test_z_transform_reference.py`, `test_z_transform_api.py`, `test_z_transform_contract.py`).
  - Frontend: 36/36 tests passing (`zTransform.test.ts` across 13 test files) and `npm --prefix frontend run build` succeeds.

---

## 17. Phase 12: Signals Calculator 5 — Sampling Calculator (`signals.sampling`)

### What Was Built
- **Backend Module (`backend/app/calculators/signals/sampling/`):**
  - `metadata.py`: Registered `id: "signals.sampling"`, endpoint `"/signals/sampling"`, `execution: "sync"`.
  - `schemas.py`: Discriminated `SamplingSignalInput` (`tones` with multi-component `{ amplitude, freq_hz, phase_deg }` + `dc_offset`, or `expression` in `t` via `parse_time_expression`, rejecting impulses), positive `sampling_rate_hz`, optional `t_start`/`t_end`, enforcing `<= 2000` sample count and `<= 3000` continuous plot points (`422 LIMIT_EXCEEDED`).
  - `logic.py`: Extracts exact component frequencies & $f_{\max}$ from tones, trig sums/products (AM modulation & integer powers via `exp` expansion), and scaled `sinc(...)` signals (`|B|/2`), evaluates Nyquist rate ($2 f_{\max}$), minimum sampling rate, oversampling ratio, and adequacy (`adequate`, `critical`, `undersampled`); gracefully falls back to `200 OK` with plot, `FREQUENCY_CONTENT_INDETERMINATE` warning, and `null` Nyquist rate when bandwidth cannot be determined symbolically. Returns `sampling_comparison` plot and `sampled-values` table.
  - `router.py`: Mounted `POST /api/v1/signals/sampling` executing in `execution_pool_manager.execute_sync` and registered in `v1/router.py` and `worker.py`.
- **Frontend Module (`frontend/src/features/signals/sampling/`):**
  - `frontend/src/api/sampling.ts` & `frontend/src/api/types.ts`: Added Sampling API client and types.
  - `useSamplingCalculation.ts`: Draft persistence in `localStorage` and request builder (`buildSamplingRequest`).
  - `SamplingPlot.tsx`, `SamplingResultsTable.tsx`, & `SamplingPage.tsx`: Multi-tone builder & symbolic expression tabs, Nyquist adequacy badge (`Adequate`, `Critical Boundary`, `Undersampled`, `Indeterminate`), metrics cards, detected component badges, sampled values table, and Plotly continuous-vs-sampled stem overlay mounted at `/signals/sampling` in `frontend/src/app/router.tsx`.
- **Contract & Fixtures:**
  - Updated `ee_calculator_api_contract.md` (§13.11) and generated `contracts/fixtures/sampling_contract_fixture.json`.
- **Testing & Verification:**
  - Backend: 182/182 tests passing (`test_sampling_logic.py`, `test_sampling_reference.py`, `test_sampling_api.py`, `test_sampling_contract.py`).
  - Frontend: 38/38 tests passing (`sampling.test.ts` across 14 test files) and `npm --prefix frontend run build` succeeds.

---

## 18. Phase 13: Signals Calculator 6 — EE Waveform Generator (`signals.waveform`)

### What Was Built
- **Backend Module (`backend/app/calculators/signals/waveform/`):**
  - `metadata.py`: Registered `id: "signals.waveform"`, endpoint `"/signals/waveform"`, `execution: "sync"`.
  - `schemas.py`: `WaveformRequest` supporting 12 waveforms (`sine`, `square`, `triangle`, `sawtooth`, `single_pulse`, `pulse_train`, `step`, `ramp`, `impulse`, `half_wave`, `full_wave`, `three_phase`) with `ABC`/`ACB` sequence support and limit checks (`422 LIMIT_EXCEEDED` / `VALIDATION_ERROR`, excluding PWM/switching/composite modes).
  - `logic.py`: Vectorized NumPy waveform synthesis, trapezoidal RMS/mean/peak-to-peak/crest-factor/form-factor/line-to-line-RMS metrics, narrow-pulse Dirac approximation with `IMPULSE_NUMERICAL_APPROXIMATION` warning, `type: "waveform"` plot series (3 overlaid traces for three-phase), and `waveform-metrics` summary table.
  - `router.py`: Mounted `POST /api/v1/signals/waveform` executing in `execution_pool_manager.execute_sync` and registered in `v1/router.py` and `worker.py`.
- **Frontend Module (`frontend/src/features/signals/waveform/`):**
  - `frontend/src/api/waveform.ts` & `frontend/src/api/types.ts`: Added Waveform API client and TypeScript interfaces.
  - `useWaveformCalculation.ts`: Draft persistence in `localStorage` and request builder (`buildWaveformRequest`).
  - `WaveformPlot.tsx`, `WaveformResultsTable.tsx`, & `WaveformPage.tsx`: Grouped waveform selector, contextual parameter controls, multi-trace Plotly display, KaTeX waveform definition box, metrics grid (including `Line-to-Line RMS` for three-phase), and measurements table mounted at `/signals/waveform` in `frontend/src/app/router.tsx`.
- **Contract & Fixtures:**
  - Updated `ee_calculator_api_contract.md` (§13.12) and generated `contracts/fixtures/waveform_contract_fixture.json`.
- **Testing & Verification:**
  - Backend: 191/191 tests passing (`test_waveform_logic.py`, `test_waveform_reference.py`, `test_waveform_api.py`, `test_waveform_contract.py`).
  - Frontend: 40/40 tests passing (`waveform.test.ts` across 15 test files) and `npm --prefix frontend run build` succeeds.

---

## 19. Phase 14: Signals Calculator 7 — Differential Equation Solver (`signals.differential-equation`)

### What Was Built
- **Backend Module (`backend/app/calculators/signals/differential_equation/`):**
  - `metadata.py`: Registered `id: "signals.differential-equation"`, endpoint `"/signals/differential-equation"`, `mode_field: "solution_type"`, modes `symbolic` (`sync`) and `numerical` (`async`).
  - `schemas.py`: Discriminated `OdeInput` (`linear` order 1–6 with `lhs_coefficients`, forcing presets/expression, `initial_conditions`; or safe single-variable 1st/2nd-order `text` ODE parser `_parse_and_validate_text_ode` rejecting order $> 2$ and systems of ODEs before async queueing), enforcing `422 LIMIT_EXCEEDED` / `VALIDATION_ERROR`.
  - `logic.py`: Attempts closed-form SymPy `dsolve` in `symbolic` mode with automatic fallback to adaptive `scipy.integrate.solve_ivp` (RK45 / Radau stiff fallback) and `SYMBOLIC_FALLBACK_TO_NUMERICAL` warning; estimates `t_end` from slowest characteristic decay root (`~5/tau`) for linear ODEs or uses fixed `+10s` default (`DEFAULT_HORIZON_USED`); supports optional derivative trajectory `dy_dt`, impulse narrow-pulse warning (`IMPULSE_NUMERICAL_APPROXIMATION`), and characteristic roots table.
  - `router.py`: Mounted `POST /api/v1/signals/differential-equation` returning `200 OK` synchronously for `symbolic` and `202 Accepted` (via `job_manager.submit`) for `numerical`, registered in `v1/router.py` and `worker.py`.
- **Frontend Module (`frontend/src/features/signals/differential_equation/`):**
  - `frontend/src/api/differentialEquation.ts` & `frontend/src/api/types.ts`: Added Differential Equation API client and request/response types.
  - `useDifferentialEquationCalculation.ts`: Reuses `useAsyncJob` for 2s polling, manual "Check previous calculation", stale-result detection, and `localStorage` draft persistence.
  - `DifferentialEquationPlot.tsx`, `DifferentialEquationResultsTable.tsx`, & `DifferentialEquationPage.tsx`: Solution-type & ODE-kind switchers, linear/text builders, KaTeX ODE & analytical solution cards, range-source indicator, characteristic roots table, and Plotly solution plot (with optional `y'(t)` toggle) mounted at `/signals/differential-equation` in `frontend/src/app/router.tsx`.
- **Contract & Fixtures:**
  - Updated `ee_calculator_api_contract.md` (§13.13) and generated `contracts/fixtures/differential_equation_symbolic_contract_fixture.json` and `contracts/fixtures/differential_equation_numerical_contract_fixture.json`.
- **Testing & Verification:**
  - Backend: 201/201 tests passing (`test_differential_equation_logic.py`, `test_differential_equation_reference.py`, `test_differential_equation_api.py`, `test_differential_equation_contract.py`).
  - Frontend: 42/42 tests passing (`differentialEquation.test.ts` across 16 test files) and `npm --prefix frontend run build` succeeds.

## 20. Phase 15: Shared MNA Circuit Engine & Circuits Calculator 1 — Thevenin Equivalent (`circuits.thevenin`)

### What Was Built
- **Shared Circuit / MNA Core (`backend/app/core/circuits/`):**
  - `schemas.py`: Implemented `CircuitNetlist` (`dc` / `ac` phasor mode with `frequency_hz` validation up to `1e9 Hz`), `CircuitElement` supporting all 10 element types (`resistor`, `capacitor`, `inductor`, `impedance`, `voltage_source`, `current_source`, `vcvs`, `vccs`, `ccvs`, `cccs`), ground node normalization (`"0"`, `"gnd"`, `"ground"` $\to$ `"0"`), and `422 LIMIT_EXCEEDED` / `VALIDATION_ERROR` guards (max 50 elements, max 30 non-ground nodes, parameter magnitudes $\le 10^{12}$).
  - `mna.py`: Complex DC/AC Modified Nodal Analysis solver `solve_circuit_mna(...)` supporting arbitrary branch-current unknowns for `voltage_source`, `vcvs`, `ccvs`, `inductor`, zero-impedance branches, controlled passive/VCCS/CCCS branches (with order-independent CCCS resolution), and optional port unit test current/voltage injection.
- **Thevenin Equivalent Backend (`backend/app/calculators/circuits/thevenin/`):**
  - `metadata.py`, `schemas.py`, `logic.py`, `router.py`: Registered `id: "circuits.thevenin"` (`POST /api/v1/circuits/thevenin`, `sync`). Enforces the exact-one-terminal rule (`terminal_nodes` XOR `load_element_id`), computes `v_th`, `z_th`, `norton_current`, conjugate `max_power_transfer`, full-circuit `load_analysis` when `load_element_id` is supplied, resistive load sweep `thevenin_characteristic` plot, `thevenin-parameters` table, and open/short/negative-resistance/conditioning warnings. Mounted in `backend/app/api/v1/router.py` and `backend/app/core/execution/worker.py`.
- **Frontend Module (`frontend/src/features/circuits/`):**
  - `frontend/src/api/types.ts` & `frontend/src/api/thevenin.ts`: Shared circuit/netlist types and `calculateThevenin` API client.
  - `components/CircuitNetlistEditor.tsx`: Reusable DC/AC element editor for all 10 two-terminal/dependent element types.
  - `thevenin/` (`useTheveninCalculation.ts`, `TheveninPlot.tsx`, `TheveninResultsTable.tsx`, `TheveninPage.tsx`): Curated DC/AC/dependent-source presets, port/load mode switcher, KaTeX phasor summary cards, optional load analysis metrics, dual-axis $P_L(R_L)$ and $|V_L|(R_L)$ Plotly plot, step-by-step derivation, and `/circuits/thevenin` route in `frontend/src/app/router.tsx`.
- **Contract & Fixtures:**
  - Updated `ee_calculator_api_contract.md` (§13.14) and generated `contracts/fixtures/thevenin_contract_fixture.json`.
- **Testing & Verification:**
  - Backend: 220/220 tests passing (`test_mna_engine.py`, `test_thevenin_logic.py`, `test_thevenin_reference.py`, `test_thevenin_api.py`, `test_thevenin_contract.py`).
  - Frontend: 45/45 tests passing (`thevenin.test.ts` across 17 test files) and `npm --prefix frontend run build` succeeds.















