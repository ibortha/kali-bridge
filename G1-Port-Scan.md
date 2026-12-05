# G1 - Port Scan

En GitHub, cada bloque tiene un botón de copiar arriba a la derecha.
En la terminal de Kali pegá con **Ctrl+Shift+V** y apretá Enter.

> Todo esto necesita la VM levantada (`10.168.192.7`). El único con un archivo adicional es
> el 4 (el `.pcapng`, lo da la página de seclab) — ese sí hay que analizarlo para sacar los
> puertos, no está precalculado acá.

---

## 1. Zapatilla

📍 **Kali**

```bash
ssh -p 42 alice@10.168.192.7
```

---

## 2. Mapper

📍 **Kali**

```bash
nmap 10.168.192.7
# 3128/tcp open squid-http
ssh -p 3128 alice@10.168.192.7
```

---

## 3. Drop (firewall descarta paquetes)

📍 **Kali**

```bash
nmap 10.168.192.7 -p- --min-rtt-timeout 10s --max-rtt-timeout 30s --initial-rtt-timeout 10s
# ej: 46330/tcp open unknown
ssh -p 46330 charlie@10.168.192.7
```

---

## 4. Knock Knock (port knocking)

📍 **Kali.** En vez de abrir el `.pcapng` en Wireshark a mano, un script con `scapy` saca solo
el orden de los SYN y cuál puerto tuvo intercambio real de paquetes (ese es el puerto SSH final):

```bash
cat > /tmp/g1_knock.py << 'EOF'
import sys
from collections import defaultdict
from scapy.all import rdpcap, TCP, IP

import glob, os

if len(sys.argv) > 1:
    PCAP = sys.argv[1]
else:
    candidatos = glob.glob(os.path.expanduser("~/Descargas/*.pcapng"))
    if not candidatos:
        sys.exit("No encontré ningún .pcapng en ~/Descargas -- pasá la ruta como argumento: python3 /tmp/g1_knock.py /ruta/real.pcapng")
    PCAP = candidatos[0]
    print("Usando:", PCAP)

VM_IP = "10.168.192.7"

pkts = rdpcap(PCAP)
flows = defaultdict(list)
syn_order = []

for p in pkts:
    if IP in p and TCP in p and p[IP].dst == VM_IP:
        port = p[TCP].dport
        flags = str(p[TCP].flags)
        flows[port].append(flags)
        if flags == "S" and port not in syn_order:
            syn_order.append(port)

print("Orden de puertos con SYN (secuencia de knocks):", syn_order)

print("\nPuertos con intercambio real (mas de un paquete o mas de un flag distinto):")
for port, flaglist in flows.items():
    if len(flaglist) > 1 and len(set(flaglist)) > 1:
        print(f"  puerto {port}: {len(flaglist)} paquetes, flags {flaglist}")
EOF
python3 /tmp/g1_knock.py
```

Si falta `scapy`: `sudo apt install -y python3-scapy`. Si tenés más de un `.pcapng` en
`~/Descargas` o lo guardaste en otro lado, pasale la ruta real como argumento:
`python3 /tmp/g1_knock.py ~/Descargas/el_nombre_real.pcapng`.

**Importante**: el script de abajo (`g1_knock.sh`) necesita los puertos reales que imprimió el
script de arriba — no lo corras todavía si arriba no te tiró ningún puerto (vas a tener los
placeholders `<puerto1>` literales y te va a tirar error de sintaxis). Completalos con los
números reales y recién ahí corré esto:

```bash
cat > /tmp/g1_knock.sh << 'EOF'
#!/bin/bash
PUERTOS=(<puerto1> <puerto2> <puerto3> <puerto4> <puerto5> <puerto6>)
FINAL=<puerto_final>

for p in "${PUERTOS[@]}"; do
  sudo hping3 -S -p "$p" -c 1 -q 10.168.192.7
done

ssh -p "$FINAL" evelyn@10.168.192.7
EOF
chmod +x /tmp/g1_knock.sh
/tmp/g1_knock.sh
```
