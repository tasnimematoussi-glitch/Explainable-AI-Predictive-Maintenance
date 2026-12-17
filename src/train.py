import joblib
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (ConfusionMatrixDisplay, accuracy_score, f1_score,
                             precision_score, recall_score, roc_auc_score)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

train, test = pd.read_csv("data/train.csv"), pd.read_csv("data/test.csv")
X_train, y_train = train.drop(columns="failure"), train["failure"]
X_test, y_test = test.drop(columns="failure"), test["failure"]
ratio = (y_train == 0).sum() / y_train.sum()

models = {
    "Dummy": DummyClassifier(strategy="most_frequent"),
    "Logistic Regression": make_pipeline(
        StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=1000)),
    "Random Forest": RandomForestClassifier(
        n_estimators=300, class_weight="balanced", random_state=42, n_jobs=-1),
    "XGBoost": XGBClassifier(
        n_estimators=300, learning_rate=0.1, max_depth=5,
        scale_pos_weight=ratio, eval_metric="logloss", random_state=42),
}

scores = {}
for name, model in models.items():
    model.fit(X_train, y_train)
    pred, proba = model.predict(X_test), model.predict_proba(X_test)[:, 1]
    scores[name] = [accuracy_score(y_test, pred),
                    precision_score(y_test, pred, zero_division=0),
                    recall_score(y_test, pred),
                    f1_score(y_test, pred, zero_division=0),
                    roc_auc_score(y_test, proba)]

table = pd.DataFrame(scores, index=["Accuracy", "Precision", "Recall", "F1", "ROC-AUC"]).T.round(3)
table.to_csv("results/model_comparison.csv")
print(table)

best = table["F1"].idxmax()
ConfusionMatrixDisplay.from_estimator(models[best], X_test, y_test, cmap="Blues")
plt.savefig("results/confusion_matrix.png", dpi=150)
joblib.dump(models[best], "models/best_model.joblib")
print("Best model:", best)