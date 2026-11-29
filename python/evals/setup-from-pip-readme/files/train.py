import json
import time

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

X = np.random.randn(500, 4)
y = (X[:, 0] + 0.5 * X[:, 1] + np.random.randn(500) * 0.3 > 0).astype(int)

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2)

model = LogisticRegression()
model.fit(X_train, y_train)

metrics = {
    "accuracy": float(model.score(X_test, y_test)),
    "coef": model.coef_.tolist(),
    "trained_at": time.time(),
}

json.dump(metrics, open("metrics.json", "w"))
print(metrics)
