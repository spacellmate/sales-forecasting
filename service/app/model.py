import numpy as np
from numpy.typing import NDArray

from app.config import ROOT

Vector = NDArray[np.float64]


def sigmoid(x: Vector) -> Vector:
    return 0.5 * (1.0 + np.tanh(x * 0.5))


class SalesModel:
    name = "Mars LSTM-16 v1"

    def __init__(self) -> None:
        with np.load(ROOT / "models" / "lstm.npz", allow_pickle=False) as weights:
            self.mean = float(weights["mean"])
            self.std = float(weights["std"])
            self.input_weights = weights["rnn.weight_ih_l0"][:, 0].astype(float)
            self.hidden_weights = weights["rnn.weight_hh_l0"].astype(float)
            self.bias = weights["rnn.bias_ih_l0"] + weights["rnn.bias_hh_l0"]
            self.linear = weights["output.weight"].astype(float)
            self.offset = weights["output.bias"].astype(float)

    def predict(self, revenue: list[float]) -> list[float]:
        values = (np.asarray(revenue, dtype=float) - self.mean) / self.std
        hidden = np.zeros(self.hidden_weights.shape[1])
        cell = np.zeros_like(hidden)
        for value in values:
            gates = self.input_weights * value + self.hidden_weights @ hidden + self.bias
            input_gate, forget_gate, candidate, output_gate = np.split(gates, 4)
            cell = sigmoid(forget_gate) * cell + sigmoid(input_gate) * np.tanh(candidate)
            hidden = sigmoid(output_gate) * np.tanh(cell)
        output = self.linear @ hidden + self.offset
        return [round(max(0.0, float(x)), 2) for x in output * self.std + self.mean]
