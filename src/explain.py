import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap


def shap_values(model, X):
    sv = shap.TreeExplainer(model)(X)
    return sv[:, :, 1] if len(sv.shape) == 3 else sv   # keep the "failure" class


def save(name):
    plt.savefig(f"results/{name}.png", dpi=150, bbox_inches="tight")
    plt.close()


if __name__ == "__main__":
    model = joblib.load("models/best_model.joblib")
    test = pd.read_csv("data/test.csv")
    X, y = test.drop(columns="failure"), test["failure"].to_numpy()
    sv = shap_values(model, X)

    # Global explanations
    shap.plots.bar(sv, show=False)
    save("shap_importance")
    shap.plots.beeswarm(sv, show=False)
    save("shap_beeswarm")
    shap.plots.scatter(sv[:, "power"], color=sv, show=False)
    save("shap_dependence_power")

    # Local explanations: one machine of each case
    pred = model.predict(X)
    cases = {"detected": (y == 1) & (pred == 1),
             "missed": (y == 1) & (pred == 0),
             "false_alarm": (y == 0) & (pred == 1)}
    for name, mask in cases.items():
        idx = np.where(mask)[0]
        print(name, len(idx))
        if len(idx) > 0:
            shap.plots.waterfall(sv[idx[0]], show=False)
            save(f"shap_{name}")