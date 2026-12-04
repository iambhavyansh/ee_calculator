from fastapi import APIRouter
from backend.app.api.v1.discovery import router as discovery_router
from backend.app.api.v1.jobs import router as jobs_router
from backend.app.registry.calculator_registry import registry

# Import calculator modules to trigger automatic registration
import backend.app.calculators.control.nyquist  # noqa: F401
import backend.app.calculators.control.bode  # noqa: F401
import backend.app.calculators.control.pole_zero  # noqa: F401
import backend.app.calculators.control.routh_hurwitz  # noqa: F401
import backend.app.calculators.control.root_locus  # noqa: F401
import backend.app.calculators.control.state_space_to_transfer_function  # noqa: F401
import backend.app.calculators.control.time_domain  # noqa: F401
import backend.app.calculators.signals.convolution  # noqa: F401
import backend.app.calculators.signals.fourier_series  # noqa: F401
import backend.app.calculators.signals.laplace  # noqa: F401
import backend.app.calculators.signals.z_transform  # noqa: F401
import backend.app.calculators.signals.sampling  # noqa: F401
import backend.app.calculators.signals.waveform  # noqa: F401
import backend.app.calculators.signals.differential_equation  # noqa: F401
import backend.app.calculators.circuits.thevenin  # noqa: F401

v1_router = APIRouter(prefix="/api/v1")

# Mount discovery and async job endpoints
v1_router.include_router(discovery_router)
v1_router.include_router(jobs_router)

# Mount all registered calculators
for calc_router in registry.get_all_routers():
    v1_router.include_router(calc_router)

