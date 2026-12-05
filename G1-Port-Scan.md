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

📍 **Kali.** Abrir el `.pcapng` con Wireshark y anotar los puertos que reciben "pings" (SYN) en orden, y cuál tiene intercambio real de paquetes (ese es el puerto SSH final).

```bash
sudo hping3 -S -p <puerto1> -c 1 -q 10.168.192.7
sudo hping3 -S -p <puerto2> -c 1 -q 10.168.192.7
sudo hping3 -S -p <puerto3> -c 1 -q 10.168.192.7
sudo hping3 -S -p <puerto4> -c 1 -q 10.168.192.7
sudo hping3 -S -p <puerto5> -c 1 -q 10.168.192.7
sudo hping3 -S -p <puerto6> -c 1 -q 10.168.192.7

ssh -p <puerto_final> evelyn@10.168.192.7
```
