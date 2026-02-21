from db import get_db
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

def train_and_predict():
    conn = get_db()
    df = pd.read_sql("SELECT cpu, gpu, ram, temp, power FROM server_data", conn)
    conn.close()

    if len(df) < 20:
        return {"message": "Not enough data for ML prediction"}

    X = df[["cpu", "gpu", "ram", "temp"]]
    y = df["power"]

    model = RandomForestRegressor(
        n_estimators=100,
        max_depth=10,
        random_state=42
    )
    model.fit(X, y)

    prediction = model.predict([X.mean().tolist()])[0]

    return {
        "predicted_power": round(float(prediction), 2),
        "model": "RandomForest"
    }
