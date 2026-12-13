import re
import subprocess


def run(cmd):
    print(cmd)
    subprocess.run(cmd, shell=True, check=True)


def setup_client(bw, lat):
    run("tc qdisc del dev eth0 root 2>/dev/null || true")
    run(f"tc qdisc add dev eth0 root netem delay {lat}ms rate {bw}mbit limit 100000")


def setup_server(bw, lat, client_ips):
    run("tc qdisc del dev eth0 root 2>/dev/null || true")
    run("tc qdisc add dev eth0 root handle 1: htb default 99")
    run("tc class add dev eth0 parent 1: classid 1:99 htb rate 10gbit quantum 60000")
    for i, ip in enumerate(client_ips):
        n = 11 + i
        run(f"tc class add dev eth0 parent 1: classid 1:{n} htb rate 10gbit quantum 60000")
        run(f"tc qdisc add dev eth0 parent 1:{n} handle {n}: netem delay {lat}ms rate {bw}mbit limit 100000")
        run(f"tc filter add dev eth0 protocol ip parent 1: prio 1 u32 match ip dst {ip}/32 flowid 1:{n}")


def tc_stats():
    out = subprocess.run("tc -s qdisc show dev eth0", shell=True, capture_output=True, text=True)
    return out.stdout


def get_bytes():
    tx = int(open("/sys/class/net/eth0/statistics/tx_bytes").read())
    rx = int(open("/sys/class/net/eth0/statistics/rx_bytes").read())
    return tx, rx


def ping(ip):
    out = subprocess.run(f"ping -c 5 -i 0.2 -q {ip}", shell=True, capture_output=True, text=True).stdout
    m = re.search(r"= [\d.]+/([\d.]+)/", out)
    if m:
        return float(m.group(1))
    return None
