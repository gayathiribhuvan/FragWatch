"""
🧠 FragWatch — OS Memory Fragmentation Monitor
An intelligent memory allocation simulator with predictive analytics.

Run with: streamlit run app.py
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from allocator import MemoryAllocator
from intelligence import FragWatchIntelligence

# ─── Page Config ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="FragWatch",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&family=Space+Grotesk:wght@400;600;700&display=swap');

    :root {
        --bg: #0D0F14; --surface: #161922; --border: #242836;
        --accent: #00D4FF; --accent2: #7C3AED;
        --green: #00FF94; --red: #FF4757; --yellow: #FFD700;
        --text: #E2E8F0; --muted: #64748B;
    }
    html, body, [data-testid="stAppViewContainer"] {
        background-color: var(--bg) !important;
        color: var(--text) !important;
        font-family: 'Space Grotesk', sans-serif;
    }
    [data-testid="stSidebar"] {
        background-color: var(--surface) !important;
        border-right: 1px solid var(--border);
    }
    .stButton > button {
        background: linear-gradient(135deg, var(--accent2), #9F67FF);
        color: white; border: none; border-radius: 8px;
        font-family: 'Space Grotesk', sans-serif; font-weight: 600;
        padding: 0.5rem 1.2rem; transition: all 0.2s; width: 100%;
    }
    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 20px rgba(124,58,237,0.5);
    }
    .metric-card {
        background: var(--surface); border: 1px solid var(--border);
        border-radius: 12px; padding: 1rem 1.2rem; text-align: center;
    }
    .metric-value { font-size: 2rem; font-weight: 700; font-family: 'JetBrains Mono', monospace; }
    .metric-label { font-size: 0.75rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.1em; margin-top: 4px; }
    .intel-card {
        background: var(--surface); border: 1px solid var(--border);
        border-radius: 14px; padding: 1.2rem 1.4rem; margin-bottom: 12px;
        position: relative; overflow: hidden;
    }
    .intel-card::before {
        content: ''; position: absolute; top: 0; left: 0;
        width: 4px; height: 100%; border-radius: 14px 0 0 14px;
    }
    .intel-card.safe::before    { background: #00FF94; }
    .intel-card.warning::before { background: #FFD700; }
    .intel-card.critical::before{ background: #FF4757; }
    .intel-card.info::before    { background: #00D4FF; }
    .intel-title { font-size: 0.7rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.12em; color: var(--muted); margin-bottom: 6px; }
    .intel-value { font-size: 1.4rem; font-weight: 700; font-family: 'JetBrains Mono', monospace; margin-bottom: 4px; }
    .intel-body  { font-size: 0.82rem; color: #94A3B8; line-height: 1.5; }
    .confidence-bar-bg   { background: var(--border); border-radius: 4px; height: 6px; margin-top: 8px; overflow: hidden; }
    .confidence-bar-fill { height: 100%; border-radius: 4px; background: linear-gradient(90deg, var(--accent2), var(--accent)); }
    .strategy-pill { display: inline-block; padding: 3px 12px; border-radius: 20px; font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em; }
    .pill-first { background: rgba(0,212,255,0.15); color: #00D4FF; border: 1px solid #00D4FF44; }
    .pill-best  { background: rgba(0,255,148,0.15); color: #00FF94; border: 1px solid #00FF9444; }
    .pill-worst { background: rgba(255,71,87,0.15);  color: #FF4757; border: 1px solid #FF475744; }
    .pill-next  { background: rgba(255,215,0,0.15);  color: #FFD700; border: 1px solid #FFD70044; }
    .log-entry { font-family: 'JetBrains Mono', monospace; font-size: 0.78rem; padding: 6px 10px; border-radius: 6px; margin-bottom: 4px; border-left: 3px solid; }
    .log-success { background: rgba(0,255,148,0.08); border-color: #00FF94; }
    .log-fail    { background: rgba(255,71,87,0.08);  border-color: #FF4757; }
    .log-free    { background: rgba(0,212,255,0.08);  border-color: #00D4FF; }
    .log-info    { background: rgba(255,215,0,0.08);  border-color: #FFD700; }
    .section-header { font-size: 0.7rem; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: 0.12em; margin-bottom: 8px; margin-top: 16px; }
    div[data-testid="stExpander"] { background: var(--surface); border: 1px solid var(--border); border-radius: 10px; }
    h1, h2, h3 { font-family: 'Space Grotesk', sans-serif !important; }
</style>
""", unsafe_allow_html=True)


# ─── Session State ────────────────────────────────────────────────────────────
if "allocator"   not in st.session_state:
    st.session_state.allocator   = MemoryAllocator(total_memory=1024)
if "intelligence" not in st.session_state:
    st.session_state.intelligence = FragWatchIntelligence()
if "auto_compact" not in st.session_state:
    st.session_state.auto_compact = True


def get_allocator() -> MemoryAllocator:   return st.session_state.allocator
def get_intel()     -> FragWatchIntelligence: return st.session_state.intelligence


def strategy_pill(s: str) -> str:
    cls = {"first_fit":"pill-first","best_fit":"pill-best","worst_fit":"pill-worst","next_fit":"pill-next"}.get(s,"pill-first")
    return f'<span class="strategy-pill {cls}">{s.replace("_"," ").title()}</span>'


# ─── Memory Map ───────────────────────────────────────────────────────────────
def render_memory_map(allocator):
    fig = go.Figure()
    for block in allocator.blocks:
        color  = block.color if not block.is_free else "#1E2433"
        border = "#3A4560"   if block.is_free     else block.color
        label  = "FREE"      if block.is_free     else f"{block.process_name}<br>{block.process_id}"
        hover  = (f"{'FREE' if block.is_free else block.process_name}<br>"
                  f"Start:{block.start}KB End:{block.end}KB Size:{block.size}KB")
        fig.add_trace(go.Bar(
            x=[block.size], y=["Memory"], base=[block.start], orientation="h",
            marker=dict(color=color, line=dict(color=border, width=1.5),
                        opacity=0.9 if not block.is_free else 0.4),
            text=label if block.size > 30 else "",
            textposition="inside", textfont=dict(size=10, color="white", family="JetBrains Mono"),
            hovertext=hover, hoverinfo="text", showlegend=False,
        ))
    fig.update_layout(
        barmode="stack", height=110, margin=dict(l=0,r=0,t=6,b=28),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(range=[0, allocator.total_memory], title="Memory Address (KB)",
                   title_font=dict(size=11,color="#64748B"),
                   tickfont=dict(size=10,color="#64748B",family="JetBrains Mono"),
                   gridcolor="#1E2433", showgrid=True),
        yaxis=dict(visible=False), font=dict(color="#E2E8F0"),
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def render_gauge(value, title, thresholds=None):
    if thresholds is None:
        thresholds = [(33,"#00FF94"),(66,"#FFD700"),(100,"#FF4757")]
    bar_color = thresholds[-1][1]
    for t, c in thresholds:
        if value <= t: bar_color = c; break
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=value,
        number={"suffix":"%","font":{"size":26,"family":"JetBrains Mono","color":bar_color}},
        gauge={
            "axis":{"range":[0,100],"tickwidth":1,"tickcolor":"#3A4560","tickfont":{"color":"#64748B","size":9}},
            "bar":{"color":bar_color,"thickness":0.25},
            "bgcolor":"#161922","borderwidth":0,
            "steps":[{"range":[0,33],"color":"rgba(0,255,148,0.08)"},
                     {"range":[33,66],"color":"rgba(255,215,0,0.08)"},
                     {"range":[66,100],"color":"rgba(255,71,87,0.08)"}],
            "threshold":{"line":{"color":bar_color,"width":3},"value":value},
        },
    ))
    fig.update_layout(
        height=170, margin=dict(l=20,r=20,t=30,b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        title=dict(text=title, font=dict(size=12,color="#64748B"), x=0.5),
        font=dict(color="#E2E8F0"),
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


# ─── Intelligence Panel ───────────────────────────────────────────────────────
def render_intelligence(allocator, intel, snap):
    analysis = intel.full_analysis(
        history=allocator.history,
        current_frag=snap["fragmentation"],
        free_memory=snap["free_memory"],
        total_memory=snap["total_memory"],
        num_free_blocks=snap["num_free_blocks"],
    )
    rec  = analysis["recommendation"]
    fore = analysis["forecast"]
    comp = analysis["compaction"]

    st.markdown("## 🤖 FragWatch Intelligence")
    st.caption("Live analysis powered by your session's allocation patterns — no external dataset needed.")
    st.markdown("---")

    col1, col2, col3 = st.columns(3)

    # ── 1. Strategy Recommender ───────────────────────────────────────────────
    with col1:
        st.markdown("### 🎯 Strategy Recommender")
        n_allocs = len([h for h in allocator.history if h["operation"] == "ALLOCATE"])
        wl_labels = {
            "uniform_small":"Uniform Small","uniform_large":"Uniform Large",
            "high_variance":"High Variance","churn_heavy":"Churn Heavy",
            "sequential":"Sequential Burst","mixed":"Mixed","unknown":"Insufficient Data",
        }
        rec_color = {"first_fit":"#00D4FF","best_fit":"#00FF94","worst_fit":"#FF4757","next_fit":"#FFD700"}.get(rec.strategy,"#00D4FF")
        conf_pct  = int(rec.confidence * 100)

        st.markdown(f"""
        <div class="intel-card info">
            <div class="intel-title">Detected Workload</div>
            <div class="intel-value" style="color:#00D4FF">{wl_labels.get(rec.workload_type, rec.workload_type)}</div>
            <div class="intel-body">Analyzed {n_allocs} allocation operations</div>
        </div>
        <div class="intel-card info">
            <div class="intel-title">Recommended Strategy</div>
            <div class="intel-value" style="color:{rec_color}">{rec.strategy.replace('_',' ').title()}</div>
            <div class="intel-body">{rec.reason}</div>
            <div class="confidence-bar-bg">
                <div class="confidence-bar-fill" style="width:{conf_pct}%"></div>
            </div>
            <div style="font-size:0.7rem;color:var(--muted);margin-top:4px">Confidence: {conf_pct}%</div>
        </div>
        """, unsafe_allow_html=True)

        # Score chart
        scores = rec.scores
        fig = go.Figure(go.Bar(
            x=list(scores.values()),
            y=[s.replace("_"," ").title() for s in scores.keys()],
            orientation="h",
            marker=dict(color=["#00D4FF","#00FF94","#FF4757","#FFD700"],
                        opacity=[1.0 if k==rec.strategy else 0.35 for k in scores.keys()]),
            text=[f"{v:.2f}" for v in scores.values()],
            textposition="outside",
            textfont=dict(size=10, color="#94A3B8", family="JetBrains Mono"),
        ))
        fig.update_layout(
            height=160, margin=dict(l=10,r=40,t=24,b=8),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(range=[0,1.15], visible=False),
            yaxis=dict(tickfont=dict(size=10, color="#94A3B8")),
            font=dict(color="#E2E8F0"),
            title=dict(text="Strategy Fitness Scores", font=dict(size=11,color="#64748B")),
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    # ── 2. Fragmentation Predictor ────────────────────────────────────────────
    with col2:
        st.markdown("### 📉 Fragmentation Forecast")

        if fore is None:
            st.markdown("""
            <div class="intel-card info">
                <div class="intel-title">Warming Up</div>
                <div class="intel-value" style="color:#64748B">Need 3+ ops</div>
                <div class="intel-body">Keep allocating — the predictor will activate after a few operations.</div>
            </div>""", unsafe_allow_html=True)
        else:
            trend_icons  = {"rising_fast":"🔺🔺","rising":"🔺","stable":"➡️","falling":"🔻","falling_fast":"🔻🔻"}
            warn_colors  = {"safe":"#00FF94","warning":"#FFD700","critical":"#FF4757"}
            warn_color   = warn_colors.get(fore.warning_level, "#00D4FF")
            crit_msg     = (f"Critical in {fore.steps_to_critical} ops" if fore.steps_to_critical != -1
                            else "Won't reach critical at this rate")

            st.markdown(f"""
            <div class="intel-card {fore.warning_level}">
                <div class="intel-title">Current Frag → Trend</div>
                <div class="intel-value" style="color:{warn_color}">
                    {fore.current_frag}% {trend_icons.get(fore.trend,"➡️")}
                </div>
                <div class="intel-body">
                    Rate: {fore.slope:+.2f}% per operation<br>{crit_msg}
                </div>
            </div>""", unsafe_allow_html=True)

            # Forecast line chart
            steps  = list(range(1, len(fore.predicted_frag)+1))
            colors = ["#FF4757" if v>=70 else "#FFD700" if v>=45 else "#00FF94" for v in fore.predicted_frag]
            fig_f  = go.Figure()
            fig_f.add_hline(y=70, line_dash="dash", line_color="rgba(255,71,87,0.27)", line_width=1)
            fig_f.add_hline(y=45, line_dash="dash", line_color="rgba(255,215,0,0.27)", line_width=1)
            fig_f.add_trace(go.Scatter(x=[0], y=[fore.current_frag], mode="markers",
                                        marker=dict(size=10, color=warn_color), showlegend=False))
            fig_f.add_trace(go.Scatter(x=steps, y=fore.predicted_frag,
                                        mode="lines+markers",
                                        line=dict(color="#7C3AED", width=2, dash="dot"),
                                        marker=dict(size=6, color=colors), showlegend=False))
            fig_f.update_layout(
                height=200, margin=dict(l=10,r=10,t=28,b=20),
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                xaxis=dict(title="Next N Ops", gridcolor="#1E2433",
                           tickfont=dict(size=9,color="#64748B")),
                yaxis=dict(range=[0,105], title="Frag %", gridcolor="#1E2433",
                           tickfont=dict(size=9,color="#64748B")),
                font=dict(color="#E2E8F0"),
                title=dict(text="Predicted Fragmentation", font=dict(size=11,color="#64748B")),
            )
            st.plotly_chart(fig_f, use_container_width=True, config={"displayModeBar": False})

            # History sparkline
            frag_hist = [h["frag_after"] for h in allocator.history if "frag_after" in h]
            if len(frag_hist) >= 2:
                fig_h = go.Figure(go.Scatter(
                    x=list(range(len(frag_hist))), y=frag_hist,
                    fill="tozeroy", fillcolor="rgba(124,58,237,0.1)",
                    line=dict(color="#7C3AED", width=1.5), mode="lines",
                ))
                fig_h.update_layout(
                    height=80, margin=dict(l=0,r=0,t=18,b=0),
                    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                    xaxis=dict(visible=False), yaxis=dict(range=[0,100],visible=False),
                    title=dict(text="Fragmentation History", font=dict(size=10,color="#64748B")),
                )
                st.plotly_chart(fig_h, use_container_width=True, config={"displayModeBar": False})

    # ── 3. Auto-Compaction Engine ─────────────────────────────────────────────
    with col3:
        st.markdown("### 🔧 Auto-Compaction Engine")

        auto_on = st.toggle("Enable Smart Alerts", value=st.session_state.auto_compact, key="auto_tog")
        st.session_state.auto_compact = auto_on

        urg_colors = {"none":"#00FF94","soon":"#FFD700","now":"#FF4757"}
        urg_icons  = {"none":"✅","soon":"⚠️","now":"🚨"}
        urg_labels = {"none":"HEALTHY","soon":"MONITOR","now":"COMPACT NOW"}

        st.markdown(f"""
        <div class="intel-card {'critical' if comp.urgency=='now' else 'warning' if comp.urgency=='soon' else 'safe'}">
            <div class="intel-title">Compaction Status</div>
            <div class="intel-value" style="color:{urg_colors[comp.urgency]}">
                {urg_icons[comp.urgency]} {urg_labels[comp.urgency]}
            </div>
            <div class="intel-body">{comp.reason}</div>
        </div>""", unsafe_allow_html=True)

        if fore:
            pred5       = fore.predicted_frag[4] if len(fore.predicted_frag) > 4 else snap["fragmentation"]
            delta       = pred5 - snap["fragmentation"]
            delta_str   = f"+{delta:.1f}%" if delta > 0 else f"{delta:.1f}%"
            delta_color = "#FF4757" if delta > 10 else "#FFD700" if delta > 3 else "#00FF94"
            largest_free = max((b.size for b in allocator.blocks if b.is_free), default=0)

            st.markdown(f"""
            <div class="intel-card info">
                <div class="intel-title">In 5 Ops (without compaction)</div>
                <div class="intel-value" style="color:{delta_color}">{pred5:.1f}% <span style="font-size:1rem">({delta_str})</span></div>
                <div class="intel-body">
                    Free blocks: <b>{snap['num_free_blocks']}</b> &nbsp;|&nbsp;
                    Largest free: <b>{largest_free}KB</b>
                </div>
            </div>""", unsafe_allow_html=True)

        if auto_on and comp.should_compact:
            btn_lbl = "🚨 Compact Now (Recommended)" if comp.urgency == "now" else "⚠️ Compact (Suggested)"
            if st.button(btn_lbl, key="intel_cmp"):
                st.success(allocator.compact())
                st.rerun()
        elif auto_on:
            st.markdown('<div style="text-align:center;padding:14px;color:#00FF94;font-family:JetBrains Mono,monospace;font-size:0.8rem">✅ Memory healthy<br>No compaction needed</div>', unsafe_allow_html=True)
        else:
            st.info("Smart alerts disabled.")

        st.markdown('<div class="section-header">⚙️ Alert Thresholds</div>', unsafe_allow_html=True)
        from intelligence import AutoCompactionEngine
        AutoCompactionEngine.WARNING_FRAG  = st.slider("Warn at (%)",  20, 60, 45, key="w_thresh")
        AutoCompactionEngine.CRITICAL_FRAG = st.slider("Critical at (%)", 50, 90, 70, key="c_thresh")


# ─── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🧠 FragWatch")
    st.markdown("*Intelligent Memory Allocator*")
    st.divider()

    st.markdown('<div class="section-header">⚙️ Strategy</div>', unsafe_allow_html=True)
    strategy = st.selectbox(
        "Strategy", ["first_fit","best_fit","worst_fit","next_fit"],
        format_func=lambda x: {"first_fit":"🔵 First Fit","best_fit":"🟢 Best Fit",
                                "worst_fit":"🔴 Worst Fit","next_fit":"🟡 Next Fit"}[x],
        label_visibility="collapsed",
    )
    st.caption({"first_fit":"Scans from start — first fitting block.",
                "best_fit": "Smallest sufficient block.",
                "worst_fit":"Largest block — big remainders.",
                "next_fit": "Resumes from last allocation point."}[strategy])
    st.divider()

    st.markdown('<div class="section-header">💾 Memory</div>', unsafe_allow_html=True)
    total_mem = st.select_slider("Total Memory (KB)", options=[256,512,1024,2048,4096], value=1024)
    if st.button("🔄 Reset Everything"):
        st.session_state.allocator   = MemoryAllocator(total_memory=total_mem)
        st.session_state.intelligence = FragWatchIntelligence()
        st.success("Reset!")
        st.rerun()
    st.divider()

    st.markdown('<div class="section-header">🎬 Demo Scenarios</div>', unsafe_allow_html=True)
    scenario = st.selectbox(
        "Scenario",
        ["fragmentation_demo","best_vs_worst","compaction_needed","oom_stress"],
        format_func=lambda x: {"fragmentation_demo":"🧩 Fragmentation Demo","best_vs_worst":"⚔️ Best vs Worst",
                                "compaction_needed":"🔧 Compaction Needed","oom_stress":"💥 Out of Memory"}[x],
        label_visibility="collapsed",
    )
    if st.button("▶️ Run Scenario"):
        st.session_state.allocator = MemoryAllocator(total_memory=total_mem)
        st.session_state.allocator.simulate_scenario(scenario, strategy)
        st.rerun()


# ─── Main ─────────────────────────────────────────────────────────────────────
allocator = get_allocator()
intel     = get_intel()
snap      = allocator.get_snapshot()

st.markdown(f"# 🧠 FragWatch &nbsp; {strategy_pill(strategy)}", unsafe_allow_html=True)
st.caption("OS Memory Fragmentation Monitor — Strategy Recommender · Fragmentation Predictor · Auto-Compaction")
st.markdown("---")

# Metrics
c1,c2,c3,c4,c5 = st.columns(5)
for col, val, label, color in [
    (c1, f"{snap['total_memory']} KB","Total Memory","#00D4FF"),
    (c2, f"{snap['used_memory']} KB", "Used Memory", "#FF6B6B"),
    (c3, f"{snap['free_memory']} KB", "Free Memory", "#00FF94"),
    (c4, f"{snap['num_allocated']}",  "Processes",   "#7C3AED"),
    (c5, f"{snap['num_free_blocks']}","Free Blocks",  "#FFD700"),
]:
    with col:
        st.markdown(f'<div class="metric-card"><div class="metric-value" style="color:{color}">{val}</div><div class="metric-label">{label}</div></div>', unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# Memory Map
st.markdown("### 📊 Memory Map")
render_memory_map(allocator)

# Controls + Gauges
left, right = st.columns([3,2])
with left:
    st.markdown("### ⚙️ Controls")
    t1, t2, t3 = st.tabs(["📥 Allocate","🗑️ Deallocate","🔧 Compact"])
    with t1:
        a1,a2 = st.columns(2)
        with a1: pname = st.text_input("Process Name", value="Chrome")
        with a2: psize = st.number_input("Size (KB)", min_value=1, max_value=snap["total_memory"], value=min(128,snap["total_memory"]))
        if st.button("📥 Allocate Memory"):
            ok, msg = allocator.allocate(psize, pname, strategy)
            st.success(msg) if ok else st.error(msg)
            st.rerun()
    with t2:
        procs = allocator.get_allocated_processes()
        if procs:
            opts = {f"{b.process_name} ({b.process_id}) — {b.size}KB": b.process_id for b in procs}
            sel  = st.selectbox("Select Process", list(opts.keys()))
            if st.button("🗑️ Free Memory"):
                ok, msg = allocator.deallocate(opts[sel])
                st.success(msg) if ok else st.error(msg)
                st.rerun()
        else:
            st.info("No processes allocated yet.")
    with t3:
        st.markdown("Moves all processes to start of memory, consolidating free space into one block at the end.")
        if snap["fragmentation"] > 0:
            st.warning(f"⚠️ Current fragmentation: **{snap['fragmentation']}%**")
        if st.button("🔧 Compact Memory"):
            st.success(allocator.compact())
            st.rerun()

with right:
    st.markdown("### 📈 Live Stats")
    g1,g2 = st.columns(2)
    with g1: render_gauge(snap["utilization"],    "Utilization",    [(50,"#00FF94"),(80,"#FFD700"),(100,"#FF4757")])
    with g2: render_gauge(snap["fragmentation"],  "Fragmentation",  [(33,"#00FF94"),(66,"#FFD700"),(100,"#FF4757")])
    s = snap["stats"]
    st.markdown(f"""
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:8px">
        <div class="metric-card"><div class="metric-value" style="color:#00FF94;font-size:1.4rem">{s['total_allocations']}</div><div class="metric-label">Allocations</div></div>
        <div class="metric-card"><div class="metric-value" style="color:#00D4FF;font-size:1.4rem">{s['total_deallocations']}</div><div class="metric-label">Frees</div></div>
        <div class="metric-card"><div class="metric-value" style="color:#FF4757;font-size:1.4rem">{s['failed_allocations']}</div><div class="metric-label">Failed</div></div>
        <div class="metric-card"><div class="metric-value" style="color:#FFD700;font-size:1.4rem">{s['compactions']}</div><div class="metric-label">Compactions</div></div>
    </div>""", unsafe_allow_html=True)

st.markdown("---")

# Intelligence
render_intelligence(allocator, intel, snap)
st.markdown("---")

# Block Table + Log
tc, lc = st.columns([3,2])
with tc:
    st.markdown("### 🗂️ Memory Block Table")
    rows = [{"Start":b.start,"End":b.end,"Size (KB)":b.size,
             "Status":"FREE" if b.is_free else "ALLOCATED",
             "Process":"—" if b.is_free else b.process_name,
             "PID":"—" if b.is_free else b.process_id}
            for b in allocator.blocks]
    styled = pd.DataFrame(rows).style.applymap(
        lambda v: "color:#00FF94" if v=="FREE" else ("color:#FF6B6B" if v=="ALLOCATED" else ""),
        subset=["Status"])
    st.dataframe(styled, use_container_width=True, hide_index=True, height=260)

with lc:
    st.markdown("### 📋 Operation Log")
    logs = list(reversed(allocator.history))
    if logs:
        html = ""
        for h in logs[:20]:
            m = h["message"]
            cls = "log-success" if "✅" in m else "log-fail" if "❌" in m else "log-free" if "🗑️" in m else "log-info"
            html += f'<div class="log-entry {cls}">[{h["timestamp"]}] {m}</div>'
        st.markdown(f'<div style="max-height:260px;overflow-y:auto">{html}</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="log-entry log-info">No operations yet. Start allocating!</div>', unsafe_allow_html=True)

st.markdown("---")

# Strategy Comparison
with st.expander("📊 Strategy Comparison — Same Workload, All 4 Strategies", expanded=False):
    workload = [("Chrome",200),("VSCode",150),("Slack",80),("Discord",60),("Terminal",40),("Spotify",90)]
    results  = []
    for strat in ["first_fit","best_fit","worst_fit","next_fit"]:
        tmp = MemoryAllocator(total_memory=1024)
        for name, size in workload: tmp.allocate(size, name, strat)
        for pid in ["P2","P4"]:     tmp.deallocate(pid)
        s = tmp.get_snapshot()
        results.append({"Strategy":strat.replace("_"," ").title(),
                         "Utilization (%)":s["utilization"],"Fragmentation (%)":s["fragmentation"],
                         "Free Blocks":s["num_free_blocks"],"Failed":s["stats"]["failed_allocations"]})
    df_cmp = pd.DataFrame(results)
    cc1, cc2 = st.columns(2)
    for col, y, title in [(cc1,"Utilization (%)","Utilization by Strategy"),(cc2,"Fragmentation (%)","Fragmentation by Strategy")]:
        with col:
            fig = px.bar(df_cmp, x="Strategy", y=y, color="Strategy",
                         color_discrete_sequence=["#00D4FF","#00FF94","#FF4757","#FFD700"], title=title)
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",
                               font=dict(color="#E2E8F0"),showlegend=False)
            fig.update_xaxes(gridcolor="#1E2433"); fig.update_yaxes(gridcolor="#1E2433")
            st.plotly_chart(fig, use_container_width=True)
    st.dataframe(df_cmp, use_container_width=True, hide_index=True)

st.markdown('<div style="text-align:center;color:#3A4560;font-size:0.72rem;padding:20px 0;font-family:JetBrains Mono,monospace">🧠 FragWatch &nbsp;|&nbsp; DSA Project &nbsp;|&nbsp; Strategy Recommender · Fragmentation Predictor · Auto-Compaction Engine</div>', unsafe_allow_html=True)
