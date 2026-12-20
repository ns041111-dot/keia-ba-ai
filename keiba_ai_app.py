python
import streamlit as st
import pandas as pd
import numpy as np

st.set_page_config(page_title="競馬AI＆オッズ変化検知アプリ", layout="wide")
st.title("🏇 競馬AI：オッズ変化検知 ＋ WIN5(32点) / 3連複 自動生成")
st.markdown("前日(朝)オッズと最新オッズの**急落率（大口投票検知）**と**AI独自指数**を掛け合わせ、期待値の高い買い目を自動生成します。")

st.sidebar.header("⚙️ 馬場・バイアス・AI設定")
bias_type = st.sidebar.selectbox(
    "本日のトラックバイアス補正",
    ["フラット（補正なし）", "内枠・先行有利（脚抜きダート・開幕週）", "外枠・差し有利（稍重〜重・馬場荒れ）"]
)
drop_threshold = st.sidebar.slider("大口投票アラート基準（オッズ下落率 %）", 10, 50, 20)
win5_pattern = st.sidebar.radio(
    "WIN5 32点配分ロジック",
    ["強弱型（4×1×4×1×2＝32点）※推奨", "均等型（2×2×2×2×2＝32点）"]
)

def load_sample_data():
    data = {
        "レース": ["1戦目_北総S"]*4 + ["2戦目_ベテルギウスS"]*3 + ["3戦目_コールドムーンS"]*4 + ["4戦目_ディセンバーS"]*3 + ["5戦目_朝日杯FS"]*4,
        "枠":,
        "馬番":,
        "馬名": [
            "シーズザスローン", "メディチパワー", "プレシャスデイ", "穴馬A",
            "ショウナンバンライ", "カナルビーグル", "対抗馬B",
            "ピエマンソン", "マジッククッキー", "スマートジュリアス", "伏兵C",
            "キャントウェイト", "ラーンザロープス", "シルトホルン",
            "シェフザーデ", "サトノハクマイ", "ブラッドバローズ", "ディープリメンバー"
        ],
        "脚質": [
            "先行", "逃げ", "先行", "差し",
            "先行", "差し", "先行",
            "先行", "差し", "差し", "追込",
            "先行", "差し", "先行",
            "差し", "先行", "逃げ", "追込"
        ],
        "前日オッズ": [4.0, 2.2, 6.5, 15.0, 2.5, 8.0, 7.5, 3.8, 4.8, 18.5, 11.0, 5.4, 7.1, 35.0, 9.2, 5.0, 3.7, 65.0],
        "最新オッズ": [3.8, 2.3, 5.4, 11.2, 2.1, 5.9, 8.2, 2.6, 5.1, 12.8, 12.0, 5.5, 6.8, 32.7, 6.5, 5.6, 4.1, 60.0],
        "AI基礎指数":,
        "近5走1着": ["あり", "あり", "あり", "あり", "あり", "あり", "あり", "あり", "あり", "あり", "なし", "あり", "あり", "なし", "あり", "あり", "あり", "あり"]
    }
    return pd.DataFrame(data)

st.subheader("📊 1. 出走馬・オッズデータ入力（表の数値は直接書き換え可能）")
st.caption("※前日オッズと最新オッズを書き換えると、下のAIスコアと買い目がリアルタイムで自動再計算されます。")

if "df" not in st.session_state:
    st.session_state.df = load_sample_data()

edited_df = st.data_editor(st.session_state.df, num_rows="dynamic", use_container_width=True)

def analyze_horses(df, bias, threshold):
    res = df.copy()
    res["オッズ下落率(%)"] = ((res["前日オッズ"] - res["最新オッズ"]) / res["前日オッズ"] * 100).round(1)
    res["急落アラート"] = res["オッズ下落率(%)"].apply(lambda x: "🔥急落" if x >= threshold else ("↗微増" if x > 5 else "-"))

    def calc_bias_bonus(row):
        bonus = 0
        if bias == "内枠・先行有利（脚抜きダート・開幕週）":
            if row["枠"] <= 3: bonus += 4
            if row["脚質"] in ["逃げ", "先行"]: bonus += 4
        elif bias == "外枠・差し有利（稍重〜重・馬場荒れ）":
            if row["枠"] >= 6: bonus += 4
            if row["脚質"] in ["差し", "追込"]: bonus += 4
        return bonus

    res["バイアス補正"] = res.apply(calc_bias_bonus, axis=1)
    res["急落ボーナス"] = res["オッズ下落率(%)"].apply(lambda x: min(max(x * 0.3, 0), 10))
    res["勝利ボーナス"] = res["近5走1着"].apply(lambda x: 3 if x == "あり" else -5)
    res["総合AIスコア"] = (res["AI基礎指数"] + res["急落ボーナス"] + res["バイアス補正"] + res["勝利ボーナス"]).round(1)
    res["期待値指数"] = ((res["総合AIスコア"] / 80.0) * np.log1p(res["最新オッズ"]) * 50).round(1)
    return res

analyzed_df = analyze_horses(edited_df, bias_type, drop_threshold)

st.subheader("🔍 2. オッズ変化検知 ＆ 総合AI評価一覧")
st.dataframe(
    analyzed_df[["レース", "枠", "馬番", "馬名", "前日オッズ", "最新オッズ", "オッズ下落率(%)", "急落アラート", "バイアス補正", "総合AIスコア", "期待値指数"]],
    use_container_width=True
)

tab1, tab2 = st.tabs(["🎯 WIN5（32点）自動生成", "🎫 個別レース（3連複・2000円以内）生成"])

with tab1:
    st.markdown("### WIN5 自動買い目シミュレーション（計32点 / 3,200円）")
    races = analyzed_df["レース"].unique()

    if len(races) >= 5:
        target_races = races[:5]
        race_scores = []
        for r in target_races:
            sub = analyzed_df[analyzed_df["レース"] == r].sort_values("総合AIスコア", ascending=False)
            diff = sub.iloc[0]["総合AIスコア"] - sub.iloc[1]["総合AIスコア"] if len(sub) > 1 else 99
            race_scores.append((r, diff, sub))

        allocations = {}
        if "強弱型" in win5_pattern:
            sorted_by_diff = sorted(race_scores, key=lambda x: x[1], reverse=True)
            one_pick_races = [sorted_by_diff[0][0], sorted_by_diff[1][0]]
            rem_races = [r for r in target_races if r not in one_pick_races]

            for r in target_races:
                if r in one_pick_races:
                    allocations[r] = 1
                elif r == rem_races[0] or r == rem_races[1]:
                    allocations[r] = 4
                else:
                    allocations[r] = 2
        else:
            for r in target_races:
                allocations[r] = 2

        total_points = 1
        cols = st.columns(5)
        for idx, (r, diff, sub) in enumerate(race_scores):
            pick_n = allocations[r]
            picks = sub.head(pick_n)
            total_points *= len(picks)
            with cols[idx]:
                st.info(f"**{r}**\n\n選出: **{len(picks)}頭**")
                for _, row in picks.iterrows():
                    alert = "🔥" if row["急落アラート"] == "🔥急落" else ""
                    st.write(f"**{row['馬番']} {row['馬名']}** {alert}\n(AI:{row['総合AIスコア']} / {row['最新オッズ']}倍)")

        st.success(f"✅ **合計点数: {total_points}点（{total_points * 100:,}円）**")
    else:
        st.warning("WIN5を生成するには、表に5レース分のデータを入力してください。")

with tab2:
    st.markdown("### 個別レース 3連複フォーメーション（予算2,000円以内）")
    selected_race = st.selectbox("対象レースを選択", analyzed_df["レース"].unique())
    sub_race = analyzed_df[analyzed_df["レース"] == selected_race].sort_values("総合AIスコア", ascending=False)

    if len(sub_race) >= 4:
        col1_horses = sub_race.head(2)
        col2_horses = sub_race.head(3)
        ana_horses = sub_race.sort_values("期待値指数", ascending=False).head(4)
        col3_horses = pd.concat([col2_horses, ana_horses]).drop_duplicates(subset=["馬番"])

        c1_nums = list(col1_horses["馬番"])
        c2_nums = list(col2_horses["馬番"])
        c3_nums = list(col3_horses["馬番"])

        combos = set()
        for h1 in c1_nums:
            for h2 in c2_nums:
                for h3 in c3_nums:
                    if len({h1, h2, h3}) == 3:
                        combos.add(tuple(sorted((h1, h2, h3))))

        combos = sorted(list(combos))
        st.write(f"**1列目（軸）：** {c1_nums} ／ **2列目：** {c2_nums} ／ **3列目（穴含む）：** {c3_nums}")
        st.write(f"**生成された買い目（計 {len(combos)}点 / {len(combos)*100:,}円）：**")
        st.code(" / ".join([f"{c[0]}-{c[1]}-{c[2]}" for c in combos]))
    else:
        st.info("4頭以上のデータを入力すると3連複フォーメーションを自動生成します。")
