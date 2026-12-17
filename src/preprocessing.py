import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

MODES = ["TWF", "HDF", "PWF", "OSF", "RNF"]
TYPE_MAP = {"L": 0, "M": 1, "H": 2}
FEATURES = ["type", "air_temp", "process_temp", "rpm", "torque", "tool_wear",
            "power", "temp_diff", "strain"]


def add_features(df):
    df["power"] = df["torque"] * df["rpm"] * 2 * np.pi / 60
    df["temp_diff"] = df["process_temp"] - df["air_temp"]
    df["strain"] = df["tool_wear"] * df["torque"]
    return df


if __name__ == "__main__":
    df = pd.read_csv("data/ai4i2020.csv")

    # Remove the 27 contradictory rows
    n = df[MODES].sum(axis=1)
    bad = ((df["Machine failure"] == 1) & (n == 0)) | ((df["Machine failure"] == 0) & (n > 0))
    df = df[~bad].copy()

    # Short names, encode type, add features, keep only useful columns
    df.columns = ["UDI", "pid", "type", "air_temp", "process_temp", "rpm",
                  "torque", "tool_wear", "failure"] + MODES
    df["type"] = df["type"].map(TYPE_MAP)
    df = add_features(df)[FEATURES + ["failure"]]

    train, test = train_test_split(df, test_size=0.2, stratify=df["failure"], random_state=42)
    train.to_csv("data/train.csv", index=False)
    test.to_csv("data/test.csv", index=False)
    print(train.shape, test.shape)