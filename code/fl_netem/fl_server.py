import os
import json
import time
import numpy as np
import flwr as fl
from flwr.common import ndarrays_to_parameters, parameters_to_ndarrays
from flwr.server.strategy import FedAvg
from sklearn.metrics import accuracy_score, f1_score, log_loss, classification_report, confusion_matrix
from utils import create_model, get_weights, set_weights, classes, class_names
from netem import setup_server, tc_stats, get_bytes, ping

condition = os.environ["CONDITION"]
slug = os.environ["CONDITION_SLUG"]
bw = os.environ["BANDWIDTH_MBPS"]
lat = os.environ["LATENCY_MS"]
num_rounds = int(os.environ["NUM_ROUNDS"])
client_ips = os.environ["CLIENT_IPS"].split(",")

test = np.load("/data/test.npz")
X_test = test["X"]
y_test = test["y"]


def evaluate(server_round, weights, config):
    model = set_weights(create_model(), weights)
    proba = model.predict_proba(X_test)
    pred = model.predict(X_test)
    loss = log_loss(y_test, proba, labels=classes)
    acc = accuracy_score(y_test, pred)
    macro = f1_score(y_test, pred, average="macro")
    weighted = f1_score(y_test, pred, average="weighted")
    return float(loss), {"accuracy": float(acc), "macro_f1": float(macro), "weighted_f1": float(weighted)}


def param_bytes(params):
    return sum(len(t) for t in params.tensors)


class MyFedAvg(FedAvg):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.results = {}
        self.ping_ms = None
        self.start_time = None
        self.end_time = None
        self.final_weights = None
        self.round_start = 0
        self.bytes_start = (0, 0)

    def configure_fit(self, server_round, parameters, client_manager):
        if self.ping_ms is None:
            client_manager.wait_for(len(client_ips))
            self.ping_ms = {}
            for ip in client_ips:
                self.ping_ms[ip] = ping(ip)
            print("ping RTT (ms):", self.ping_ms)
        fit_ins = super().configure_fit(server_round, parameters, client_manager)
        down = 0
        for client, ins in fit_ins:
            down += param_bytes(ins.parameters)
        self.results[server_round] = {"round": server_round, "payload_down_bytes": down}
        self.bytes_start = get_bytes()
        self.round_start = time.perf_counter()
        if self.start_time is None:
            self.start_time = self.round_start
        return fit_ins

    def aggregate_fit(self, server_round, results, failures):
        round_time = time.perf_counter() - self.round_start
        tx, rx = get_bytes()
        train_times = [res.metrics["train_time"] for client, res in results]
        up = 0
        for client, res in results:
            up += param_bytes(res.parameters)

        r = self.results[server_round]
        r["round_time_s"] = round_time
        r["max_client_train_time_s"] = max(train_times)
        r["mean_client_train_time_s"] = sum(train_times) / len(train_times)
        r["communication_time_s"] = round_time - max(train_times)
        r["payload_up_bytes"] = up
        r["payload_total_bytes"] = r["payload_down_bytes"] + up
        r["wire_tx_bytes"] = tx - self.bytes_start[0]
        r["wire_rx_bytes"] = rx - self.bytes_start[1]
        r["wire_total_bytes"] = r["wire_tx_bytes"] + r["wire_rx_bytes"]
        r["clients_completed"] = len(results)
        r["failures"] = len(failures)

        t = time.perf_counter()
        params, metrics = super().aggregate_fit(server_round, results, failures)
        r["aggregation_time_s"] = time.perf_counter() - t
        self.final_weights = parameters_to_ndarrays(params)
        print(f"round {server_round}: round_time={round_time:.4f}s train_time={max(train_times):.4f}s "
              f"comm_time={r['communication_time_s']:.4f}s payload_bytes={r['payload_total_bytes']} "
              f"wire_bytes={r['wire_total_bytes']}")
        return params, metrics

    def evaluate(self, server_round, parameters):
        t = time.perf_counter()
        res = super().evaluate(server_round, parameters)
        if res is not None and server_round > 0:
            loss, m = res
            r = self.results[server_round]
            r["loss"] = loss
            r["accuracy"] = m["accuracy"]
            r["macro_f1"] = m["macro_f1"]
            r["weighted_f1"] = m["weighted_f1"]
            r["eval_time_s"] = time.perf_counter() - t
            self.end_time = time.perf_counter()
            print(f"round {server_round}: accuracy={m['accuracy']:.4f} macro_f1={m['macro_f1']:.4f} "
                  f"weighted_f1={m['weighted_f1']:.4f}")
        return res


print(f"Condition: {condition} | bandwidth {bw} Mbit/s | latency {lat} ms")
setup_server(bw, lat, client_ips)
print(tc_stats())

strategy = MyFedAvg(
    fraction_fit=1.0,
    fraction_evaluate=0.0,
    min_fit_clients=4,
    min_evaluate_clients=0,
    min_available_clients=4,
    accept_failures=False,
    evaluate_fn=evaluate,
    on_fit_config_fn=lambda rnd: {"server_round": rnd},
    initial_parameters=ndarrays_to_parameters(get_weights(create_model())),
)

t0 = time.perf_counter()
fl.server.start_server(
    server_address="0.0.0.0:8080",
    config=fl.server.ServerConfig(num_rounds=num_rounds),
    strategy=strategy,
)
wall_time = time.perf_counter() - t0
total_time = strategy.end_time - strategy.start_time
print(f"total training time: {total_time:.3f}s")

model = set_weights(create_model(), strategy.final_weights)
pred = model.predict(X_test)
names = [str(n) for n in class_names]
print(classification_report(y_test, pred, labels=classes, target_names=names, digits=4, zero_division=0))
report = classification_report(y_test, pred, labels=classes, target_names=names, output_dict=True, zero_division=0)
cm = confusion_matrix(y_test, pred, labels=classes)

final_tc = tc_stats()
print(final_tc)

output = {
    "condition": condition,
    "bandwidth_mbps": float(bw),
    "latency_ms": float(lat),
    "num_rounds": num_rounds,
    "total_training_time_s": total_time,
    "server_wall_time_s": wall_time,
    "ping_rtt_ms": strategy.ping_ms,
    "rounds": [strategy.results[k] for k in sorted(strategy.results)],
    "classification_report": report,
    "confusion_matrix": cm.tolist(),
    "class_names": names,
    "tc_server_final": final_tc,
}
with open(f"/results/{slug}.json", "w") as f:
    json.dump(output, f, indent=2)
