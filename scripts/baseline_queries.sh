#!/usr/bin/env bash
# Baseline queries (grep + awk) over the synthetic logs. Usage: scripts/baseline_queries.sh [logdir]
D="${1:-logs}"

echo "=== AUTH.LOG ==="
echo "-- event counts"
echo -n "Accepted:        "; grep -c "Accepted" "$D/auth.log"
echo -n "Failed (all):    "; grep -c "Failed password" "$D/auth.log"
echo -n "Failed (invalid user): "; grep -c "Failed password for invalid user" "$D/auth.log"
echo -n "Failed (valid user):   "; grep "Failed password for" "$D/auth.log" | grep -vc "invalid user"
echo "-- accepted logins per day"
grep "Accepted" "$D/auth.log" | awk '{print $1, $2}' | sort | uniq -c
echo "-- accepted by auth method"
grep "Accepted" "$D/auth.log" | awk '{print $7}' | sort | uniq -c
echo "-- accepted logins by hour (top)"
grep "Accepted" "$D/auth.log" | awk '{split($3,t,":"); print t[1]}' | sort | uniq -c | sort -k2n
echo "-- accepted source: internal 10.x vs VPN 192.0.2.x"
grep "Accepted" "$D/auth.log" | awk '{ip=$(NF-3); if (ip ~ /^10\./) a["internal"]++; else a["vpn"]++} END{for(k in a) print k, a[k]}'
echo "-- accepted per user"
grep "Accepted" "$D/auth.log" | awk '{print $9}' | sort | uniq -c | sort -rn
echo "-- failed sources (top)"
grep "Failed password" "$D/auth.log" | awk '{for(i=1;i<=NF;i++) if($i=="from") print $(i+1)}' | sort | uniq -c | sort -rn | head
echo "-- invalid usernames tried"
grep "Invalid user" "$D/auth.log" | awk '{print $8}' | sort | uniq -c | sort -rn
echo "-- max failures from one IP in one day"
grep "Failed password" "$D/auth.log" | awk '{for(i=1;i<=NF;i++) if($i=="from") ip=$(i+1); c[$1" "$2" "ip]++} END{for(k in c) print c[k], k}' | sort -rn | head -3

echo
echo "=== ACCESS.LOG ==="
echo -n "Total requests: "; wc -l < "$D/access.log"
echo "-- requests per day"
awk -F'[][]' '{split($2,t,":"); print t[1]}' "$D/access.log" | sort | uniq -c
echo "-- status class mix"
awk '{print substr($9,1,1)"xx"}' "$D/access.log" | sort | uniq -c
echo "-- status codes"
awk '{print $9}' "$D/access.log" | sort | uniq -c | sort -rn
echo "-- requests by hour"
awk -F'[][]' '{split($2,t,":"); print t[2]}' "$D/access.log" | sort | uniq -c | sort -k2n
echo "-- methods"
awk '{gsub(/"/,"",$6); print $6}' "$D/access.log" | sort | uniq -c
echo "-- top 404 paths"
awk '$9==404{print $7}' "$D/access.log" | sort | uniq -c | sort -rn | head
echo "-- top 403 paths"
awk '$9==403{print $7}' "$D/access.log" | sort | uniq -c | sort -rn | head
echo "-- sources of 403s"
awk '$9==403{print $1}' "$D/access.log" | sort | uniq -c | sort -rn
echo "-- curl user-agent hits (non-browser)"
grep -c '"curl/' "$D/access.log"
echo "-- 5xx count"
awk '$9 ~ /^5/' "$D/access.log" | wc -l

echo
echo "=== WINDOWS_EVENTS.CSV ==="
echo "-- event id counts"
awk -F, 'NR>1{print $3}' "$D/windows_events.csv" | sort | uniq -c | sort -rn
echo "-- 4624 by account"
awk -F, '$3==4624{print $7}' "$D/windows_events.csv" | sort | uniq -c | sort -rn
echo "-- 4624 by hour (UTC)"
awk -F, '$3==4624{print substr($2,12,2)}' "$D/windows_events.csv" | sort | uniq -c
echo "-- 4625 failures per day/account"
awk -F, '$3==4625{print substr($2,1,10), $7}' "$D/windows_events.csv" | sort | uniq -c
echo "-- service account logons"
grep -c "svc_backup" "$D/windows_events.csv"
