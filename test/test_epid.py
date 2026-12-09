#!/usr/bin/env python

import openturns.testing as ott
import otfmi
import otfmi.example.utility
import pyfmi
import pytest
import tempfile
from pathlib import Path


# infection_rate, healing_rate
input_value = [2.0, 0.01]
final_time = 5


def simulate_with_pyfmi(path_fmu, final_time=None):
    """Return the output on the 5 last simulation times.
    By default, pyfmi simulation output counts 500 steps.
    """
    check_model = pyfmi.load_fmu(path_fmu)
    check_model.set(["infection_rate", "healing_rate"], input_value)
    if final_time is not None:
        check_result = check_model.simulate(final_time=final_time)
    else:
        check_result = check_model.simulate()
    # Get the 5 last values of the infected variable
    return check_result["infected"][-5:]


@pytest.fixture
def path_fmu():
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        path_mo = Path(otfmi.example.utility.__file__).parent / "file" / "epid.mo"
        path_fmu = temp_path / "epid.fmu"
        otfmi.mo2fmu(path_mo, path_fmu, fmuType="me", version="2.0", verbose=True)
        assert path_fmu.exists(), "fmu not created"
        yield path_fmu


@pytest.fixture
def model_fmu(path_fmu):
    return otfmi.FMUFunction(path_fmu,
                             inputs_fmu=["infection_rate", "healing_rate"],
                             outputs_fmu=["infected"], final_time=final_time)


def test_final_value(model_fmu):
    """Check reproducibility of the final value."""
    y = model_fmu(input_value)
    ott.assert_almost_equal(y, [723.045])


def test_final_time(path_fmu):
    """Check that specified final time is taken into account."""
    final_time = 2.0
    model_fmu_1 = otfmi.FMUFunction(
        path_fmu,
        inputs_fmu=["infection_rate", "healing_rate"],
        outputs_fmu=["infected"],
        final_time=final_time,
    )
    list_last_infected_value = simulate_with_pyfmi(
        path_fmu, final_time=final_time
    )
    y = model_fmu_1(input_value)
    assert abs(y[0] - list_last_infected_value[-1]) < 1e-5


def test_keyword(path_fmu):
    """Check that specifying final time at simulation raises a ValueError."""
    lowlevel_model_fmu = otfmi.OpenTURNSFMUFunction(
        path_fmu,
        inputs_fmu=["infection_rate", "healing_rate"],
        outputs_fmu=["infected"],
    )
    with pytest.raises(ValueError):
        lowlevel_model_fmu._exec(input_value, final_time=50.0)
