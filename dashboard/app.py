from __future__ import annotations

import os
from typing import Any

import pandas as pd
import requests
import streamlit as st

API_URL = os.getenv("SENTINEL_API_URL", "http://127.0.0.1:8000")

st.set_page_config(
    page_title="SENTINEL · Command Center",
    page_icon="◉",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    :root {
        --primary: #00d4aa;
        --primary-glow: rgba(0, 212, 170, 0.35);
        --accent: #6366f1;
        --danger: #ef4444;
        --warning: #f59e0b;
        --success: #10b981;
        --border: rgba(255, 255, 255, 0.08);
        --text: #f8fafc;
        --text-muted: #94a3b8;
        --text-dim: #64748b;
        --glass-bg: rgba(15, 23, 42, 0.55);
        --glass-border: rgba(255, 255, 255, 0.06);
        --shadow: 0 8px 32px rgba(0, 0, 0, 0.35);
    }

    html, body, [class*="stApp"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        background: radial-gradient(circle at top right, #172554 0%, #0b1120 40%, #070b14 100%);
        background-attachment: fixed;
        color: var(--text);
    }

    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    .stDeployButton {display: none;}
    .stAppToolbar {visibility: hidden;}

    .block-container {
        padding: 1.5rem 2rem;
        max-width: 1900px;
        background: transparent;
    }

    .sentinel-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 1.25rem 1.75rem;
        background: rgba(15, 23, 42, 0.85);
        border: 1px solid var(--glass-border);
        border-radius: 16px;
        margin-bottom: 1.75rem;
        box-shadow: var(--shadow);
        position: relative;
        overflow: hidden;
    }
    .sentinel-header::before {
        content: "";
        position: absolute;
        top: 0; left: 0; right: 0; height: 1px;
        background: linear-gradient(90deg, transparent, var(--primary), transparent);
        opacity: 0.6;
    }
    .sentinel-brand {
        display: flex;
        align-items: center;
        gap: 0.75rem;
    }
    .sentinel-logo {
        width: 36px;
        height: 36px;
        background: linear-gradient(135deg, var(--primary), var(--accent));
        border-radius: 10px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.25rem;
        box-shadow: 0 0 20px var(--primary-glow);
    }
    .sentinel-title {
        font-size: 1.35rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        color: var(--text);
        margin: 0;
    }
    .sentinel-subtitle {
        font-size: 0.85rem;
        color: var(--text-muted);
        margin: 0;
    }
    .sentinel-status-row {
        display: flex;
        gap: 1rem;
        align-items: center;
    }
    .status-pill {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        padding: 0.5rem 1rem;
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid var(--border);
        border-radius: 50px;
        font-size: 0.8rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: var(--text-muted);
        white-space: nowrap;
    }
    .status-pill.active {
        color: var(--primary);
        border-color: rgba(0, 212, 170, 0.3);
        background: rgba(0, 212, 170, 0.08);
    }
    .status-pill.inactive {
        color: var(--text-dim);
        border-color: rgba(255, 255, 255, 0.08);
    }
    .status-dot {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: var(--text-dim);
        box-shadow: 0 0 6px var(--text-dim);
    }
    .status-dot.active {
        background: var(--primary);
        box-shadow: 0 0 10px var(--primary-glow);
        animation: pulse 2s infinite;
    }
    @keyframes pulse {
        0%, 100% { opacity: 1; transform: scale(1); }
        50% { opacity: 0.7; transform: scale(1.15); }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <style>
    .glass-card {
        background: rgba(15, 23, 42, 0.85);
        border: 1px solid var(--glass-border);
        border-radius: 14px;
        padding: 1.25rem;
        margin-bottom: 1.25rem;
        box-shadow: var(--shadow);
    }
    .glass-card:hover {
        border-color: rgba(0, 212, 170, 0.2);
    }
    .glass-card-header {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        margin-bottom: 1rem;
        padding-bottom: 0.75rem;
        border-bottom: 1px solid var(--glass-border);
    }
    .glass-card-icon {
        width: 32px;
        height: 32px;
        border-radius: 8px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.1rem;
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid var(--glass-border);
    }
    .glass-card-title {
        font-size: 0.9rem;
        font-weight: 600;
        color: var(--text-muted);
        text-transform: uppercase;
        letter-spacing: 0.06em;
        margin: 0;
    }
    .glass-card-body {
        margin-top: 0.5rem;
    }

    .metric-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
        gap: 1rem;
        margin-bottom: 1.5rem;
    }
    .metric-card {
        background: rgba(15, 23, 42, 0.85);
        border: 1px solid var(--glass-border);
        border-radius: 16px;
        padding: 1.5rem;
        position: relative;
        overflow: hidden;
        box-shadow: var(--shadow);
    }
    .metric-card:hover {
        border-color: rgba(0, 212, 170, 0.2);
    }
    .metric-card::after {
        content: "";
        position: absolute;
        top: 0; left: 0; width: 100%; height: 3px;
        background: linear-gradient(90deg, var(--primary), var(--accent));
        opacity: 0.8;
    }
    .metric-value {
        font-size: 2.25rem;
        font-weight: 700;
        color: var(--text);
        line-height: 1.1;
        margin: 0.5rem 0;
        letter-spacing: -0.02em;
    }
    .metric-label {
        font-size: 0.8rem;
        font-weight: 600;
        color: var(--text-muted);
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 0.25rem;
    }
    .metric-sub {
        font-size: 0.8rem;
        color: var(--text-dim);
        margin: 0;
        font-weight: 400;
    }
    .trend-badge {
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        padding: 0.2rem 0.6rem;
        border-radius: 6px;
        font-size: 0.7rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        margin-left: 0.5rem;
    }
    .trend-up { background: rgba(16, 185, 129, 0.15); color: var(--success); border: 1px solid rgba(16, 185, 129, 0.3); }
    .trend-down { background: rgba(239, 68, 68, 0.15); color: var(--danger); border: 1px solid rgba(239, 68, 68, 0.3); }
    .trend-neutral { background: rgba(245, 158, 11, 0.15); color: var(--warning); border: 1px solid rgba(245, 158, 11, 0.3); }

    .stTabs [data-baseweb="tab-list"] {
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid var(--glass-border);
        border-radius: 12px;
        padding: 0.35rem;
        gap: 0.25rem;
        margin-bottom: 1.5rem;
    }
    .stTabs [data-baseweb="tab"] {
        background: transparent !important;
        border: none !important;
        color: var(--text-muted) !important;
        font-weight: 600;
        font-size: 0.9rem;
        padding: 0.75rem 1.25rem;
        border-radius: 8px;
        transition: all 0.2s;
    }
    .stTabs [aria-selected="true"] {
        background: var(--primary-glow) !important;
        color: var(--primary) !important;
        border: 1px solid rgba(0, 212, 170, 0.2) !important;
        box-shadow: 0 0 20px var(--primary-glow);
    }

    .stAlert {
        border-radius: 10px !important;
        border: 1px solid var(--glass-border) !important;
    }

    .stDataFrame {
        border: 1px solid var(--glass-border) !important;
        border-radius: 10px !important;
        overflow: hidden !important;
    }

    .stButton > button {
        background: linear-gradient(135deg, var(--primary), #00b894);
        color: #051223;
        border: none;
        border-radius: 8px;
        padding: 0.6rem 1.25rem;
        font-weight: 600;
        font-size: 0.85rem;
        box-shadow: 0 4px 14px rgba(0, 212, 170, 0.25);
    }
    .stButton > button:hover {
        transform: translateY(-1px);
    }
    .stButton > button:active {
        transform: translateY(0);
    }
    .stButton > button[kind="secondary"] {
        background: rgba(255, 255, 255, 0.08);
        color: var(--text);
        border: 1px solid var(--glass-border);
        box-shadow: none;
    }
    .stButton > button[kind="secondary"]:hover {
        background: rgba(255, 255, 255, 0.15);
        border-color: rgba(0, 212, 170, 0.4);
    }

    .stSelectbox > div > div {
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid var(--glass-border);
        border-radius: 8px;
        color: var(--text);
    }
    .stNumberInput > div > div > input {
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid var(--glass-border);
        border-radius: 8px;
        color: var(--text);
    }

    ::-webkit-scrollbar {
        width: 8px;
        height: 8px;
    }
    ::-webkit-scrollbar-track {
        background: rgba(0, 0, 0, 0.1);
        border-radius: 4px;
    }
    ::-webkit-scrollbar-thumb {
        background: rgba(255, 255, 255, 0.15);
        border-radius: 4px;
    }
    ::-webkit-scrollbar-thumb:hover {
        background: rgba(255, 255, 255, 0.3);
    }

    .empty-state {
        text-align: center;
        padding: 3rem 1rem;
        color: var(--text-muted);
    }
    .empty-state-icon {
        font-size: 3rem;
        margin-bottom: 1rem;
        opacity: 0.5;
    }

    .badge {
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        padding: 0.25rem 0.75rem;
        border-radius: 50px;
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        border: 1px solid;
    }
    .badge-low { background: rgba(16, 185, 129, 0.12); color: var(--success); border-color: rgba(16, 185, 129, 0.3); }
    .badge-medium { background: rgba(245, 158, 11, 0.12); color: var(--warning); border-color: rgba(245, 158, 11, 0.3); }
    .badge-high { background: rgba(239, 68, 68, 0.12); color: var(--danger); border-color: rgba(239, 68, 68, 0.3); }
    .badge-critical { background: rgba(220, 38, 38, 0.15); color: #fca5a5; border-color: rgba(220, 38, 38, 0.35); }
    </style>
    """,
    unsafe_allow_html=True,
)


# ── Helpers ──────────────────────────────────────────────────────────────────

def get_json(path: str) -> dict[str, Any] | list[Any] | None:
    try:
        response = requests.get(API_URL + path, timeout=3)
        response.raise_for_status()
        return response.json()
    except requests.RequestException:
        return None


def post_json(path: str, payload: dict[str, Any]) -> requests.Response | None:
    try:
        return requests.post(API_URL + path, json=payload, timeout=5)
    except requests.RequestException:
        return None


def load_history(limit: int = 300) -> pd.DataFrame:
    data = get_json(f"/metrics/history?limit={limit}")
    if not isinstance(data, dict) or not data.get("items"):
        return pd.DataFrame()
    frame = pd.json_normalize(data["items"])
    if "timestamp" in frame:
        frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True, errors="coerce")
        frame = frame.sort_values("timestamp")
    return frame


def status_pill(label: str, active: bool) -> str:
    cls = "active" if active else "inactive"
    dot = "active" if active else ""
    return f"""
    <div class="status-pill {cls}">
        <div class="status-dot {dot}"></div>
        {label}
    </div>
    """


def metric_card(label: str, value: str, sub: str | None = None, trend: str | None = None) -> str:
    trend_html = ""
    if trend:
        trend_html = f'<span class="trend-badge trend-{trend}">{trend}</span>'
    sub_html = f'<p class="metric-sub">{sub}</p>' if sub else ""
    return f"""
    <div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value">{value}{trend_html}</div>
        {sub_html}
    </div>
    """


# ── Live Fragments ───────────────────────────────────────────────────────────

@st.fragment(run_every=2.0)
def live_overview() -> None:
    latest = get_json("/metrics/latest")
    try:
        requests.post(API_URL + "/alerts/evaluate", timeout=2)
    except requests.RequestException:
        pass

    if not isinstance(latest, dict):
        st.markdown(
            """
            <div class="glass-card">
                <div class="empty-state">
                    <div class="empty-state-icon">◉</div>
                    <h3 style="color: var(--text); margin: 0 0 0.5rem 0;">Waiting for telemetry</h3>
                    <p style="color: var(--text-muted); margin: 0;">The collector has not sent metrics yet.</p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    memory = latest.get("memory", {})
    disk = latest.get("disk", {})
    net = latest.get("network", {})
    uptime = float(latest.get("uptime_seconds", 0) or 0)
    hostname = latest.get("hostname", latest.get("host_id", "Unknown"))

    cpu_val = latest.get("cpu_percent", 0)
    mem_val = memory.get("percent", 0)
    disk_val = disk.get("percent", 0)
    proc_val = latest.get("process_count", 0)
    recv_val = float(net.get("recv_bytes_per_second", 0) or 0) / 1048576
    sent_val = float(net.get("sent_bytes_per_second", 0) or 0) / 1048576

    cpu_trend = "up" if cpu_val > 70 else ("down" if cpu_val < 30 else "neutral")
    mem_trend = "up" if mem_val > 80 else ("down" if mem_val < 40 else "neutral")
    disk_trend = "up" if disk_val > 85 else ("down" if disk_val < 50 else "neutral")

    col1, col2, col3, col4, col5, col6 = st.columns(6)
    col1.markdown(metric_card("CPU", f"{cpu_val:.1f}%", "Processing load", cpu_trend), unsafe_allow_html=True)
    col2.markdown(metric_card("Memory", f"{mem_val:.1f}%", "RAM utilization", mem_trend), unsafe_allow_html=True)
    col3.markdown(metric_card("Disk", f"{disk_val:.1f}%", "Storage usage", disk_trend), unsafe_allow_html=True)
    col4.markdown(metric_card("Processes", str(proc_val), "Running tasks", "neutral"), unsafe_allow_html=True)
    col5.markdown(metric_card("Received", f"{recv_val:.2f} MiB/s", "Network in", "neutral"), unsafe_allow_html=True)
    col6.markdown(metric_card("Sent", f"{sent_val:.2f} MiB/s", "Network out", "neutral"), unsafe_allow_html=True)

    st.markdown(
        f"""
        <div class="glass-card">
            <div class="glass-card-header">
                <div class="glass-card-icon">◉</div>
                <div>
                    <div class="glass-card-title">Host Telemetry</div>
                    <div style="color: var(--text); font-weight: 600; font-size: 0.95rem;">{hostname}</div>
                </div>
            </div>
            <div class="glass-card-body">
                <div style="display: flex; gap: 1rem; flex-wrap: wrap;">
                    <div style="flex: 1; min-width: 140px;">
                        <div style="color: var(--text-muted); font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.08em;">Uptime</div>
                        <div style="color: var(--text); font-size: 1.1rem; font-weight: 600;">{uptime:,.0f} seconds</div>
                    </div>
                    <div style="flex: 1; min-width: 140px;">
                        <div style="color: var(--text-muted); font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.08em;">Last Sample</div>
                        <div style="color: var(--text); font-size: 1.1rem; font-weight: 600;">{latest.get('timestamp', '—')}</div>
                    </div>
                    <div style="flex: 1; min-width: 140px;">
                        <div style="color: var(--text-muted); font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.08em;">Host ID</div>
                        <div style="color: var(--text); font-size: 1rem; font-weight: 600; word-break: break-all;">{latest.get('host_id', '—')}</div>
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    frame = load_history(300)
    if not frame.empty:
        chart_columns = [name for name in ("cpu_percent", "memory.percent", "disk.percent", "process_count") if name in frame]
        if chart_columns:
            st.markdown(
                """
                <div class="glass-card">
                    <div class="glass-card-header">
                        <div class="glass-card-icon">📈</div>
                        <div class="glass-card-title">Live Resource Behavior</div>
                    </div>
                    <div class="glass-card-body">
                """,
                unsafe_allow_html=True,
            )
            st.line_chart(frame.set_index("timestamp")[chart_columns], height=280)
            st.markdown("</div></div>", unsafe_allow_html=True)


@st.fragment(run_every=2.0)
def live_network() -> None:
    frame = load_history(300)
    if frame.empty:
        st.markdown(
            """
            <div class="glass-card">
                <div class="empty-state">
                    <div class="empty-state-icon">🌐</div>
                    <h3 style="color: var(--text); margin: 0 0 0.5rem 0;">No network telemetry</h3>
                    <p style="color: var(--text-muted); margin: 0;">Network metrics will appear once the collector is running.</p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    net_frame = frame.set_index("timestamp")
    bandwidth_columns = [name for name in ("network.recv_bytes_per_second", "network.sent_bytes_per_second") if name in net_frame]

    st.markdown(
        """
        <div class="glass-card">
            <div class="glass-card-header">
                <div class="glass-card-icon">🌐</div>
                <div class="glass-card-title">Live Bandwidth</div>
            </div>
            <div class="glass-card-body">
        """,
        unsafe_allow_html=True,
    )
    if bandwidth_columns:
        bandwidth = net_frame[bandwidth_columns] / 1048576
        bandwidth.columns = ["Received MiB/s" if name.endswith("recv_bytes_per_second") else "Sent MiB/s" for name in bandwidth.columns]
        st.area_chart(bandwidth, height=260)
    else:
        st.info("Bandwidth data requires newer collector samples.")
    st.markdown("</div></div>", unsafe_allow_html=True)

    packet_columns = [name for name in ("network.packets_recv_per_second", "network.packets_sent_per_second") if name in net_frame]
    st.markdown(
        """
        <div class="glass-card">
            <div class="glass-card-header">
                <div class="glass-card-icon">📦</div>
                <div class="glass-card-title">Live Packet Rate</div>
            </div>
            <div class="glass-card-body">
        """,
        unsafe_allow_html=True,
    )
    if packet_columns:
        packet_frame = net_frame[packet_columns].rename(columns={
            "network.packets_recv_per_second": "Packets received/s",
            "network.packets_sent_per_second": "Packets sent/s",
        })
        st.line_chart(packet_frame, height=250)
    else:
        st.info("Packet rate data requires newer collector samples.")
    st.markdown("</div></div>", unsafe_allow_html=True)

    health_columns = [name for name in ("network.packet_errors_in", "network.packet_errors_out", "network.packet_drops_in", "network.packet_drops_out") if name in net_frame]
    st.markdown(
        """
        <div class="glass-card">
            <div class="glass-card-header">
                <div class="glass-card-icon">⚠️</div>
                <div class="glass-card-title">Packet Health</div>
            </div>
            <div class="glass-card-body">
        """,
        unsafe_allow_html=True,
    )
    if health_columns:
        health_frame = net_frame[health_columns].rename(columns={
            "network.packet_errors_in": "Errors in",
            "network.packet_errors_out": "Errors out",
            "network.packet_drops_in": "Drops in",
            "network.packet_drops_out": "Drops out",
        })
        st.line_chart(health_frame, height=220)
    else:
        st.caption("Packet error/drop counters require newer collector samples.")
    st.markdown("</div></div>", unsafe_allow_html=True)


@st.fragment(run_every=2.0)
def live_processes() -> None:
    process_data = get_json("/processes/top?limit=30")
    if not isinstance(process_data, dict) or not process_data.get("items"):
        st.markdown(
            """
            <div class="glass-card">
                <div class="empty-state">
                    <div class="empty-state-icon">⚙️</div>
                    <h3 style="color: var(--text); margin: 0 0 0.5rem 0;">No process data</h3>
                    <p style="color: var(--text-muted); margin: 0;">Process telemetry will appear once the collector is running.</p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    process_frame = pd.DataFrame(process_data["items"])
    process_frame = process_frame.sort_values("cpu_percent", ascending=False)

    st.markdown(
        """
        <div class="glass-card">
            <div class="glass-card-header">
                <div class="glass-card-icon">⚙️</div>
                <div class="glass-card-title">Top CPU Consumers</div>
            </div>
            <div class="glass-card-body">
        """,
        unsafe_allow_html=True,
    )
    st.bar_chart(process_frame.set_index("name")[["cpu_percent"]], height=300)
    st.dataframe(process_frame, use_container_width=True, hide_index=True)
    st.markdown("</div></div>", unsafe_allow_html=True)


@st.fragment(run_every=2.0)
def live_anomalies() -> None:
    st.markdown(
        """
        <div class="glass-card">
            <div class="glass-card-header">
                <div class="glass-card-icon">🧪</div>
                <div class="glass-card-title">Controlled Anomaly Lab</div>
            </div>
            <div class="glass-card-body">
        """,
        unsafe_allow_html=True,
    )
    demo = st.columns([1, 1, 1, 2])
    severity = demo[0].selectbox("Spike severity", ["low", "medium", "high", "critical"], index=3)
    sample_count = demo[1].number_input("Samples", min_value=1, max_value=100, value=12, step=1)
    if demo[2].button("Inject demo spike", type="primary", use_container_width=True):
        response = post_json("/demo/spike", {"severity": severity, "samples": int(sample_count)})
        if response and response.ok:
            st.success(f"Injected {sample_count} controlled {severity} samples")
        else:
            st.error("Failed to inject demo spike")
    demo[3].caption("Demo data is clearly labeled and immediately visible in anomaly history. It does not alter your host.")
    st.markdown("</div></div>", unsafe_allow_html=True)

    frame = load_history(1000)
    if frame.empty:
        st.markdown(
            """
            <div class="glass-card">
                <div class="empty-state">
                    <div class="empty-state-icon">🔍</div>
                    <h3 style="color: var(--text); margin: 0 0 0.5rem 0;">No historical samples</h3>
                    <p style="color: var(--text-muted); margin: 0;">Anomaly analysis requires metric history.</p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    scored = frame.copy()
    flags = pd.Series(False, index=scored.index)
    reasons: list[str] = []
    dimensions = {
        "cpu_percent": "CPU deviation",
        "memory.percent": "Memory deviation",
        "network.sent_bytes_per_second": "Network sent deviation",
        "network.recv_bytes_per_second": "Network received deviation",
        "process_count": "Process-count deviation",
    }
    for column, reason in dimensions.items():
        if column not in scored:
            continue
        values = pd.to_numeric(scored[column], errors="coerce")
        median = values.median()
        mad = (values - median).abs().median()
        threshold = median + 3.5 * mad if mad > 0 else values.quantile(0.995)
        column_flag = values > threshold
        flags |= column_flag.fillna(False)
        if column_flag.any():
            reasons.append(reason)

    if "synthetic_label" in scored:
        synthetic = pd.to_numeric(scored["synthetic_label"], errors="coerce").fillna(0).eq(1)
        flags |= synthetic
        if synthetic.any():
            reasons.append("Controlled synthetic spike")

    scored["is_anomaly"] = flags
    anomalies_only = scored[flags]

    col1, col2, col3 = st.columns(3)
    col1.metric("Samples analyzed", len(scored))
    col2.metric("Observed deviations", len(anomalies_only))
    rate = 100 * len(anomalies_only) / len(scored) if len(scored) > 0 else 0
    col3.metric("Deviation rate", f"{rate:.2f}%")
    st.caption("Deviation detection is observed statistical behavior, not a probability.")

    if reasons:
        st.markdown(
            f'<div class="badge badge-high">Triggered dimensions: {" · ".join(sorted(set(reasons)))}</div>',
            unsafe_allow_html=True,
        )

    chart = pd.DataFrame({
        "timestamp": scored["timestamp"],
        "CPU %": pd.to_numeric(scored.get("cpu_percent", 0), errors="coerce"),
        "Memory %": pd.to_numeric(scored.get("memory.percent", 0), errors="coerce"),
    }) if "timestamp" in scored else pd.DataFrame()
    if not chart.empty:
        st.markdown(
            """
            <div class="glass-card">
                <div class="glass-card-header">
                    <div class="glass-card-icon">📊</div>
                    <div class="glass-card-title">Anomaly Timeline</div>
                </div>
                <div class="glass-card-body">
            """,
            unsafe_allow_html=True,
        )
        st.line_chart(chart.set_index("timestamp")[["CPU %", "Memory %"]], height=280)
        st.markdown("</div></div>", unsafe_allow_html=True)

    if not anomalies_only.empty:
        display_columns = [name for name in ("timestamp", "host_id", "cpu_percent", "memory.percent", "process_count", "network.sent_bytes_per_second", "network.recv_bytes_per_second", "synthetic_label") if name in anomalies_only]
        st.markdown(
            """
            <div class="glass-card">
                <div class="glass-card-header">
                    <div class="glass-card-icon">📋</div>
                    <div class="glass-card-title">Deviation Details</div>
                </div>
                <div class="glass-card-body">
            """,
            unsafe_allow_html=True,
        )
        st.dataframe(anomalies_only[display_columns].sort_values("timestamp", ascending=False), use_container_width=True, hide_index=True)
        st.markdown("</div></div>", unsafe_allow_html=True)
    else:
        st.markdown(
            '<div class="badge badge-low">No threshold-based resource deviations detected</div>',
            unsafe_allow_html=True,
        )


@st.fragment(run_every=2.0)
def live_alerts() -> None:
    st.markdown(
        """
        <div class="glass-card">
            <div class="glass-card-header">
                <div class="glass-card-icon">𚚒</div>
                <div class="glass-card-title">Alert Center</div>
            </div>
            <div class="glass-card-body">
        """,
        unsafe_allow_html=True,
    )
    test_columns = st.columns(4)
    for column, severity in zip(test_columns, ("low", "medium", "high", "critical")):
        if column.button(f"Create {severity} test alert", use_container_width=True, key=f"test-{severity}"):
            response = post_json("/alerts/test", {"severity": severity})
            if response and response.ok:
                body = response.json()
                st.success(f"{severity.title()} test alert created") if body.get("created") else st.warning(body.get("reason", "Alert not created"))
            else:
                st.error("Unable to contact the alert service")

    alert_data = get_json("/alerts?limit=100")
    if not isinstance(alert_data, dict):
        st.error("Unable to contact the alert service.")
        st.markdown("</div></div>", unsafe_allow_html=True)
        return

    alert_frame = pd.DataFrame(alert_data.get("items", []))
    if alert_frame.empty:
        st.markdown(
            '<div class="badge badge-low">No generated alerts are currently recorded.</div>',
            unsafe_allow_html=True,
        )
        st.markdown("</div></div>", unsafe_allow_html=True)
        return

    if "severity" in alert_frame:
        st.bar_chart(alert_frame["severity"].value_counts(), height=220)

    st.dataframe(alert_frame, use_container_width=True, hide_index=True)

    alert_id = st.selectbox("Alert ID", alert_frame["alert_id"], key="live-alert-select")
    if st.button("Acknowledge selected alert", key="live-alert-ack"):
        response = post_json("/alerts/acknowledge", {"alert_id": alert_id})
        if response and response.ok:
            st.success("Alert acknowledged")
        else:
            st.error(response.text if response else "Request failed")

    st.markdown("</div></div>", unsafe_allow_html=True)


@st.fragment(run_every=2.0)
def live_pipeline() -> None:
    pipeline = get_json("/pipeline/status")
    model = get_json("/model/status")
    dl_model = get_json("/model/dl-status")

    st.markdown(
        """
        <div class="glass-card">
            <div class="glass-card-header">
                <div class="glass-card-icon">🔧</div>
                <div class="glass-card-title">Pipeline Health</div>
            </div>
            <div class="glass-card-body">
        """,
        unsafe_allow_html=True,
    )
    col1, col2, col3 = st.columns(3)
    with col1:
        collector_active = isinstance(pipeline, dict) and pipeline.get("collector")
        st.markdown(status_pill("Collector", collector_active), unsafe_allow_html=True)
        if isinstance(pipeline, dict):
            st.caption(f"Latest: {pipeline.get('latest_metrics_timestamp', '—')}")
    with col2:
        model_trained = isinstance(model, dict) and model.get("status") == "trained"
        st.markdown(status_pill("Anomaly Model", model_trained), unsafe_allow_html=True)
        if isinstance(model, dict):
            st.caption(model.get("status", "not_trained").replace("_", " ").title())
    with col3:
        dl_trained = isinstance(dl_model, dict) and dl_model.get("status") == "trained"
        st.markdown(status_pill("DL Model", dl_trained), unsafe_allow_html=True)
        if isinstance(dl_model, dict):
            st.caption(f"Threshold: {dl_model.get('threshold', '—')}")

    st.markdown(
        """
        <div class="glass-card-header" style="margin-top: 1rem;">
            <div class="glass-card-title">Pipeline Details</div>
        </div>
        <div class="glass-card-body">
        """,
        unsafe_allow_html=True,
    )
    if isinstance(pipeline, dict):
        st.json(pipeline, expanded=False)
    else:
        st.info("Pipeline status unavailable.")
    st.markdown("</div></div>", unsafe_allow_html=True)


# ── Main Layout ──────────────────────────────────────────────────────────────

latest = get_json("/metrics/latest")
pipeline = get_json("/pipeline/status")
host_name = latest.get("hostname", latest.get("host_id", "Unknown")) if isinstance(latest, dict) else "Unknown"
collector_active = isinstance(pipeline, dict) and pipeline.get("collector")

st.markdown(
    f"""
    <div class="sentinel-header">
        <div class="sentinel-brand">
            <div class="sentinel-logo">◉</div>
            <div>
                <div class="sentinel-title">SENTINEL Command Center</div>
                <div class="sentinel-subtitle">Real-time system telemetry &amp; anomaly monitoring</div>
            </div>
        </div>
        <div class="sentinel-status-row" style="gap: 1.5rem;">
            {status_pill(f"Host: {host_name}", True)}
            {status_pill("Collector", collector_active)}
            {status_pill("Anomaly Model", isinstance(get_json("/model/status"), dict) and get_json("/model/status").get("status") == "trained")}
            {status_pill("DL Model", isinstance(get_json("/model/dl-status"), dict) and get_json("/model/dl-status").get("status") == "trained")}
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

overview, network, processes, anomalies, alerts, pipeline_tab, dl_anomalies = st.tabs([
    "Overview", "Network Behavior", "Processes", "Anomaly Analysis", "Alert Center", "Pipeline Health", "DL Anomalies"
])


def zscore_anomaly(values: list[float], threshold: float = 2.5) -> tuple[bool, float, float]:
    """
    Detect anomalies using z-score.

    Args:
        values: List of numeric values
        threshold: Z-score threshold for anomaly detection

    Returns:
        Tuple of (is_anomaly, z_score, mean)
    """
    import math

    if len(values) < 2:
        return False, 0.0, sum(values) / len(values) if values else 0.0

    mean = sum(values) / len(values)
    variance = sum((x - mean) ** 2 for x in values) / len(values)
    std = math.sqrt(variance) if variance > 0 else 0.0

    if std == 0:
        return False, 0.0, mean

    latest = values[-1]
    z = (latest - mean) / std
    is_anomaly = abs(z) > threshold

    return is_anomaly, abs(z), mean


def safe_text(text: str | None) -> str:
    """
    Escape HTML special characters in text.

    Args:
        text: Text to escape, can be None

    Returns:
        Escaped text, or 'N/A' if None
    """
    if text is None:
        return "N/A"

    escaped = str(text)
    escaped = escaped.replace("&", "&")
    escaped = escaped.replace("<", "<")
    escaped = escaped.replace(">", ">")
    escaped = escaped.replace('"', '"')
    escaped = escaped.replace("'", "'")

    return escaped


def severity_badge(severity: str) -> str:
    """
    Generate a severity badge class string.

    Args:
        severity: Severity level (low, medium, high, critical)

    Returns:
        Badge class string
    """
    severity_map = {
        'low': ('badge-low', 'LOW'),
        'medium': ('badge-medium', 'MEDIUM'),
        'high': ('badge-high', 'HIGH'),
        'critical': ('badge-critical', 'CRITICAL'),
    }

    lower_sev = severity.lower()
    if lower_sev in severity_map:
        cls, text = severity_map[lower_sev]
        return f"badge-{cls} {text}"

    # Default for unknown severities
    return f"badge-unknown {severity.upper()}"

with overview:
    live_overview()
with network:
    live_network()
with processes:
    live_processes()
with anomalies:
    live_anomalies()
with alerts:
    live_alerts()

@st.fragment(run_every=2.0)
def live_dl_anomalies() -> None:
    st.markdown(
        """
        <div class="glass-card">
            <div class="glass-card-header">
                <div class="glass-card-icon">M-pM-^_M-^TM-'</div>
                <div class="glass-card-title">Deep Learning Anomaly Detection</div>
            </div>
            <div class="glass-card-body">
        """,
        unsafe_allow_html=True,
    )
    dl_model = get_json("/model/dl-status")
    if not isinstance(dl_model, dict) or dl_model.get("status") != "trained":
        st.info("Deep learning model not yet trained. Train the autoencoder using the scripts/run_training.py script.")
        st.markdown("</div></div>", unsafe_allow_html=True)
        return

    threshold = dl_model.get("threshold", 0.0)
    st.caption(f"Model threshold: {threshold:.4f} (99th percentile of validation reconstruction error)")

    # Get latest metrics and evaluate
    latest = get_json("/metrics/latest")
    if not isinstance(latest, dict):
        st.markdown("<p>Waiting for telemetry data...</p>", unsafe_allow_html=True)
        st.markdown("</div></div>", unsafe_allow_html=True)
        return

    # DL anomaly assessment
    dl_score = dl_anomaly_score(latest)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("CPU Usage", f"{latest.get('cpu_percent', 0):.1f}%")
    with col2:
        mem = float(latest.get("memory", {}).get("percent", 0) or 0)
        st.metric("Memory Usage", f"{mem:.1f}%")
    with col3:
        net = latest.get("network", {})
        sent = float(net.get("sent_bytes_per_second", 0) or 0)
        recv = float(net.get("recv_bytes_per_second", 0) or 0)
        bandwidth = (sent + recv) / 1048576
        st.metric("Network Bandwidth", f"{bandwidth:.2f} MiB/s")

    # DL anomaly assessment
    if dl_score is not None:
        rec_error = dl_score.get("reconstruction_error", 0)
        is_anomaly = rec_error > threshold
        if is_anomaly:
            st.markdown(
                '<div class="badge badge-critical">DL ANOMALY</div>',
                unsafe_allow_html=True,
            )
        st.caption(f"Reconstruction error: {rec_error:.4f} > threshold: {threshold:.4f}")
        if is_anomaly:
            st.error(
                f"Autoencoder detected anomaly! "
                f"Reconstruction error ({rec_error:.4f}) exceeds threshold ({threshold:.4f}). "
                f"This indicates the system behavior deviates from learned normal patterns."
            )
    else:
        st.caption("DL anomaly computation unavailable - using statistical thresholds")

    # Show recent historical anomalies
    frame = load_history(500)
    if not frame.empty and "synthetic_label" in frame.columns:
        synthetic_anomalies = frame[frame["synthetic_label"] == 1]
        st.caption(f"Historical synthetic anomalies: {len(synthetic_anomalies)} out of {len(frame)} samples")

    st.markdown("</div></div>", unsafe_allow_html=True)


with overview:
    live_overview()
with network:
    live_network()
with processes:
    live_processes()
with anomalies:
    live_anomalies()
with alerts:
    live_alerts()
with pipeline_tab:
    live_pipeline()
    live_dl_anomalies()
with dl_anomalies:
    live_dl_anomalies()

def zscore_anomaly(values: list[float], threshold: float = 2.0) -> tuple[bool, float, float]:
    """Detect anomaly using z-score method.
    
    Returns:
        (is_anomaly, z_score, mean)
    """
    import math
    if not values or len(values) < 2:
        return False, 0.0, 0.0
    mean = sum(values) / len(values)
    variance = sum((x - mean) ** 2 for x in values) / len(values)
    std = math.sqrt(variance) if variance > 0 else 0.0
    if std == 0:
        return False, 0.0, mean
    latest = values[-1] if values else 0
    z = (latest - mean) / std
    is_anom = abs(z) > threshold
    return is_anom, z, mean


def safe_text(text: str | None) -> str:
    """Escape HTML special characters in text, return 'N/A' for None."""
    if text is None:
        return "N/A"
    import html
    return html.escape(text)


def status_pill(text: str, is_active: bool) -> str:
    """Create a status pill HTML element."""
    cls = "status-pill active" if is_active else "status-pill inactive"
    return f'<span class="{cls}">{text}</span>'


def severity_badge(severity: str) -> str:
    """Create a severity badge HTML element."""
    severity = severity.lower()
    mapping = {
        "low": "badge-low",
        "medium": "badge-medium",
        "high": "badge-high",
        "critical": "badge-critical",
    }
    cls = mapping.get(severity, "badge-high")
    return f'<span class="badge-{cls}">{severity.upper()}</span>'

def dl_status() -> dict[str, Any]:
    """Get deep learning autoencoder model status from API."""
    return get_json("/model/dl-status")


def dl_anomaly_score(event: dict[str, Any]) -> dict[str, Any] | None:
    """Compute DL anomaly score for a single event via API."""
    try:
        resp = requests.post(API_URL + "/alerts/evaluate", json={"event": event}, timeout=5)
        if resp and resp.ok:
            return resp.json()
    except requests.RequestException:
        pass
    return None