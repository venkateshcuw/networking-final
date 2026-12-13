import os
import time
import numpy as np
import flwr as fl
from utils import create_model, get_weights, set_weights
from netem import setup_client, tc_stats, get_bytes

client_id = os.environ["CLIENT_ID"]
server_address = os.environ["SERVER_ADDRESS"]
bw = os.environ["BANDWIDTH_MBPS"]
lat = os.environ["LATENCY_MS"]

data = np.load(f"/data/client_{client_id}.npz")
X = data["X"]
y = data["y"]


class Client(fl.client.NumPyClient):
    def get_parameters(self, config):
        return get_weights(create_model())

    def fit(self, parameters, config):
        model = set_weights(create_model(), parameters)
        start = time.perf_counter()
        model.partial_fit(X, y)
        train_time = time.perf_counter() - start
        print(f"client {client_id} round {config['server_round']}: train_time={train_time:.4f}s samples={len(y)}")
        return get_weights(model), len(y), {"train_time": train_time}

    def evaluate(self, parameters, config):
        return 0.0, len(y), {}


setup_client(bw, lat)
print(tc_stats())

fl.client.start_client(
    server_address=server_address,
    client=Client().to_client(),
    insecure=True,
    max_retries=60,
    max_wait_time=120,
)

tx, rx = get_bytes()
print(f"client {client_id} finished, tx_bytes={tx} rx_bytes={rx}")
print(tc_stats())
