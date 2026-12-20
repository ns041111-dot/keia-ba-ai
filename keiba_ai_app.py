python
import streamlit as st
import pandas as pd
import numpy as np

st.set_page_config(page_title="競馬AIアプリ", layout="wide")
st.title("🏇 競馬AI：オッズ変化検知 ＋ WIN5 / 3連複")

st.sidebar.header("⚙️ 馬場・バイアス設定")
bias_type = st.sidebar.selectbox(
    "トラックバイアス補正",
    ["フラット", "内枠・先行有利", "外枠・差し有利"]
)
drop_threshold = st.sidebar.slider("大口投票アラート（下落率%）", 10, 50, 20)
win5_pattern = st.sidebar.radio("WIN5 32点配分", ["強弱型(4×1×4×1×2)", "均等型(2×2×2×2×2)"])

def load_sample_data():
    waku = [1, 2, 3, 4, 8, 7, 4, 3, 4, 4, 6, 8, 4, 8, 7, 2, 6, 8]
    umaban = [1, 3, 5, 6, 15, 14, 8, 5, 7, 8, 12, 15, 7, 16, 13, 4, 11, 18]
    shisu = [82, 85, 78, 70, 88, 81, 79, 86, 83, 76, 72, 84, 80, 68, 82, 84, 86, 65]
    return pd.DataFrame({
        "レース": ["1戦目"]*4 + ["2戦目"]*3 + ["3戦目"]*4 + ["4戦目"]*3 + ["5戦目"]*4,
        "枠": waku,
        "馬番": umaban,
        "馬名": [
            "シーズザスローン", "メディチパワー", "プレシャスデイ", "穴馬A",
            "ショウナンバンライ", "カナルビーグル", "対抗馬B",
            "ピエマンソン", "マジッククッキー", "スマートジュリアス", "伏兵C",
            "キャントウェイト", "ラーンザロープス", "シルトホルン",
            "シェフザーデ", "サトノハクマイ", "ブラッドバローズ", "ディープリメンバー"
        ],
        "脚質": ["先","逃","先","差", "先","差","先", "先","差","差","追", "先","差","先", "差","先","逃","追"],
        "前日オッズ": [4.0,2.2,6.5,15.0, 2.5,8.0,7.5, 3.8,4.8,18.5,11.0, 5.4,7.1,35.0, 9.2,5.0,3.7,65.0],
        "最新オッズ": [3.8,2.3,5.4,11.2, 2.1,5.9,8.2, 2.6,5.1,12.8,12.0, 5.5,6.8,32.7, 6.5,5.6,4.1,60.0],
        "基礎指数": shisu,
        "近5走1着": ["あり"]*10 + ["なし","あり","あり","なし"] + ["あり"]*4
    })

if "df" not in st.session_state:
    st.session_state.df = load_sample_data()

st.subheader("📊 1. 出走馬・オッズ入力（直接書き換え可）")
edited_df = st.data_editor(st.session_state.df, num_rows="dynamic", use_container_width=True)

res = edited_df.copy()
res["下落率(%)"] = ((res["前日オッズ"] - res["最新オッズ"]) / res["前日オッズ"] * 100).round(1)
res["アラート"] = res["下落率(%)"].apply(lambda x: "🔥急落" if x >= drop_threshold else ("↗注目" if x > 5 else "-"))

def calc_bias(r):
    b = 0
    if bias_type == "内枠・先行有利":
        if r["枠"] <= 3: b += 4
        if r["脚質"] in ["逃", "先"]: b += 4
    elif bias_type == "外枠・差し有利":
        if r["枠"] >= 6: b += 4
        if r["脚質"] in ["差", "追"]: b += 4
    return b

res["バイアス"] = res.apply(calc_bias, axis=1)
res["AIスコア"] = (res["基礎指数"] + res["下落率(%)"].apply(lambda x: min(max(x*0.3,0),10)) + res["バイアス"] + res["近5走1着"].apply(lambda x: 3 if x=="あり" else -5)).round(1)
res["期待値"] = ((res["AIスコア"]/80.0) * np.log1p(res["最新オッズ"]) * 50).round(1)

st.subheader("🔍 2. オッズ変化検知 ＆ AI評価")
st.dataframe(res[["レース","枠","馬番","馬名","前日オッズ","最新オッズ","下落率(%)","アラート","AIスコア","期待値"]], use_container_width=True)

t1, t2 = st.tabs(["🎯 WIN5(32点)", "🎫 3連複(2000円以内)"])

with t1:
    races = res["レース"].unique()
    if len(races) >= 5:
        tr = races[:5]
        rs = []
        for r in tr:
            sub = res[res["レース"]==r].sort_values("AIスコア", ascending=False)
            diff = sub.iloc[0]["AIスコア"] - sub.iloc[1]["AIスコア"] if len(sub)>1 else 99
            rs.append((r, diff, sub))
        alloc = {}
        if "強弱型" in win5_pattern:
            s_diff = sorted(rs, key=lambda x: x[1], reverse=True)
            one_p = [s_diff[0][0], s_diff[1][0]]
            rem = [r for r in tr if r not in one_p]
            for r in tr:
                alloc[r] = 1 if r in one_p else (4 if r in rem[:2] else 2)
        else:
            for r in tr: alloc[r] = 2
        pts = 1
        cols = st.columns(5)
        for i, (r, diff, sub) in enumerate(rs):
            picks = sub.head(alloc[r])
            pts *= len(picks)
            with cols[i]:
                st.info(f"**{r}** ({len(picks)}頭)")
                for _, row in picks.iterrows():
                    al = "🔥" if row["アラート"]=="🔥急落" else ""
                    st.write(f"**{row['馬番']} {row['馬名']}**{al} (AI:{row['AIスコア']})")
        st.success(f"合計: {pts}点（{pts*100:,}円）")

with t2:
    sel = st.selectbox("レース選択", res["レース"].unique())
    sr = res[res["レース"]==sel].sort_values("AIスコア", ascending=False)
    if len(sr) >= 4:
        c1 = list(sr.head(2)["馬番"])
        c2 = list(sr.head(3)["馬番"])
        ana = sr.sort_values("期待値", ascending=False).head(4)
        c3 = list(pd.concat([sr.head(3), ana]).drop_duplicates("馬番")["馬番"])
        combos = sorted(list({tuple(sorted((h1,h2,h3))) for h1 in c1 for h2 in c2 for h3 in c3 if len({h1,h2,h3})==3}))
        st.write(f"1列目:{c1} / 2列目:{c2} / 3列目:{c3}")
        st.code(" / ".join([f"{c[0]}-{c[1]}-{c[2]}" for c in combos]))
