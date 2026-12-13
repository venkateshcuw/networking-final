#!/bin/sh
BW=${BW:-100}
LAT=${LAT:-1}
tc qdisc del dev eth0 root 2>/dev/null
if [ "$1" = "server" ]; then
  tc qdisc add dev eth0 root handle 1: htb default 99
  tc class add dev eth0 parent 1: classid 1:99 htb rate 10gbit quantum 60000
  N=11
  for IP in 172.28.0.11 172.28.0.12 172.28.0.13 172.28.0.14; do
    tc class add dev eth0 parent 1: classid 1:$N htb rate 10gbit quantum 60000
    tc qdisc add dev eth0 parent 1:$N handle $N: netem delay ${LAT}ms rate ${BW}mbit limit 100000
    tc filter add dev eth0 protocol ip parent 1: prio 1 u32 match ip dst $IP/32 flowid 1:$N
    N=$((N+1))
  done
else
  tc qdisc add dev eth0 root netem delay ${LAT}ms rate ${BW}mbit limit 100000
fi
tc -s qdisc show dev eth0
