# E1 - Keyed Hash

En GitHub, cada bloque tiene un botón de copiar arriba a la derecha.
En la terminal de Kali pegá con **Ctrl+Shift+V** y apretá Enter.

> Todo esto pega contra la VM levantada (`10.168.192.7`). Del 2 al 5 los scripts hacen
> `/sign` + el cálculo + `/verify` en un solo paso — no hay que copiar valores a mano
> entre comandos, el script los lee de la respuesta del server. Si falta el módulo:
> `sudo apt install -y python3-requests`.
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

Replay de un mensaje firmado (el servidor firma con nonce, no hay clave secreta real todavía).
La clave del ejercicio: a `/verify` hay que mandarle el **mensaje original** (`msg`), no el
campo "Ciphertext" que devuelve `/sign` — son cosas distintas.

```bash
cat > /tmp/e1_nonce.py << 'EOF'
import requests, base64, re

URL = "http://10.168.192.7:6190"
msg_b64 = base64.b64encode(b"flag=1").decode()

r = requests.post(f"{URL}/sign", data={"msg": msg_b64})
print("sign:", r.text)
f = dict(re.findall(r'(\w+)\s*[:=]\s*(\S+)', r.text))
sig = f.get("Signature") or f.get("sig")
nonce = f.get("Nonce") or f.get("nonce")

v = requests.post(f"{URL}/verify", data={"msg": msg_b64, "sig": sig, "nonce": nonce})
print("verify:", v.text)
EOF
python3 /tmp/e1_nonce.py
```

---

## 3. Bitflipping

En CTR, `C = P ⊕ keystream(nonce)`. Conociendo un par (P0, C0) se recupera el keystream y se puede
forjar cualquier C1 para el P1 que uno quiera. Como el "MAC" es MD5 sin clave, se recalcula sobre
P1 directo.

```bash
cat > /tmp/e1_bitflip.py << 'EOF'
import requests, base64, re, hashlib

URL = "http://10.168.192.7:7190"
P0 = b"AAAAAA"
P1 = b"flag=1"

r = requests.post(f"{URL}/sign", data={"msg": base64.b64encode(P0).decode()})
print("sign:", r.text)
f = dict(re.findall(r'(\w+)\s*[:=]\s*(\S+)', r.text))
C0 = base64.b64decode(f["Ciphertext"])
nonce_b64 = f["Nonce"]

C1 = bytes(a ^ b ^ c for a, b, c in zip(C0, P0, P1))
msg_b64 = base64.b64encode(C1).decode()
sig_b64 = base64.b64encode(hashlib.md5(P1).digest()).decode()

v = requests.post(f"{URL}/verify", data={"msg": msg_b64, "sig": sig_b64, "nonce": nonce_b64})
print("verify:", v.text)
EOF
python3 /tmp/e1_bitflip.py
```

---

## 4. Extension Attack

MD5(k||m) es vulnerable a length-extension: podemos firmar `m || glue || extra` sin conocer la
clave. El script implementa el length-extension de MD5 en Python puro (mismo algoritmo que
`Hash_Extender`), así que no hace falta clonar ni compilar esa herramienta.

```bash
cat > /tmp/e1_extend.py << 'EOF'
import requests, base64, re, struct, math

URL = "http://10.168.192.7:3178"
KEY_LEN = 16
KNOWN = b"foobar"
EXTRA = b"flag=1"

def md5_padding(msg_len):
    pad = b'\x80'
    pad += b'\x00' * ((56 - (msg_len + 1) % 64) % 64)
    pad += struct.pack('<Q', msg_len * 8)
    return pad

_S = [7,12,17,22]*4 + [5,9,14,20]*4 + [4,11,16,23]*4 + [6,10,15,21]*4
_K = [int(abs(math.sin(i+1))*2**32) & 0xffffffff for i in range(64)]

def md5_compress(state, block):
    A, B, C, D = state
    M = struct.unpack('<16I', block)
    for i in range(64):
        if i < 16:
            F = (B & C) | (~B & D); g = i
        elif i < 32:
            F = (D & B) | (~D & C); g = (5*i + 1) % 16
        elif i < 48:
            F = B ^ C ^ D; g = (3*i + 5) % 16
        else:
            F = C ^ (B | ~D); g = (7*i) % 16
        F = (F + A + _K[i] + M[g]) & 0xffffffff
        A, D, C = D, C, B
        s = _S[i]
        B = (B + ((F << s | F >> (32 - s)) & 0xffffffff)) & 0xffffffff
    return [(x+y) & 0xffffffff for x, y in zip(state, [A, B, C, D])]

def md5_extend(orig_digest_hex, key_len, known_data, extra):
    state = list(struct.unpack('<4I', bytes.fromhex(orig_digest_hex)))
    total_orig_len = key_len + len(known_data)
    glue = md5_padding(total_orig_len)
    new_total_len = total_orig_len + len(glue) + len(extra)
    msg = extra + md5_padding(new_total_len)
    for i in range(0, len(msg), 64):
        state = md5_compress(state, msg[i:i+64])
    return glue, struct.pack('<4I', *state).hex()

import json

def extract_fields(text):
    text = text.strip()
    try:
        return {k.lower(): str(v) for k, v in json.loads(text).items()}
    except Exception:
        pass
    fields = {k.lower(): v for k, v in re.findall(r'(\w+)\s*[:=]\s*(\S+)', text)}
    if not fields:
        tokens = [t for t in re.split(r'\s+', text) if len(t) > 8]
        if len(tokens) == 1:
            fields["signature"] = tokens[0]
    return fields

r = requests.post(f"{URL}/sign", data={"msg": base64.b64encode(KNOWN).decode()})
print("sign:", repr(r.text))
f = extract_fields(r.text)
print("parsed fields:", f)
sig_field = f.get("signature") or f.get("sig") or f.get("hash") or f.get("mac")
sig_hex = base64.b64decode(sig_field).hex()

glue, new_sig_hex = md5_extend(sig_hex, KEY_LEN, KNOWN, EXTRA)
new_msg = KNOWN + glue + EXTRA
new_msg_b64 = base64.b64encode(new_msg).decode()
new_sig_b64 = base64.b64encode(bytes.fromhex(new_sig_hex)).decode()

v = requests.post(f"{URL}/verify", data={"msg": new_msg_b64, "sig": new_sig_b64})
print("verify:", v.text)
EOF
python3 /tmp/e1_extend.py
```

> `KEY_LEN = 16` es el largo de clave asumido en el write-up de referencia. Si tu `/verify`
> devuelve error, probá otros largos típicos (8, 32) cambiando esa línea.

---

## 5. Combo Attacks

Combina el 3 y el 4: usamos length-extension para firmar `foobar || glue || flag=1` sin conocer
la clave, y bitflipping en CTR para forzar que el ciphertext descifre justo a ese mensaje
extendido (pedimos un segundo `/sign` con relleno de B's del mismo largo, para tener un par
plaintext/ciphertext bajo el mismo keystream).

```bash
cat > /tmp/e1_combo.py << 'EOF'
import requests, base64, re, struct, math

URL = "http://10.168.192.7:5412"
KEY_LEN = 16
KNOWN = b"foobar"
EXTRA = b"flag=1"

def md5_padding(msg_len):
    pad = b'\x80'
    pad += b'\x00' * ((56 - (msg_len + 1) % 64) % 64)
    pad += struct.pack('<Q', msg_len * 8)
    return pad

_S = [7,12,17,22]*4 + [5,9,14,20]*4 + [4,11,16,23]*4 + [6,10,15,21]*4
_K = [int(abs(math.sin(i+1))*2**32) & 0xffffffff for i in range(64)]

def md5_compress(state, block):
    A, B, C, D = state
    M = struct.unpack('<16I', block)
    for i in range(64):
        if i < 16:
            F = (B & C) | (~B & D); g = i
        elif i < 32:
            F = (D & B) | (~D & C); g = (5*i + 1) % 16
        elif i < 48:
            F = B ^ C ^ D; g = (3*i + 5) % 16
        else:
            F = C ^ (B | ~D); g = (7*i) % 16
        F = (F + A + _K[i] + M[g]) & 0xffffffff
        A, D, C = D, C, B
        s = _S[i]
        B = (B + ((F << s | F >> (32 - s)) & 0xffffffff)) & 0xffffffff
    return [(x+y) & 0xffffffff for x, y in zip(state, [A, B, C, D])]

def md5_extend(orig_digest_hex, key_len, known_data, extra):
    state = list(struct.unpack('<4I', bytes.fromhex(orig_digest_hex)))
    total_orig_len = key_len + len(known_data)
    glue = md5_padding(total_orig_len)
    new_total_len = total_orig_len + len(glue) + len(extra)
    msg = extra + md5_padding(new_total_len)
    for i in range(0, len(msg), 64):
        state = md5_compress(state, msg[i:i+64])
    return glue, struct.pack('<4I', *state).hex()

def parse(text):
    return dict(re.findall(r'(\w+)\s*[:=]\s*(\S+)', text))

# 1) firmar "foobar" para sacar la Signature (sin clave) y poder extenderla
r1 = requests.post(f"{URL}/sign", data={"msg": base64.b64encode(KNOWN).decode()})
print("sign#1 (foobar):", r1.text)
f1 = parse(r1.text)
sig_hex = base64.b64decode(f1["Signature"]).hex()

glue, new_sig_hex = md5_extend(sig_hex, KEY_LEN, KNOWN, EXTRA)
cL = KNOWN + glue + EXTRA
new_sig_b64 = base64.b64encode(bytes.fromhex(new_sig_hex)).decode()

# 2) segundo /sign con relleno de B's, mismo largo que cL, para sacar su
#    ciphertext (m0) y nonce bajo ese mismo keystream
m1 = KNOWN + b"B" * (len(cL) - len(KNOWN))
r2 = requests.post(f"{URL}/sign", data={"msg": base64.b64encode(m1).decode()})
print("sign#2 (relleno B):", r2.text)
f2 = parse(r2.text)
m0 = base64.b64decode(f2["Ciphertext"])
nonce_b64 = f2["Nonce"]

# 3) bitflip: forge = cL XOR m1 XOR m0, bajo el nonce del segundo /sign
forge = bytes(a ^ b ^ c for a, b, c in zip(cL, m1, m0))
forge_b64 = base64.b64encode(forge).decode()

v = requests.post(f"{URL}/verify", data={"msg": forge_b64, "sig": new_sig_b64, "nonce": nonce_b64})
print("verify:", v.text)
EOF
python3 /tmp/e1_combo.py
```
