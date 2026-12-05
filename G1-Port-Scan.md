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
nmap 10.168.192.7 -p- --min-rtt-timeout 10s --max-rtt-timeout 30s --initial-rtt-timeout 10s --max-retries 2
# ej: 46330/tcp open unknown
ssh -p 46330 charlie@10.168.192.7
```

> Sin `--max-retries 2` esto tarda ~5 horas (confirmado en vivo: nmap reintenta 10 veces por
> default contra los puertos que el firewall dropea, y con estos timeouts tan largos eso suma
> muchísimo). Con `--max-retries 2` baja mucho el total sin perder el puerto real — el puerto
> que SÍ responde no necesita tantos reintentos para detectarse.

---

## 4. Knock Knock (port knocking)

📍 **Kali.** Un solo script con `scapy` hace todo: lee el `.pcapng`, saca el orden de los SYN y
cuál puerto tuvo intercambio real (ese es el SSH final), manda los knocks con `hping3` en ese
orden, y se conecta por SSH al puerto final — sin copiar puertos a mano entre pasos.

```bash
cat > /tmp/g1_knock.py << 'EOF'
import sys, os, glob, subprocess
from collections import defaultdict
from scapy.all import rdpcap, TCP, IP

VM_IP = "10.168.192.7"
SSH_USER = "evelyn"

if len(sys.argv) > 1:
    PCAP = sys.argv[1]
else:
    candidatos = glob.glob(os.path.expanduser("~/Descargas/*.pcapng"))
    if not candidatos:
        sys.exit("No encontré ningún .pcapng en ~/Descargas -- pasá la ruta como argumento: python3 /tmp/g1_knock.py /ruta/real.pcapng")
    PCAP = candidatos[0]
    print("Usando:", PCAP)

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

real_ports = [port for port, fl in flows.items() if len(fl) > 1 and len(set(fl)) > 1]
print("Orden de SYN:", syn_order)
print("Puertos con intercambio real:", real_ports)

if len(real_ports) != 1:
    sys.exit("No encontré exactamente un puerto con intercambio real -- revisar a mano los datos de arriba.")

final_port = real_ports[0]
knock_ports = [p for p in syn_order if p != final_port]

print(f"\nSecuencia de knocks: {knock_ports}")
print(f"Puerto final: {final_port}")

for p in knock_ports:
    subprocess.run(["sudo", "hping3", "-S", "-p", str(p), "-c", "1", "-q", VM_IP])

os.execvp("ssh", ["ssh", "-p", str(final_port), f"{SSH_USER}@{VM_IP}"])
EOF
python3 /tmp/g1_knock.py
```

Si falta `scapy`: `sudo apt install -y python3-scapy`. Si tenés más de un `.pcapng` en
`~/Descargas` o lo guardaste en otro lado, pasale la ruta real como argumento:
`python3 /tmp/g1_knock.py ~/Descargas/el_nombre_real.pcapng`.
