#!/bin/bash
# Uso: bash send.sh [IP]   (default 10.168.192.7)
IP="${1:-10.168.192.7}"
httpx -m POST -d ctext "$(python3 "$(dirname "$0")/ct.py")" "http://$IP:6128"
