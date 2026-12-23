#!/bin/sh
# runs the example and compares it with the stored report
cd "$(dirname "$0")/.." || exit 2
( python3 jq_lite.py '.orders[]' orders.json --where 'status==paid' --select id,total --format tsv
) 2>&1 | diff - tests/expected.txt && echo ok
