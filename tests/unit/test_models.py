import numpy as np

from models.statistical import StatisticalBaseline
from models.isolation_forest import SentinelIsolationForest
from models.autoencoder import select_threshold
from models.preprocessing import chronological_split, fit_scaler
from models.evaluation import evaluate_binary
import pandas as pd


def test_statistical_baseline():
    model = StatisticalBaseline(z_threshold=2.0)
    model.fit(np.array([[10.0], [10.0], [10.0], [10.0]]))
    assert model.predict(np.array([[10.0], [100.0]]).reshape(-1, 1)).tolist() == [0, 1]


def test_isolation_forest_saveable_shape():
    model = SentinelIsolationForest(contamination=0.1)
    model.fit(np.array([[1.0], [1.1], [1.0], [10.0], [1.2], [0.9]]))
    scores = model.score_samples(np.array([[1.0], [10.0]]))
    assert scores.shape == (2,)


def test_threshold_application():
    errors = np.array([0.1, 0.2, 0.3, 10.0])
    threshold = select_threshold(errors, percentile=75)
    assert threshold >= 0.3


def test_scaler_not_fit_on_test_data():
    train, validation, test, scaler = fit_scaler(
        np.array([[1.0], [2.0]]), np.array([[2.5]]), np.array([[100.0]])
    )
    assert train.shape == (2, 1)
    assert validation.shape == (1, 1)
    assert test.shape[0] == 1
    assert scaler.mean_[0] == 1.5


def test_chronological_split():
    frame = pd.DataFrame({"timestamp": pd.date_range("2026-01-01", periods=20, freq="min")})
    train, validation, test = chronological_split(frame, 0.7, 0.15)
    assert len(train) == 14 and len(validation) == 3 and len(test) == 3


def test_evaluation_metrics():
    result = evaluate_binary(np.array([0, 0, 1, 1]), np.array([0, 1, 1, 0]))
    assert 0 <= result["false_positive_rate"] <= 1
    assert 0 <= result["f1"] <= 1
