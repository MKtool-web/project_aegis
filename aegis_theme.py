"""
Project Aegis V26.5 — Obsidian Dark Glass & 3D Tactical Core Theme Module
Drop this file next to app.py. Zero extra pip dependencies required
(uses built-in streamlit.components.v1 + Three.js r128 via CDN).
"""

import html
import json
import streamlit as st
import streamlit.components.v1 as components


def inject_aegis_theme() -> None:
    """Injects Obsidian Dark Glass CSS across the entire Streamlit app."""
    st.markdown(
        """
        <link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css" />
        <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700&display=swap" />
        <style>
        :root {
            --aegis-bg: #050811;
            --aegis-surface: rgba(13, 20, 38, 0.72);
            --aegis-surface-strong: rgba(15, 23, 42, 0.88);
            --aegis-border: rgba(56, 189, 248, 0.16);
            --aegis-border-hover: rgba(56, 189, 248, 0.42);
            --aegis-cyan: #38BDF8;
            --aegis-cyan-bright: #00E5FF;
            --aegis-indigo: #818CF8;
            --aegis-emerald: #10B981;
            --aegis-amber: #F59E0B;
            --aegis-crimson: #F43F5E;
            --aegis-text: #E2E8F0;
            --aegis-muted: #94A3B8;
        }

        /* 1. Root Atmospheric Obsidian Background + Subtle HUD Grid */
        .stApp,
        [data-testid="stAppViewContainer"] {
            background-color: var(--aegis-bg) !important;
            background-image:
                radial-gradient(ellipse 80% 50% at 18% -8%, rgba(56, 189, 248, 0.14), transparent 60%),
                radial-gradient(ellipse 65% 45% at 88% 8%, rgba(99, 102, 241, 0.12), transparent 58%),
                radial-gradient(ellipse 55% 40% at 50% 102%, rgba(16, 185, 129, 0.08), transparent 60%),
                linear-gradient(rgba(56, 189, 248, 0.03) 1px, transparent 1px),
                linear-gradient(90deg, rgba(56, 189, 248, 0.03) 1px, transparent 1px) !important;
            background-size: 100% 100%, 100% 100%, 100% 100%, 44px 44px, 44px 44px !important;
            background-attachment: fixed !important;
            color: var(--aegis-text) !important;
            font-family: 'Pretendard', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
        }

        /* Transparent top header bar */
        [data-testid="stHeader"] {
            background: rgba(5, 8, 17, 0.68) !important;
            backdrop-filter: blur(12px) !important;
            border-bottom: 1px solid rgba(56, 189, 248, 0.08) !important;
        }

        /* Main block spacing */
        .block-container {
            padding-top: 1.5rem !important;
            padding-bottom: 3rem !important;
        }

        /* 2. Typography */
        h1, h2, h3, h4, h5, h6 {
            color: #F8FAFC !important;
            font-family: 'Pretendard', sans-serif !important;
            letter-spacing: -0.02em !important;
        }
        p, span, label, li, .stMarkdown {
            color: var(--aegis-text);
        }
        [data-testid="stCaptionContainer"], small {
            color: var(--aegis-muted) !important;
        }
        hr {
            border-color: rgba(56, 189, 248, 0.12) !important;
            margin: 1.15rem 0 !important;
        }

        /* 3. Frosted Obsidian Sidebar */
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, rgba(8, 13, 26, 0.94) 0%, rgba(5, 8, 17, 0.97) 100%) !important;
            border-right: 1px solid rgba(56, 189, 248, 0.14) !important;
            backdrop-filter: blur(20px) !important;
        }
        [data-testid="stSidebar"] > div:first-child {
            background: transparent !important;
        }
        [data-testid="stSidebar"] [data-testid="stMetric"] {
            padding: 12px 14px !important;
            border-radius: 12px !important;
        }
        [data-testid="stSidebar"] [data-testid="stMetricValue"] {
            font-size: 1.25rem !important;
        }

        /* 4. Frosted Glass Metric Cards */
        [data-testid="stMetric"] {
            background: var(--aegis-surface) !important;
            border: 1px solid var(--aegis-border) !important;
            border-radius: 14px !important;
            padding: 16px 18px !important;
            backdrop-filter: blur(16px) !important;
            box-shadow: 0 8px 28px rgba(0, 0, 0, 0.35), inset 0 1px 0 rgba(255, 255, 255, 0.04) !important;
            transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease !important;
        }
        [data-testid="stMetric"]:hover {
            transform: translateY(-2px);
            border-color: var(--aegis-border-hover) !important;
            box-shadow: 0 12px 32px rgba(0, 0, 0, 0.45), 0 0 18px rgba(56, 189, 248, 0.12) !important;
        }
        [data-testid="stMetricLabel"] {
            color: var(--aegis-muted) !important;
            font-size: 0.82rem !important;
            font-weight: 500 !important;
            letter-spacing: 0.01em !important;
        }
        [data-testid="stMetricValue"] {
            color: #F8FAFC !important;
            font-family: 'JetBrains Mono', 'Pretendard', monospace !important;
            font-variant-numeric: tabular-nums !important;
            font-weight: 700 !important;
            letter-spacing: -0.02em !important;
        }
        [data-testid="stMetricDelta"] {
            font-family: 'JetBrains Mono', monospace !important;
            font-variant-numeric: tabular-nums !important;
            font-size: 0.82rem !important;
        }

        /* 5. Tactical Pill Tabs */
        [data-testid="stTabs"] [role="tablist"] {
            gap: 6px !important;
            background: rgba(11, 17, 32, 0.72) !important;
            border: 1px solid rgba(56, 189, 248, 0.14) !important;
            border-radius: 14px !important;
            padding: 6px !important;
            backdrop-filter: blur(14px) !important;
            overflow-x: auto !important;
        }
        [data-testid="stTabs"] [role="tab"] {
            border-radius: 10px !important;
            padding: 8px 14px !important;
            color: var(--aegis-muted) !important;
            font-weight: 500 !important;
            font-size: 0.88rem !important;
            border: 1px solid transparent !important;
            transition: all 0.18s ease !important;
            background: transparent !important;
        }
        [data-testid="stTabs"] [role="tab"]:hover {
            color: #F8FAFC !important;
            background: rgba(56, 189, 248, 0.08) !important;
        }
        [data-testid="stTabs"] [role="tab"][aria-selected="true"] {
            color: #00E5FF !important;
            background: linear-gradient(135deg, rgba(56, 189, 248, 0.18), rgba(99, 102, 241, 0.16)) !important;
            border: 1px solid rgba(56, 189, 248, 0.38) !important;
            box-shadow: 0 0 16px rgba(56, 189, 248, 0.16) !important;
            font-weight: 600 !important;
        }
        [data-testid="stTabs"] [data-baseweb="tab-highlight"] {
            display: none !important;
        }
        [data-testid="stTabs"] [data-baseweb="tab-border"] {
            display: none !important;
        }

        /* 6. Expander & Form Glass Containers */
        [data-testid="stExpander"] {
            background: var(--aegis-surface) !important;
            border: 1px solid var(--aegis-border) !important;
            border-radius: 14px !important;
            backdrop-filter: blur(14px) !important;
            overflow: hidden !important;
        }
        [data-testid="stExpander"] summary {
            color: #E2E8F0 !important;
            font-weight: 600 !important;
        }
        [data-testid="stExpander"] summary:hover {
            color: #38BDF8 !important;
        }
        [data-testid="stForm"] {
            background: rgba(11, 18, 34, 0.78) !important;
            border: 1px solid rgba(56, 189, 248, 0.16) !important;
            border-radius: 14px !important;
            padding: 16px !important;
        }

        /* 7. Inputs, Selects, Textareas */
        .stTextInput input,
        .stNumberInput input,
        .stDateInput input,
        .stTextArea textarea,
        [data-baseweb="select"] > div {
            background-color: rgba(8, 13, 26, 0.88) !important;
            border: 1px solid rgba(148, 163, 184, 0.22) !important;
            border-radius: 10px !important;
            color: #F8FAFC !important;
            font-family: 'Pretendard', sans-serif !important;
        }
        .stTextInput input:focus,
        .stNumberInput input:focus,
        .stTextArea textarea:focus {
            border-color: var(--aegis-cyan) !important;
            box-shadow: 0 0 0 2px rgba(56, 189, 248, 0.20) !important;
        }

        /* 8. Buttons */
        .stButton > button,
        .stFormSubmitButton > button {
            background: linear-gradient(135deg, rgba(14, 165, 233, 0.22), rgba(99, 102, 241, 0.22)) !important;
            color: #F8FAFC !important;
            border: 1px solid rgba(56, 189, 248, 0.36) !important;
            border-radius: 10px !important;
            font-weight: 600 !important;
            padding: 0.5rem 1rem !important;
            transition: all 0.2s ease !important;
            box-shadow: 0 4px 14px rgba(0, 0, 0, 0.25) !important;
        }
        .stButton > button:hover,
        .stFormSubmitButton > button:hover {
            background: linear-gradient(135deg, rgba(56, 189, 248, 0.36), rgba(99, 102, 241, 0.36)) !important;
            border-color: #00E5FF !important;
            color: #FFFFFF !important;
            transform: translateY(-1px) !important;
            box-shadow: 0 6px 20px rgba(56, 189, 248, 0.24) !important;
        }
        .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #0284C7, #0EA5E9) !important;
            border: 1px solid rgba(125, 211, 252, 0.55) !important;
            color: #FFFFFF !important;
        }
        .stButton > button[kind="primary"]:hover {
            background: linear-gradient(135deg, #0EA5E9, #38BDF8) !important;
            box-shadow: 0 0 24px rgba(56, 189, 248, 0.40) !important;
        }

        /* 9. Alerts (Info / Success / Warning / Error) */
        [data-testid="stAlert"] {
            background: rgba(15, 23, 42, 0.76) !important;
            border-radius: 12px !important;
            backdrop-filter: blur(12px) !important;
            border: 1px solid rgba(56, 189, 248, 0.22) !important;
        }

        /* 10. Progress Bars & Dataframes */
        .stProgress > div > div > div > div {
            background: linear-gradient(90deg, #0284C7, #38BDF8, #00E5FF) !important;
            border-radius: 999px !important;
        }
        .stProgress > div > div {
            background-color: rgba(30, 41, 59, 0.85) !important;
            border-radius: 999px !important;
        }
        [data-testid="stDataFrame"] {
            background: var(--aegis-surface) !important;
            border: 1px solid var(--aegis-border) !important;
            border-radius: 14px !important;
            overflow: hidden !important;
        }

        /* 11. Dialog (Strategy Guide Modal) */
        [data-testid="stDialog"] [role="dialog"] {
            background: rgba(9, 14, 28, 0.96) !important;
            border: 1px solid rgba(56, 189, 248, 0.28) !important;
            border-radius: 18px !important;
            backdrop-filter: blur(22px) !important;
            box-shadow: 0 24px 64px rgba(0, 0, 0, 0.65) !important;
        }

        /* 12. Subtle Scrollbar */
        ::-webkit-scrollbar { width: 7px; height: 7px; }
        ::-webkit-scrollbar-track { background: rgba(5, 8, 17, 0.5); }
        ::-webkit-scrollbar-thumb { background: rgba(56, 189, 248, 0.25); border-radius: 999px; }
        ::-webkit-scrollbar-thumb:hover { background: rgba(56, 189, 248, 0.48); }

        /* Login Card Wrapper */
        .aegis-login-caption {
            text-align: center;
            color: #94A3B8;
            font-size: 0.85rem;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            margin-top: -6px;
            margin-bottom: 14px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def style_altair_dark(chart):
    """Applies cohesive Obsidian Dark Glass styling to any Altair chart."""
    return (
        chart.configure(background="transparent")
        .configure_view(strokeWidth=0, fill="transparent")
        .configure_axis(
            gridColor="rgba(56, 189, 248, 0.09)",
            domainColor="rgba(148, 163, 184, 0.25)",
            tickColor="rgba(148, 163, 184, 0.25)",
            labelColor="#94A3B8",
            titleColor="#CBD5E1",
            labelFont="JetBrains Mono, Pretendard, sans-serif",
            titleFont="Pretendard, sans-serif",
            labelFontSize=11,
            titleFontSize=12,
        )
        .configure_legend(
            labelColor="#CBD5E1",
            titleColor="#F8FAFC",
            labelFont="Pretendard, sans-serif",
            titleFont="Pretendard, sans-serif",
        )
        .configure_title(
            color="#F8FAFC",
            font="Pretendard, sans-serif",
            fontSize=14,
        )
    )


def render_login_3d_banner() -> None:
    """Renders a sleek dark 3D Aegis Core emblem for the password gate."""
    html_code = """
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8" />
      <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
          background: transparent;
          overflow: hidden;
          font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        }
        .login-hero {
          position: relative;
          width: 100%;
          height: 210px;
          border-radius: 18px;
          overflow: hidden;
          background:
            radial-gradient(circle at 50% 48%, rgba(56, 189, 248, 0.16), rgba(9, 14, 28, 0.92) 72%);
          border: 1px solid rgba(56, 189, 248, 0.24);
          box-shadow: 0 18px 44px rgba(0, 0, 0, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.06);
        }
        #loginCanvas {
          width: 100%;
          height: 100%;
          display: block;
          cursor: grab;
        }
        #loginCanvas:active { cursor: grabbing; }
        .overlay {
          position: absolute;
          inset: 0;
          pointer-events: none;
          display: flex;
          flex-direction: column;
          justify-content: space-between;
          padding: 14px 18px;
        }
        .top-row {
          display: flex;
          justify-content: space-between;
          align-items: center;
        }
        .badge {
          display: inline-flex;
          align-items: center;
          gap: 6px;
          padding: 4px 10px;
          border-radius: 999px;
          background: rgba(5, 8, 17, 0.72);
          border: 1px solid rgba(56, 189, 248, 0.30);
          color: #38BDF8;
          font-size: 11px;
          font-weight: 600;
          letter-spacing: 0.08em;
        }
        .dot {
          width: 6px;
          height: 6px;
          border-radius: 50%;
          background: #00E5FF;
          box-shadow: 0 0 8px #00E5FF;
        }
        .bottom-title {
          text-align: center;
          text-shadow: 0 2px 16px rgba(0, 0, 0, 0.85);
        }
        .bottom-title h1 {
          color: #F8FAFC;
          font-size: 20px;
          font-weight: 700;
          letter-spacing: -0.02em;
        }
        .bottom-title p {
          color: #94A3B8;
          font-size: 11.5px;
          letter-spacing: 0.14em;
          margin-top: 2px;
        }
      </style>
    </head>
    <body>
      <div class="login-hero">
        <canvas id="loginCanvas"></canvas>
        <div class="overlay">
          <div class="top-row">
            <span class="badge"><span class="dot"></span>AEGIS SECURITY GATE</span>
            <span class="badge">V26.5</span>
          </div>
          <div class="bottom-title">
            <h1>Project Aegis</h1>
            <p>TACTICAL STRIKE QUANT SYSTEM</p>
          </div>
        </div>
      </div>
      <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
      <script>
        (function () {
          const canvas = document.getElementById('loginCanvas');
          if (!canvas || typeof THREE === 'undefined') return;
          let renderer;
          try {
            renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
          } catch (e) {
            return;
          }
          renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));

          const scene = new THREE.Scene();
          const camera = new THREE.PerspectiveCamera(42, 2, 0.1, 100);
          camera.position.set(0, 0.15, 5.0);

          const group = new THREE.Group();
          scene.add(group);

          const coreGeo = new THREE.OctahedronGeometry(1.05, 1);
          const coreMat = new THREE.MeshStandardMaterial({
            color: 0x0b1224,
            metalness: 0.88,
            roughness: 0.18,
            emissive: 0x0284c7,
            emissiveIntensity: 0.42,
            flatShading: true
          });
          const core = new THREE.Mesh(coreGeo, coreMat);
          group.add(core);

          const wire = new THREE.Mesh(
            new THREE.OctahedronGeometry(1.12, 1),
            new THREE.MeshBasicMaterial({ color: 0x38bdf8, wireframe: true, transparent: true, opacity: 0.42 })
          );
          group.add(wire);

          const ring1 = new THREE.Mesh(
            new THREE.TorusGeometry(1.68, 0.022, 16, 100),
            new THREE.MeshBasicMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.72 })
          );
          ring1.rotation.x = Math.PI * 0.36;
          group.add(ring1);

          const ring2 = new THREE.Mesh(
            new THREE.TorusGeometry(2.05, 0.016, 16, 100),
            new THREE.MeshBasicMaterial({ color: 0x818cf8, transparent: true, opacity: 0.48 })
          );
          ring2.rotation.x = Math.PI * 0.56;
          ring2.rotation.y = Math.PI * 0.24;
          group.add(ring2);

          scene.add(new THREE.AmbientLight(0x94a3b8, 0.9));
          const key = new THREE.PointLight(0x38bdf8, 2.6, 18);
          key.position.set(3.5, 3, 4);
          scene.add(key);
          const rim = new THREE.PointLight(0x818cf8, 1.8, 18);
          rim.position.set(-3.5, -2.5, 3);
          scene.add(rim);

          function resize() {
            const w = canvas.clientWidth || 480;
            const h = canvas.clientHeight || 210;
            renderer.setSize(w, h, false);
            camera.aspect = w / h;
            camera.updateProjectionMatrix();
          }
          resize();
          window.addEventListener('resize', resize);

          let dragging = false, prevX = 0, prevY = 0;
          canvas.addEventListener('pointerdown', (e) => { dragging = true; prevX = e.clientX; prevY = e.clientY; });
          window.addEventListener('pointerup', () => { dragging = false; });
          window.addEventListener('pointermove', (e) => {
            if (!dragging) return;
            group.rotation.y += (e.clientX - prevX) * 0.01;
            group.rotation.x += (e.clientY - prevY) * 0.008;
            prevX = e.clientX; prevY = e.clientY;
          });

          const clock = new THREE.Clock();
          function animate() {
            requestAnimationFrame(animate);
            const t = clock.getElapsedTime();
            if (!dragging) {
              group.rotation.y += 0.0055;
            }
            core.position.y = Math.sin(t * 1.6) * 0.06;
            wire.position.y = core.position.y;
            ring1.rotation.z = t * 0.35;
            ring2.rotation.z = -t * 0.24;
            renderer.render(scene, camera);
          }
          animate();
        })();
      </script>
    </body>
    </html>
    """
    components.html(html_code, height=220, scrolling=False)


def render_aegis_3d_hero(
    ai_mode: str,
    target_qqqm: float,
    target_spym: float,
    target_sgov: float,
    target_qld: float,
    vix_val: float,
    q_rsi: float,
    krw_rate: float,
    total_asset: float,
    profit_rate: float,
    use_autopilot: bool = True,
) -> None:
    """Renders the live interactive 3D Aegis Tactical Core panoramic hero banner."""
    mode_lower = (ai_mode or "Normal").lower()
    if "fear" in mode_lower or "strike" in mode_lower:
        accent_hex = "#F43F5E"
        secondary_hex = "#F59E0B"
        core_emissive = 0xE11D48
        wire_hex = 0xFB7185
        speed_mult = 1.85
        mode_tag = "TACTICAL STRIKE"
    elif "greed" in mode_lower or "profit" in mode_lower or "defense" in mode_lower:
        accent_hex = "#10B981"
        secondary_hex = "#38BDF8"
        core_emissive = 0x059669
        wire_hex = 0x34D399
        speed_mult = 0.85
        mode_tag = "PROFIT SHIELD"
    elif "manual" in mode_lower:
        accent_hex = "#818CF8"
        secondary_hex = "#38BDF8"
        core_emissive = 0x4F46E5
        wire_hex = 0xA5B4FC
        speed_mult = 1.0
        mode_tag = "MANUAL OVERRIDE"
    else:
        accent_hex = "#38BDF8"
        secondary_hex = "#00E5FF"
        core_emissive = 0x0284C7
        wire_hex = 0x38BDF8
        speed_mult = 1.0
        mode_tag = "CRUISE ORBIT"

    payload = json.dumps(
        {
            "coreEmissive": core_emissive,
            "wireHex": wire_hex,
            "speedMult": speed_mult,
            "weights": {
                "QQQM": float(target_qqqm),
                "SPYM": float(target_spym),
                "SGOV": float(target_sgov),
                "QLD": float(target_qld),
            },
        }
    )

    safe_mode = html.escape(str(ai_mode))
    autopilot_label = "AI AUTOPILOT" if use_autopilot else "MANUAL MODE"
    profit_color = "#10B981" if profit_rate >= 0 else "#F43F5E"
    profit_sign = "+" if profit_rate >= 0 else ""

    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8" />
      <link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css" />
      <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;600;700&display=swap" />
      <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{
          background: transparent;
          overflow: hidden;
          font-family: 'Pretendard', -apple-system, BlinkMacSystemFont, sans-serif;
          color: #E2E8F0;
        }}
        .hero-shell {{
          position: relative;
          width: 100%;
          height: 256px;
          border-radius: 20px;
          overflow: hidden;
          background:
            radial-gradient(ellipse 68% 95% at 76% 50%, {accent_hex}24, transparent 68%),
            radial-gradient(ellipse 52% 80% at 15% 15%, rgba(99, 102, 241, 0.16), transparent 64%),
            linear-gradient(135deg, rgba(10, 16, 32, 0.94) 0%, rgba(5, 8, 17, 0.97) 100%);
          border: 1px solid {accent_hex}44;
          box-shadow: 0 20px 48px rgba(0, 0, 0, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.06);
          display: grid;
          grid-template-columns: minmax(0, 1.35fr) minmax(260px, 1fr);
          align-items: stretch;
        }}
        .hero-grid-bg {{
          position: absolute;
          inset: 0;
          background-image:
            linear-gradient(rgba(56, 189, 248, 0.04) 1px, transparent 1px),
            linear-gradient(90deg, rgba(56, 189, 248, 0.04) 1px, transparent 1px);
          background-size: 32px 32px;
          pointer-events: none;
        }}
        .hero-left {{
          position: relative;
          z-index: 2;
          padding: 22px 26px;
          display: flex;
          flex-direction: column;
          justify-content: space-between;
        }}
        .eyebrow-row {{
          display: flex;
          align-items: center;
          gap: 8px;
          flex-wrap: wrap;
        }}
        .pill {{
          display: inline-flex;
          align-items: center;
          gap: 6px;
          padding: 4px 10px;
          border-radius: 999px;
          font-size: 11px;
          font-weight: 600;
          letter-spacing: 0.06em;
          background: rgba(5, 8, 17, 0.72);
          border: 1px solid {accent_hex}55;
          color: {accent_hex};
        }}
        .pill-muted {{
          border-color: rgba(148, 163, 184, 0.26);
          color: #CBD5E1;
        }}
        .pulse-dot {{
          width: 7px;
          height: 7px;
          border-radius: 50%;
          background: {accent_hex};
          box-shadow: 0 0 10px {accent_hex};
          animation: pulse 1.8s infinite ease-in-out;
        }}
        @keyframes pulse {{
          0%, 100% {{ opacity: 1; transform: scale(1); }}
          50% {{ opacity: 0.45; transform: scale(0.82); }}
        }}
        .title-block h1 {{
          font-size: 27px;
          font-weight: 800;
          letter-spacing: -0.03em;
          color: #F8FAFC;
          line-height: 1.18;
        }}
        .title-block h1 span {{
          background: linear-gradient(90deg, {accent_hex}, {secondary_hex});
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
        }}
        .subtitle {{
          margin-top: 6px;
          font-size: 13px;
          color: #94A3B8;
        }}
        .telemetry-row {{
          display: flex;
          gap: 10px;
          flex-wrap: wrap;
          margin-top: 10px;
        }}
        .tele-chip {{
          background: rgba(15, 23, 42, 0.72);
          border: 1px solid rgba(148, 163, 184, 0.16);
          border-radius: 10px;
          padding: 7px 12px;
          min-width: 108px;
        }}
        .tele-label {{
          font-size: 10.5px;
          color: #94A3B8;
          letter-spacing: 0.04em;
        }}
        .tele-val {{
          margin-top: 2px;
          font-family: 'JetBrains Mono', monospace;
          font-size: 14px;
          font-weight: 700;
          color: #F8FAFC;
          font-variant-numeric: tabular-nums;
        }}
        .weight-bar-row {{
          display: flex;
          align-items: center;
          gap: 12px;
          flex-wrap: wrap;
          font-size: 11.5px;
          font-family: 'JetBrains Mono', monospace;
          color: #CBD5E1;
        }}
        .w-item {{
          display: inline-flex;
          align-items: center;
          gap: 5px;
        }}
        .w-dot {{
          width: 8px;
          height: 8px;
          border-radius: 50%;
        }}
        .hero-right {{
          position: relative;
          z-index: 2;
          height: 100%;
          min-height: 256px;
        }}
        #aegisThreeCanvas {{
          width: 100%;
          height: 100%;
          display: block;
          cursor: grab;
        }}
        #aegisThreeCanvas:active {{ cursor: grabbing; }}
        .drag-hint {{
          position: absolute;
          right: 14px;
          bottom: 12px;
          pointer-events: none;
          padding: 4px 10px;
          border-radius: 999px;
          background: rgba(5, 8, 17, 0.68);
          border: 1px solid rgba(148, 163, 184, 0.22);
          font-size: 10.5px;
          color: #94A3B8;
          letter-spacing: 0.03em;
        }}
        @media (max-width: 760px) {{
          .hero-shell {{ grid-template-columns: 1fr; height: auto; }}
          .hero-right {{ height: 190px; min-height: 190px; }}
        }}
      </style>
    </head>
    <body>
      <div class="hero-shell">
        <div class="hero-grid-bg"></div>
        <div class="hero-left">
          <div class="eyebrow-row">
            <span class="pill"><span class="pulse-dot"></span>{autopilot_label} · {safe_mode}</span>
            <span class="pill pill-muted">{mode_tag}</span>
          </div>

          <div class="title-block">
            <h1>Project Aegis <span>V26.5</span></h1>
            <p class="subtitle">Tactical Strike Quant Engine · 실시간 3D 포트폴리오 궤도 코어</p>
          </div>

          <div class="telemetry-row">
            <div class="tele-chip">
              <div class="tele-label">VIX 공포지수</div>
              <div class="tele-val">{vix_val:.2f}</div>
            </div>
            <div class="tele-chip">
              <div class="tele-label">QQQM RSI(14)</div>
              <div class="tele-val">{q_rsi:.1f}</div>
            </div>
            <div class="tele-chip">
              <div class="tele-label">USD / KRW</div>
              <div class="tele-val">{krw_rate:,.0f}원</div>
            </div>
            <div class="tele-chip">
              <div class="tele-label">총 수익률</div>
              <div class="tele-val" style="color: {profit_color};">{profit_sign}{profit_rate:.2f}%</div>
            </div>
          </div>

          <div class="weight-bar-row">
            <span class="w-item"><span class="w-dot" style="background:#38BDF8;"></span>QQQM {int(target_qqqm)}%</span>
            <span class="w-item"><span class="w-dot" style="background:#818CF8;"></span>SPYM {int(target_spym)}%</span>
            <span class="w-item"><span class="w-dot" style="background:#10B981;"></span>SGOV {int(target_sgov)}%</span>
            <span class="w-item"><span class="w-dot" style="background:#F59E0B;"></span>QLD {int(target_qld)}%</span>
          </div>
        </div>

        <div class="hero-right">
          <canvas id="aegisThreeCanvas"></canvas>
          <div class="drag-hint">360° 드래그 회전</div>
        </div>
      </div>

      <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
      <script>
        (function () {{
          const cfg = {payload};
          const canvas = document.getElementById('aegisThreeCanvas');
          if (!canvas || typeof THREE === 'undefined') return;
          let renderer;
          try {{
            renderer = new THREE.WebGLRenderer({{ canvas, alpha: true, antialias: true }});
          }} catch (e) {{
            return;
          }}
          renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));

          const scene = new THREE.Scene();
          const camera = new THREE.PerspectiveCamera(40, 1.5, 0.1, 100);
          camera.position.set(0, 0.25, 6.2);

          const root = new THREE.Group();
          scene.add(root);

          // Sculpted Metallic-Obsidian Aegis Core Crystal
          const coreGeo = new THREE.IcosahedronGeometry(1.08, 1);
          const coreMat = new THREE.MeshStandardMaterial({{
            color: 0x0b1224,
            metalness: 0.90,
            roughness: 0.16,
            emissive: cfg.coreEmissive,
            emissiveIntensity: 0.45,
            flatShading: true
          }});
          const coreMesh = new THREE.Mesh(coreGeo, coreMat);
          root.add(coreMesh);

          const wireMesh = new THREE.Mesh(
            new THREE.IcosahedronGeometry(1.16, 1),
            new THREE.MeshBasicMaterial({{
              color: cfg.wireHex,
              wireframe: true,
              transparent: true,
              opacity: 0.44
            }})
          );
          root.add(wireMesh);

          // 4 Portfolio Orbital Rings synced to real target weights
          const ringSpecs = [
            {{ key: 'QQQM', radius: 1.68, color: 0x38bdf8, tiltX: 1.05, tiltY: 0.25, baseSpeed: 0.42 }},
            {{ key: 'SPYM', radius: 2.02, color: 0x818cf8, tiltX: 1.38, tiltY: -0.45, baseSpeed: -0.32 }},
            {{ key: 'SGOV', radius: 2.34, color: 0x10b981, tiltX: 0.72, tiltY: 0.65, baseSpeed: 0.24 }},
            {{ key: 'QLD',  radius: 2.62, color: 0xf59e0b, tiltX: 1.55, tiltY: 0.12, baseSpeed: -0.58 }}
          ];

          const rings = ringSpecs.map((spec) => {{
            const w = cfg.weights[spec.key] || 0;
            const norm = Math.min(1, Math.max(0, w / 50));
            const tube = 0.012 + norm * 0.022;
            const opacity = w > 0 ? (0.32 + norm * 0.58) : 0.10;
            const mesh = new THREE.Mesh(
              new THREE.TorusGeometry(spec.radius, tube, 16, 110),
              new THREE.MeshBasicMaterial({{ color: spec.color, transparent: true, opacity }})
            );
            mesh.rotation.x = spec.tiltX;
            mesh.rotation.y = spec.tiltY;
            root.add(mesh);

            // Orbiting node bead for active allocations
            let node = null;
            if (w > 0) {{
              node = new THREE.Mesh(
                new THREE.SphereGeometry(0.065 + norm * 0.03, 14, 14),
                new THREE.MeshBasicMaterial({{ color: spec.color }})
              );
              mesh.add(node);
            }}
            return {{ mesh, node, radius: spec.radius, speed: spec.baseSpeed * (0.65 + norm * 0.85) }};
          }});

          // Outer 48-tick Radar Degree Ring
          const tickGroup = new THREE.Group();
          const tickMat = new THREE.MeshBasicMaterial({{ color: cfg.wireHex, transparent: true, opacity: 0.28 }});
          for (let i = 0; i < 48; i++) {{
            const angle = (i / 48) * Math.PI * 2;
            const isMajor = i % 6 === 0;
            const tick = new THREE.Mesh(
              new THREE.BoxGeometry(isMajor ? 0.12 : 0.055, 0.014, 0.014),
              tickMat
            );
            const r = 2.95;
            tick.position.set(Math.cos(angle) * r, Math.sin(angle) * r, 0);
            tick.rotation.z = angle;
            tickGroup.add(tick);
          }}
          tickGroup.rotation.x = 0.28;
          root.add(tickGroup);

          // Deep-space tactical starfield particles
          const count = 90;
          const positions = new Float32Array(count * 3);
          for (let i = 0; i < count; i++) {{
            positions[i * 3] = (Math.random() - 0.5) * 9.5;
            positions[i * 3 + 1] = (Math.random() - 0.5) * 6.0;
            positions[i * 3 + 2] = (Math.random() - 0.5) * 5.0 - 1.5;
          }}
          const pGeo = new THREE.BufferGeometry();
          pGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
          const particles = new THREE.Points(
            pGeo,
            new THREE.PointsMaterial({{ color: cfg.wireHex, size: 0.045, transparent: true, opacity: 0.48 }})
          );
          scene.add(particles);

          // Lighting
          scene.add(new THREE.AmbientLight(0x94a3b8, 0.85));
          const keyLight = new THREE.PointLight(cfg.wireHex, 2.8, 22);
          keyLight.position.set(4, 3.5, 4.5);
          scene.add(keyLight);
          const rimLight = new THREE.PointLight(0x818cf8, 2.0, 22);
          rimLight.position.set(-4, -3, 3.5);
          scene.add(rimLight);

          function resize() {{
            const w = canvas.clientWidth || 360;
            const h = canvas.clientHeight || 256;
            renderer.setSize(w, h, false);
            camera.aspect = w / h;
            camera.updateProjectionMatrix();
          }}
          resize();
          window.addEventListener('resize', resize);

          // Interactive 360 drag rotation
          let dragging = false, prevX = 0, prevY = 0;
          canvas.addEventListener('pointerdown', (e) => {{ dragging = true; prevX = e.clientX; prevY = e.clientY; }});
          window.addEventListener('pointerup', () => {{ dragging = false; }});
          window.addEventListener('pointermove', (e) => {{
            if (!dragging) return;
            root.rotation.y += (e.clientX - prevX) * 0.009;
            root.rotation.x += (e.clientY - prevY) * 0.007;
            prevX = e.clientX; prevY = e.clientY;
          }});

          const clock = new THREE.Clock();
          function animate() {{
            requestAnimationFrame(animate);
            const t = clock.getElapsedTime();
            const sm = cfg.speedMult || 1.0;

            if (!dragging) {{
              root.rotation.y += 0.0042 * sm;
              root.rotation.x = Math.sin(t * 0.45) * 0.14;
            }}
            coreMesh.rotation.z = t * 0.22 * sm;
            wireMesh.rotation.z = -t * 0.16 * sm;
            coreMat.emissiveIntensity = 0.38 + Math.sin(t * 2.2 * sm) * 0.14;

            rings.forEach((r, idx) => {{
              const a = t * r.speed * sm + idx * 1.4;
              r.mesh.rotation.z = a;
              if (r.node) {{
                r.node.position.set(Math.cos(a * 1.5) * r.radius, Math.sin(a * 1.5) * r.radius, 0);
              }}
            }});

            tickGroup.rotation.z = -t * 0.08 * sm;
            particles.rotation.y = t * 0.025;
            renderer.render(scene, camera);
          }}
          animate();
        }})();
      </script>
    </body>
    </html>
    """
    components.html(html_code, height=268, scrolling=False)
