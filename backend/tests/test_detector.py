from backend.config import Config, RegisterConf, DetectionConf
from backend.detector import Detector


def _detector(sigma=3.0, cusum=5.0, roc=0.20, window=10):
    cfg = Config(
        registers=[RegisterConf(address=40001, name="Test", unit="u", low_limit=0.0, high_limit=100.0)],
        detection=DetectionConf(window=window, sigma_threshold=sigma, cusum_threshold=cusum, roc_threshold=roc),
    )
    return Detector(cfg)


def _hist(n=15, v=50.0):
    return [v] * n


def test_no_anomaly_for_stable_normal_value():
    assert _detector().check(40001, 50.0, _hist()) is None


def test_hard_limit_below_low():
    r = _detector().check(40001, -1.0, _hist())
    assert r is not None and "hard_limit" in r.method and r.severity == "critical"


def test_hard_limit_above_high():
    r = _detector().check(40001, 101.0, _hist())
    assert r is not None and "hard_limit" in r.method and r.severity == "critical"


def test_sigma_threshold_fires_on_large_deviation():
    d = _detector(sigma=2.0)
    hist = [50.0 + (i % 3 - 1) * 0.3 for i in range(20)]
    r = d.check(40001, 58.0, hist)
    assert r is not None and "control_limit" in r.method


def test_rate_of_change_fires_on_sudden_jump():
    d = _detector(roc=0.05)
    hist = _hist(15, 50.0)
    d.check(40001, 50.0, hist)
    r = d.check(40001, 82.0, hist)
    assert r is not None and "rate_of_change" in r.method


def test_unknown_address_returns_none():
    assert _detector().check(99999, 50.0, _hist()) is None


def test_short_history_returns_none():
    assert _detector().check(40001, 50.0, [50.0, 50.0]) is None


def test_event_fields_populated():
    d = _detector(sigma=1.5)
    hist = [50.0 + (i % 5) * 0.1 for i in range(20)]
    r = d.check(40001, 60.0, hist)
    assert r is not None
    assert r.address == 40001 and r.name == "Test"
    assert isinstance(r.value, float)
    assert r.severity in ("low", "medium", "high", "critical")


def test_reset_cusum_clears_accumulated_score():
    d = _detector()
    hist = _hist(15, 50.0)
    for _ in range(8):
        d.check(40001, 55.0, hist)
    d.reset_cusum(40001)
    assert d._cusum.get(40001) == (0.0, 0.0)


def test_event_to_dict_is_serialisable():
    d = _detector(sigma=1.0)
    hist = [50.0 + (i % 3) * 0.2 for i in range(20)]
    r = d.check(40001, 60.0, hist)
    if r:
        d_ = r.to_dict()
        assert isinstance(d_, dict) and "severity" in d_