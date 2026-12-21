import numpy as np
import pytest
from quantlab.engine.risk.metrics import historical_var, historical_expected_shortfall

def test_var_es_ordering():
    losses = np.arange(1.,101.)
    assert historical_expected_shortfall(losses,.95) >= historical_var(losses,.95)

def test_empty_rejected():
    with pytest.raises(ValueError):
        historical_var(np.array([]))
