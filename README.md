CSC6410 - Federated IDS on Edge-IIoTset with Flower and tc/netem

Setup: 1 Flower server + 4 clients, 5 rounds, FedAvg, SGDClassifier.
Network conditions are set with tc/netem inside Docker containers (Linux).
Conditions: Baseline (100 Mbit/s, 1 ms), Low bandwidth (1 Mbit/s, 1 ms),
High latency (100 Mbit/s, 100 ms), Combined (1 Mbit/s, 100 ms).

To run: start Docker Desktop, then run Research avanigadda.ipynb from top to bottom.

Files:
1. Source code - Research avanigadda.ipynb, code/fl_netem/*.py
2. Flower server - code/fl_netem/fl_server.py
3. Flower client - code/fl_netem/fl_client.py (utils.py has the model)
4. tc/netem - code/fl_netem/netem.py, code/fl_netem/tc_netem_commands.sh
5. Per-round results - code/fl_netem/results/fl_netem_per_round_results.csv
6. Classification reports - code/fl_netem/results/classification_report_<condition>.csv
7. Confusion matrices - code/fl_netem/results/confusion_matrix_<condition>.csv, figures/figure7_fl_netem_confusion_matrices.png
8. Network measurements - code/fl_netem/results/fl_netem_network_measurements.csv, tc_qdisc_stats_<condition>.txt
9. Timing logs - code/fl_netem/results/fl_netem_timing_log.txt, <condition>_logs.txt
10. requirements.txt - code/fl_netem/requirements.txt
11. Config - code/fl_netem/experiment_config.json, Dockerfile, docker-compose.yml
12. Screenshots - code/fl_netem/results/screenshots/

Summary of all conditions: code/fl_netem/results/fl_netem_summary.csv
