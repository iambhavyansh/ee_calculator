import pytest
import control
import numpy as np
from backend.app.calculators.control.state_space_to_transfer_function.logic import compute_ss_to_tf


def test_reference_rlc_series_state_space():
    """
    Series RLC circuit: R=2 ohm, L=1 H, C=0.25 F
    States: x1 = v_C, x2 = i_L
    dx1/dt = (1/C)*x2 = 4*x2
    dx2/dt = -(1/L)*x1 - (R/L)*x2 + (1/L)*u = -x1 - 2*x2 + u
    Output y = v_C = x1
    Transfer function: V_C(s)/U(s) = 4 / (s^2 + 2s + 4)
    """
    A = [[0.0, 4.0], [-1.0, -2.0]]
    B = [[0.0], [1.0]]
    C = [[1.0, 0.0]]
    D = [[0.0]]

    res = compute_ss_to_tf({"system": {"type": "ss", "A": A, "B": B, "C": C, "D": D}})
    results = res["results"]

    assert pytest.approx(results["numerator"], abs=1e-6) == [4.0]
    assert pytest.approx(results["denominator"], abs=1e-6) == [1.0, 2.0, 4.0]
    assert pytest.approx(results["dc_gain"], abs=1e-6) == 1.0

    # Cross-check against python-control directly
    tf_ref = control.minreal(control.tf(control.ss(np.array(A), np.array(B), np.array(C), np.array(D))), verbose=False)
    assert pytest.approx(results["numerator"], abs=1e-6) == tf_ref.num[0][0].tolist()
    assert pytest.approx(results["denominator"], abs=1e-6) == tf_ref.den[0][0].tolist()

