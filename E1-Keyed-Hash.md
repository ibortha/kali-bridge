# E1 - Keyed Hash

En GitHub, cada bloque tiene un botón de copiar arriba a la derecha.
En la terminal de Kali pegá con **Ctrl+Shift+V** y apretá Enter.

> Todo esto pega contra la VM levantada (`10.168.192.7`). Los valores de ejemplo de abajo
> son los que vi en el write-up de referencia — probablemente tu server te devuelva
> ciphertext/nonce/signature distintos la primera vez que hagas `/sign`, así que hay que
> recalcular con esos valores reales, no copiar los de acá literal.
>
> 📍 **Todo este archivo corre en Kali** — todo es HTTP (`curl`/`python3`/`requests`) hacia la
> VM, no hace falta SSH en ningún punto.

---

## 1. Not a MAC

Un hash sin clave no sirve como MAC: cualquiera puede recalcularlo.

```bash
printf "flag=1" | base64
# ZmxhZz0x
printf 'flag=1' | openssl dgst -md5 -binary | base64
# Cy4KbuQuee1e2qbwwHYYPA==

curl -X POST -d 'msg=ZmxhZz0x' -d 'sig=Cy4KbuQuee1e2qbwwHYYPA==' http://10.168.192.7:6412
```

---

## 2. Nonce

Replay de un mensaje firmado (el servidor firma con nonce, no hay clave secreta real todavía):

```bash
curl -X POST -d 'msg=ZmxhZz0x' http://10.168.192.7:6190/sign
# devuelve Ciphertext / Nonce / Signature

curl -X POST -d 'msg=<ciphertext_devuelto>' -d 'sig=<signature_devuelta>' -d 'nonce=<nonce_devuelto>' http://10.168.192.7:6190/verify
```

---

## 3. Bitflipping

En CTR, `C = P ⊕ keystream(nonce)`. Conociendo un par (P0, C0) se recupera el keystream y se puede forjar cualquier C1 para el P1 que uno quiera. Como el "MAC" es MD5 sin clave, se recalcula sobre P1 directo.

```bash
printf "AAAAAA" | base64
# QUFBQUFB
curl -X POST -d 'msg=QUFBQUFB' http://10.168.192.7:7190/sign
# anotar Ciphertext (C0) y Nonce
```

```python
import requests, base64, hashlib

P0 = b"AAAAAA"
P1 = b"flag=1"

ct_b64 = "<ciphertext devuelto>"
nonce_b64 = "<nonce devuelto>"

C0 = base64.b64decode(ct_b64)
C1 = bytes(a ^ b ^ c for a, b, c in zip(C0, P0, P1))
CF = base64.b64encode(C1).decode()
SIG = base64.b64encode(hashlib.md5(P1).digest()).decode()

v = requests.post("http://10.168.192.7:7190/verify", data={"msg": CF, "sig": SIG, "nonce": nonce_b64})
print(v.text)
```

---

## 4. Extension Attack

MD5(k||m) es vulnerable a length-extension: podemos firmar `m || glue || extra` sin conocer la clave.

```bash
# Capturar un mensaje firmado, ej: msg=foobar, sig=dCwlqxyzNMk8OAI1Ty6HnQ==
echo 'dCwlqxyzNMk8OAI1Ty6HnQ==' | base64 -d | xxd -p -c 100
# 742c25ab1cb334c93c3802354f2e879d

git clone https://github.com/eid3t1c/Hash_Extender
cd Hash_Extender && git checkout c0bae987b5 && cd Hash_Extender
sudo pip install --break-system-packages .
cd hash_extender
python Length_Extender.py
```

Input en el prompt interactivo:
```
Select Hash Function >  MD5
Insert Signature >  742c25ab1cb334c93c3802354f2e879d
Insert Known Data [Leave Empty if None] >  foobar
Insert Extra Data >  flag=1
Insert Key Length >  16
```

Te da el "New Message" (con padding MD5 embebido) y la "New Signature". Convertir y mandar:

```bash
printf "%b" 'foobar\x80\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\xb0\x00\x00\x00\x00\x00\x00\x00flag=1' | base64 -w0

printf '<new_signature_hex>' | xxd -r -p | base64 -w0

curl -X POST -d 'msg=<new_message_b64>' -d 'sig=<new_signature_b64>' http://10.168.192.7:3178/verify
```

> Nota: el largo del padding (cantidad de `\x00` y el byte `\xb0`/longitud al final) depende del
> largo de `foobar` + key length; Hash_Extender te lo arma solo, no es fijo.

---

## 5. Combo Attacks

Combina el 3 y el 4: usamos length-extension para firmar `foobar||glue||flag=1`, y bit-flipping en CTR para forzar que el ciphertext descifre justo a ese mensaje extendido.

```bash
printf "foobar" | base64   # Zm9vYmFy
curl -X POST -d 'msg=Zm9vYmFy' http://10.168.192.7:5412/sign
# anotar Ciphertext (C0), Nonce, Signature

echo '<signature_b64>' | base64 -d | xxd -p -c 100   # sig en hex para Hash_Extender
```

Correr `Length_Extender.py` igual que en el ejercicio 4 (key length 16, known data = foobar, extra = flag=1). Te da el mensaje extendido y la nueva firma.

```bash
# Pedir un segundo /sign con un mensaje del mismo largo que el extendido (relleno de B's)
curl -X POST -d 'msg=<foobar + relleno base64, mismo largo que el mensaje extendido>' http://10.168.192.7:5412/sign
# anotar Ciphertext (m0) y Nonce
```

```python
import base64

def b64fix(s): return s + "=" * (-(len(s.strip()) % 4))

cL = base64.b64decode(b64fix("<mensaje extendido en base64, el que armó Hash_Extender>"))
m0 = base64.b64decode(b64fix("<ciphertext del segundo /sign>"))
m1 = base64.b64decode(b64fix("<mensaje con relleno de B's que mandaste, en base64>"))

forge = bytes(a ^ b ^ c for a, b, c in zip(cL, m0, m1))
print(base64.b64encode(forge).decode())
```

```bash
# El '+' de la URL debe ir url-encoded como %2B
curl -X POST -d 'msg=<ciphertext_forjado>' -d 'sig=<nueva_signature>' -d 'nonce=<nonce_del_segundo_sign>' http://10.168.192.7:5412/verify
```
