import numpy as np
import pytest

from jevbench.roles.blockB.compare import bootstrap_p, holm


def test_holm_matches_the_step_down_definition():
    assert holm([0.01, 0.04, 0.03, 0.2]) == pytest.approx([0.04, 0.09, 0.09, 0.2])


def test_bootstrap_p_uses_the_bootstrap_standard_error():
    rng = np.random.default_rng(0)
    draws = rng.normal(0.1, 0.05, 20000)
    assert bootstrap_p(draws) == pytest.approx(0.0455, abs=0.004)  # z = 2
    assert bootstrap_p(np.array([-1.0, 1.0] * 500)) == pytest.approx(1.0)
