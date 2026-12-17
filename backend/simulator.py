import time

import pandas as pd
import requests

API = "http://127.0.0.1:8000"
SENSORS = ["air_temp", "process_temp", "rpm", "torque", "tool_wear"]
TYPES = {"L": 0, "M": 1, "H": 2}

test = pd.read_csv("data/test.csv")                    # real measurements the model never saw
machines = requests.get(f"{API}/machines").json()      # the 24 machines

while True:                                            # stop with Ctrl + C
    for m in machines:
        same_type = test[test["type"] == TYPES[m["product_type"]]]
        row = same_type.sample(1).iloc[0]              # random measurement of the same product type
        r = requests.post(f"{API}/readings", json={"machine_id": m["id"], **row[SENSORS].to_dict()}).json()
        print(f"{m['id']}  risk {r['risk']:.2f}  {'ALERT' if r['prediction'] else ''}")
    time.sleep(5)                                      # wait 5 s, then next round