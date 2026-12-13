import numpy as np
from sklearn.linear_model import SGDClassifier

init = np.load("/data/init.npz")
X0 = init["X0"]
y0 = init["y0"]
classes = init["classes"]
class_names = init["class_names"]


def create_model():
    model = SGDClassifier(loss="log_loss", learning_rate="constant", eta0=0.001, random_state=42)
    model.partial_fit(X0, y0, classes=classes)
    return model


def get_weights(model):
    return [model.coef_.copy(), model.intercept_.copy()]


def set_weights(model, weights):
    model.coef_ = weights[0].copy()
    model.intercept_ = weights[1].copy()
    return model
