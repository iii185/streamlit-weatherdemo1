#ターミナルに「streamlit run app.py」 でローカル実行
#python -m streamlit run app.pyで強制的に実行
import streamlit as st
import pandas as pd
import urllib.request
import json
import pydeck as pdk
import numpy as np
import plotly.express as px
import altair as alt

st.markdown(
    """
    <style>
    # /* ① ページ全体の上にしっかり余白を確保 */
.stApp, section.main, section.main > div.block-container {
  padding-top: 56px !important;   /* ←必要なら 72px などに増やす */
#   overflow: visible !important;   /* 切れ防止 */
    /* 全体コンテナの基本設定（中央揃え・横スクロール防止） */
    .block-container {
        text-align: center;
        # max-width: 1000px;     /* 横幅制限（必要に応じて調整） */
        margin: 0 auto;
        padding: 0 20px;
        word-wrap: break-word;
    }

    /* タイトル専用スタイル */
    .main-title {
        font-size: 60px;                         /* 文字サイズ */
        font-family: 'Oswald', 'Noto Sans JP', sans-serif;
        text-align: center;                      /* 中央寄せ */
        white-space: normal;                     /* 改行OK */
        word-wrap: break-word;                   /* 長い語を折り返し */
        margin: 20px auto 40px auto;            /* 上下の余白 */
        display: block;
        width: 100%;
        max-width: 900px;                       /* ここでも横幅制限 */
    }
    </style>
    """,
    unsafe_allow_html=True
)


# タイトルを呼び出す
st.markdown("<h1 class='main-title'>🌦️ IOTウェザーステーションApp</h1>", unsafe_allow_html=True)

# CSVファイルのURL（GitHub上のCSVをRaw形式で指定）
CSV_FILE_URL = "https://raw.githubusercontent.com/iii185/csv.demo1/refs/heads/main/0919(in).csv"


# -----------------------------
# 📤 CSVファイルアップロード欄
# -----------------------------
uploaded_file = st.file_uploader(
    "CSVファイルをアップロードしてください", 
    type="csv"
)

# ▼ CSV読み込み関数（文字コード対策つき）
def load_csv(file):
    try:
        # まずUTF-8でトライ
        return pd.read_csv(file, encoding="utf-8")
    except UnicodeDecodeError:
        try:
            # 次に Shift_JIS（Excel日本語CSVでよく使われる）
            return pd.read_csv(file, encoding="shift_jis")
        except UnicodeDecodeError:
            # 最後の手段：cp932（Windowsの標準日本語）
            return pd.read_csv(file, encoding="cp932")

# ▼ 分岐（アップロードされたらそちらを優先）
if uploaded_file is not None:
    st.success("✅ アップロードしたCSVを読み込みました！")
    df = load_csv(uploaded_file)
else:
    st.info("ℹ️ CSVがアップロードされていないため、GitHubのCSVを使用します。")
    df = load_csv(CSV_FILE_URL)

with st.sidebar:
    st.title("sidebar title")
    st.button("hello")
    st.text("hello world")
    st.divider()
    st.radio("year",["2025","2026","2027"])

# 📥 データ読み込み（CSVの場合）
df = pd.read_csv(CSV_FILE_URL)  # ← これだけでOK！

# # ✅ データ確認（任意）
# st.write("📊 読み込んだデータ：", df.head())


# データカラム名を小文字に統一
df.columns = [col.lower() for col in df.columns]

# ---------------------------
# 🗺️ ここから地図（pydeck）セクション
# ---------------------------
st.subheader("🗺️ マップ（崇城大学内）")

# 崇城大学池田キャンパス中心（崇城大座標）
KUMAMOTO_LAT = 32.83074
KUMAMOTO_LON = 130.6964611
#  32.8304495
# もしデータ側に lat/lon があればそれを使う。無ければ熊本周辺にランダム生成
if {"lat", "lon"}.issubset(set(df.columns)):
    df_map = df[["lat", "lon"]].dropna()
else:
    # データ件数に応じて点を用意（最大1000点）
    n_points = int(min(max(len(df), 200), 1000))  # データ数が少なくても200点、最大1000点
    rng = np.random.default_rng(0)
    jitter = rng.standard_normal((n_points, 2)) / [120, 120]  # 約±0.01度 ≒ 1km弱
    coords = jitter + [KUMAMOTO_LAT, KUMAMOTO_LON]
    df_map = pd.DataFrame(coords, columns=["lat", "lon"])

# pydeckレイヤー作成（Hexagon + Scatter）
hex_layer = pdk.Layer(
    "HexagonLayer",
    data=df_map,
    get_position="[lon, lat]",
    radius=1,               # 200m
    elevation_scale=10,
    elevation_range=[0, 100],
    pickable=True,
    extruded=True,
)
scatter_layer = pdk.Layer(
    "ScatterplotLayer",
    data=df_map,
    get_position="[lon, lat]",
    get_color="[200, 30, 0, 160]",
    get_radius=0.001,
)

deck = pdk.Deck(
    map_style=None,  # Streamlitのテーマに合わせる
    initial_view_state=pdk.ViewState(
        latitude=KUMAMOTO_LAT,
        longitude=KUMAMOTO_LON,
        zoom=18,
        pitch=50,
    ),
    layers=[hex_layer, scatter_layer],
)
st.pydeck_chart(deck)

# ① CSV全体を読み込む（headerなしで一旦生データとして読む）
raw_df = pd.read_csv(CSV_FILE_URL, header=None)

# ② 1〜3行目、A〜F列（0〜5列目）だけ切り出す
config_df = raw_df.iloc[0:3, 0:6]

# ③ 観測データ本体（5行目以降など）も別で読み込みたいなら skiprows を使う
data_df = pd.read_csv(CSV_FILE_URL, skiprows=4)

# 表示
st.subheader("⚙️ 観測メタデータ")
st.dataframe(config_df)

st.subheader("📊 観測データ")
st.dataframe(data_df)

# ---------------------------
# ここから元の可視化
# ---------------------------
# st.title("ウェザーステーションデータ")

# st.dataframe(df)
st.title("各グラフ")

# ▼ CSV を読む（先頭のメタ情報 1〜3 行＋見出し前の 1 行 をスキップ）
#    5 行目（Index, Date, Time, ...）がヘッダーとして読み込まれる
# ▼ CSV を読む（先頭4行スキップして本体だけ読み込む）
CSV_FILE_URL = "https://raw.githubusercontent.com/iii185/csv.demo1/refs/heads/main/0919(in).csv"
df = pd.read_csv(CSV_FILE_URL, skiprows=4)

# streamlita
# 列名整形（余分な空白や改行を除去）
df.columns = df.columns.str.strip()

# 必須列だけ残す（存在チェックも兼ねる）
need = ["Index", "Date", "Time", "IN/OUT", "TA(C)", "RH(%)", "TG(C)", "WBGT(C)"]
df = df[[c for c in need if c in df.columns]].copy()

# ---- 時間軸づくり（Date+Time → datetime に）
def parse_dt(row):
    # Date が欠損や変な表記でも落ちないように coerce
    return pd.to_datetime(f"{row.get('Date','') } {row.get('Time','')}",
                          errors="coerce", format="%Y/%m/%d %H:%M:%S")
if {"Date","Time"}.issubset(df.columns):
    df["dt"] = df.apply(parse_dt, axis=1)
else:
    df["dt"] = pd.NA

# 数値化（文字列混入対策）
for col in ["TA(C)", "RH(%)", "TG(C)", "WBGT(C)"]:
    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")

# 時間が取れたらそれを横軸、取れなければ Index を横軸に
if df["dt"].notna().any():
    df = df.set_index("dt").sort_index()
    x_label = "時刻"
else:
    df = df.set_index("Index")
    x_label = "測定番号"

# ===== グラフ（タブで並べる） =====
tabs = st.tabs(["🌡️ 温度（TA）", "💧 湿度（RH）", "☀️ 黒球温度（TG）", "🧪 WBGT"])

with tabs[0]:
    st.subheader("温度の推移")

    chart = (
        alt.Chart(df.reset_index())
        .mark_line(color="#FF5733")  # 🔴 赤
        .encode(
            x=alt.X(df.index.name or df.reset_index().columns[0], title=x_label),
            y=alt.Y("TA(C):Q", title="温度 (°C)")
        )
        .properties(width="container")
    )

    st.altair_chart(chart, use_container_width=True)
    st.caption(f"横軸: {x_label}")


with tabs[1]:
    st.subheader("湿度の推移")

    chart = (
        alt.Chart(df.reset_index())
        .mark_line(color="#1E90FF")  # 🔵 青
        .encode(
            x=alt.X(df.index.name or df.reset_index().columns[0], title=x_label),
            y=alt.Y("RH(%):Q", title="湿度 (%)")
        )
    )

    st.altair_chart(chart, use_container_width=True)
    st.caption(f"横軸: {x_label}")


with tabs[2]:
    st.subheader("黒球温度の推移")

    chart = (
        alt.Chart(df.reset_index())
        .mark_line(color="#E8971D")  # オレンジ
        .encode(
            x=alt.X(df.index.name or df.reset_index().columns[0], title=x_label),
            y=alt.Y("TG(C):Q", title="温度 (℃)")
        )
    )

    st.altair_chart(chart, use_container_width=True)
    st.caption(f"横軸: {x_label}")



with tabs[3]:
    st.subheader("WBGT の推移")

    chart = (
        alt.Chart(df.reset_index())
        .mark_line(color="#1EAE3D")  # 緑
        .encode(
            x=alt.X(df.index.name or df.reset_index().columns[0], title=x_label),
            y=alt.Y("WBGT(C):Q", title="温度 (℃)")
        )
    )

    st.altair_chart(chart, use_container_width=True)
    st.caption(f"横軸: {x_label}")


# 参考：元データも下に表示（必要ならコメントアウト）
with st.expander("📄 元データを見る"):
    st.dataframe(df.reset_index())
