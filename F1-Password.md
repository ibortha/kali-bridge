# F1 - Password

En GitHub, cada bloque tiene un botón de copiar arriba a la derecha.
En la terminal de Kali pegá con **Ctrl+Shift+V** y apretá Enter.

> Todo esto necesita la VM levantada (`10.168.192.7`) y, en algunos casos, archivos que da
> la página de seclab (la foto del shoulder surfing, el `shadow` para crackear, `rockyou.txt.gz`).
> No hay nada precalculable offline.

---

## 1. Shoulder Surfing

📍 **Kali.** La password está anotada en una esquina de la foto que da la consigna de seclab,
mezclada entre las notas de Taylor — no tiene nada que ver con la matemática de alrededor.

> Ya la leí en la foto: `AkOP!tri`. Si tu instancia te da otra foto, va a tener otra password
> escrita de la misma forma (letras + símbolo suelto en una esquina).

```bash
ssh -p 2260 Kim@10.168.192.7
# password: AkOP!tri
```

---

## 2. Batman (reutilización de contraseñas)

📍 **Kali.** La consigna da la password vieja de Kim (`batmanred7`, antes de que la cambiara por
la del ejercicio 1) y dice que busquemos, en el `shadow` filtrado, qué otro usuario tiene
exactamente el mismo salt+hash que Kim (o sea, nunca cambió esa password vieja).

Script para no comparar las 75 líneas a ojo — agrupa usuarios por hash y te dice quién comparte
el de Kim:

```bash
cat > /tmp/f1_batman.py << 'EOF'
import collections

with open("shadow") as f:
    lines = [l.strip() for l in f if l.strip()]

by_hash = collections.defaultdict(list)
kim_hash = None
for line in lines:
    user, rest = line.split(":", 1)
    hashpart = rest.split(":")[0]
    by_hash[hashpart].append(user)
    if user == "Kim":
        kim_hash = hashpart

print("hash de Kim:", kim_hash)
print("otros usuarios con el mismo hash:", [u for u in by_hash[kim_hash] if u != "Kim"])
EOF
python3 /tmp/f1_batman.py
```

> Ya lo corrí con el `shadow` que me pasaste: `Kim` y `Spence` tienen el mismo
> `$5$verysecuresalt$lPulvsJF.LD5TPTTb.O3QaZKNv5c12CXZHAY2FzwvM/` — Spence nunca cambió la
> password vieja de Kim. Si tu `shadow` es distinto, el script de arriba te da el usuario real.

```bash
ssh -p 2260 Spence@10.168.192.7
# password: batmanred7
```

---

## 3. PW Cracking (diccionario)

📍 **Kali, en `~/Descargas`** (ahí tenés el `shadow` que bajaste de seclab). El `rockyou.txt.gz`
**no** hay que bajarlo de ningún lado — ya viene en la VM de Kali en `/usr/share/wordlists/`.

```bash
cp /usr/share/wordlists/rockyou.txt.gz .
gunzip -k rockyou.txt.gz
head -n 7000 rockyou.txt > mini-rockyou.txt
```

`hashcat -m 7400` necesita el hash sin los `:::::::` finales que tiene `/etc/shadow` — nos
quedamos solo con usuario y hash:

```bash
cut -d: -f1,2 shadow > hashes.txt
```

Si `hashcat` tira `clGetPlatformIDs(): CL_PLATFORM_NOT_FOUND_KHR` / `No OpenCL, HIP or CUDA
compatible platform found` (pasa porque la VM no tiene GPU pasada, y sin esto no hay ni CPU como
backend): instalar el runtime OpenCL para CPU una sola vez:

```bash
sudo apt install -y pocl-opencl-icd
```

```bash
hashcat -m 7400 -a 0 -O -o found.txt hashes.txt mini-rockyou.txt --username
# found.txt: usuario:password
```

📍 **Kali** → con la password de `found.txt`, conectate a la VM:

```bash
ssh -p 2260 Maynard@10.168.192.7
```

---

## 4. XKCD 936 (reglas de mutación)

📍 **Kali, en la misma carpeta que `hashes.txt`/`mini-rockyou.txt`** (del ejercicio 3). Regla
`c$1$2$3$!` = capitaliza la primera letra + agrega "123!" al final.

```bash
printf '%s\n' 'c$1$2$3$!' > rule
hashcat -m 7400 -a 0 -r rule -O -o found.txt hashes.txt mini-rockyou.txt --username
```

📍 **Kali** → con la password de `found.txt`:

```bash
ssh -p 2260 Cox@10.168.192.7
```
