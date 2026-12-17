import joblib
import pandas as pd

from explain import shap_values
from preprocessing import FEATURES, TYPE_MAP, add_features

model = joblib.load("models/best_model.joblib")


def predict(product_type, air_temp, process_temp, rpm, torque, tool_wear):
    X = pd.DataFrame([{"type": TYPE_MAP[product_type], "air_temp": air_temp,
                       "process_temp": process_temp, "rpm": rpm,
                       "torque": torque, "tool_wear": tool_wear}])
    X = add_features(X)[FEATURES]
    risk = model.predict_proba(X)[0, 1]
    reasons = pd.Series(shap_values(model, X)[0].values, index=FEATURES)
    return risk, reasons.sort_values(key=abs, ascending=False)


if __name__ == "__main__":
    risk, reasons = predict("L", 302, 310.5, 1340, 60, 200)
    print(f"Failure risk: {risk:.2f}")
    print(reasons.head(5).round(3))