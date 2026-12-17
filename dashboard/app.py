import sys

import joblib
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

sys.path.append("src")
from explain import shap_values
from preprocessing import FEATURES, TYPE_MAP, add_features

st.set_page_config(page_title="Predictive Maintenance - XAI", layout="wide")
st.title("Machine Monitoring - Explainable AI")


@st.cache_resource
def load_model():
    return joblib.load("models/best_model.joblib")


@st.cache_data
def load_fleet():
    fleet = pd.read_csv("data/test.csv").drop(columns="failure")
    fleet["risk"] = load_model().predict_proba(fleet[FEATURES])[:, 1]
    return fleet.sort_values("risk", ascending=False)


def explain(X):
    # 1) Risk score + status
    risk = load_model().predict_proba(X[FEATURES])[0, 1]
    if risk >= 0.5:
        st.error(f"Failure risk: {risk:.0%} - maintenance needed")
    elif risk >= 0.3:
        st.warning(f"Failure risk: {risk:.0%} - watch this machine")
    else:
        st.success(f"Failure risk: {risk:.0%} - normal")

    # 2) Main reasons (SHAP)
    sv = shap_values(load_model(), X[FEATURES])[0].values
    s = pd.Series(sv, index=[f"{f} = {X[f].iloc[0]:.1f}" for f in FEATURES])
    top = s.reindex(s.abs().sort_values().index).tail(6)
    fig, ax = plt.subplots(figsize=(7, 3))
    ax.barh(top.index, top.values, color=["#d62728" if v > 0 else "#1f77b4" for v in top])
    ax.axvline(0, color="gray", lw=1)
    ax.set_xlabel("Red = pushes towards failure  |  Blue = pushes towards normal")
    col, _ = st.columns([2, 1])   # chart on 2/3 of the width
    col.pyplot(fig)
    plt.close(fig)


tab1, tab2 = st.tabs(["Fleet monitoring", "Check a machine"])

with tab1:
    fleet = load_fleet()
    c1, c2, c3 = st.columns(3)
    c1.metric("Machines", len(fleet))
    c2.metric("Alerts (risk >= 50%)", int((fleet["risk"] >= 0.5).sum()))
    c3.metric("To watch (30-50%)", int(fleet["risk"].between(0.3, 0.5, inclusive="left").sum()))
    st.subheader("15 machines with the highest risk")
    st.dataframe(fleet.head(15)[["risk"] + FEATURES].round(2))
    i = st.selectbox("Choose a machine to explain", fleet.head(15).index)
    explain(fleet.loc[[i]])

with tab2:
    c1, c2 = st.columns(2)
    X = pd.DataFrame([{
        "type": TYPE_MAP[c1.selectbox("Product type", ["L", "M", "H"])],
        "air_temp": c1.slider("Air temperature [K]", 295.0, 305.0, 300.0),
        "process_temp": c1.slider("Process temperature [K]", 305.0, 314.0, 310.0),
        "rpm": c2.slider("Rotational speed [rpm]", 1150, 2900, 1500),
        "torque": c2.slider("Torque [Nm]", 3.0, 77.0, 40.0),
        "tool_wear": c2.slider("Tool wear [min]", 0, 255, 100),
    }])
    explain(add_features(X))