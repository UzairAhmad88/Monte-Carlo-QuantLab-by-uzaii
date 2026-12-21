import numpy as np
import pytest
from quantlab.engine.random.generators import create_rng
from quantlab.engine.processes.gbm import simulate_gbm_terminal
from quantlab.engine.pricing.payoff import european_call_payoff, discounted_mean

def test_rng_reproducible():
    assert np.array_equal(create_rng(42).standard_normal(10), create_rng(42).standard_normal(10))

def test_gbm_positive_and_mean():
    drift, maturity, spot = .04, 1.0, 100.0
    prices = simulate_gbm_terminal(spot, drift, .2, maturity, 150_000, create_rng(123))
    assert np.all(prices > 0)
    assert prices.mean() == pytest.approx(spot*np.exp(drift*maturity), rel=.012)

def test_call_payoff():
    assert np.array_equal(european_call_payoff(np.array([80.,100.,120.]),100.),
                          np.array([0.,0.,20.]))

def test_discounted_mean():
    assert discounted_mean(np.array([10.,20.]),0.,1.) == pytest.approx(15.)
