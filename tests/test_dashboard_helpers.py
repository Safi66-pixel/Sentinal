"""Unit tests for dashboard helper functions."""

import sys

import pandas as pd
import numpy as np

sys.path.insert(0, "dashboard")

from app import zscore_anomaly, safe_text, status_pill, severity_badge


def test_zscore_anomaly_normal():
    values = [10.0, 11.0, 10.5, 10.8, 11.2]
    is_anom, z, mean = zscore_anomaly(values, threshold=2.5)
    assert is_anom is False
    assert abs(mean - 10.9) < 0.3


def test_zscore_anomaly_detected():
    values = [10.0, 11.0, 10.5, 10.8, 10.2, 10.9, 100.0]
    is_anom, z, mean = zscore_anomaly(values, threshold=2.0)
    assert is_anom is True
    assert z > 2.0


def test_zscore_anomaly_insufficient():
    is_anom, z, mean = zscore_anomaly([1.0, 2.0], threshold=2.5)
    assert is_anom is False


def test_zscore_anomaly_zero_std():
    # All identical values -> std=0 -> not anomaly
    is_anom, z, mean = zscore_anomaly([5.0, 5.0, 5.0, 5.0], threshold=2.5)
    assert is_anom is False
    assert z == 0.0


def test_safe_text():
    assert safe_text(None) == "N/A"
    escaped = safe_text("<script>alert('x')</script>")
    assert "&lt;script&gt;" in escaped
    assert "<script>" not in escaped


def test_status_pill():
    active = status_pill("API Online", True)
    inactive = status_pill("API Offline", False)
    assert "status-pill active" in active
    assert "status-pill inactive" in inactive


def test_severity_badge():
    b = severity_badge("high")
    assert "badge-high" in b
    assert "HIGH" in b

    b = severity_badge("critical")
    assert "badge-critical" in b
    assert "CRITICAL" in b
