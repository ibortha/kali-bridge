# C1 - Stream Cipher

En GitHub, cada bloque tiene un botón de copiar arriba a la derecha.
En la terminal de Kali pegá con **Ctrl+Shift+V** y apretá Enter.

> Los 5 primeros ejercicios son **100% offline**: el ciphertext ya viene fijo en el enunciado,
> no hace falta tocar la VM ni tener internet. Ya los resolví y dejo el flag de cada uno
> abajo, más el script por si querés verificarlo vos mismo. El 6 (MT19937) necesita un
> `ciphertext`/`header.txt` que baja la página de seclab (instancia por equipo), así que
> ese sí hay que resolverlo con conexión.
>
> 📍 **Todo este archivo corre en Kali** — no hace falta SSH a la VM en ningún punto.

---

## 1. Encoding

**Flag: `seclab{7his I5 Jus7 A w4RmIng UP}`**

```bash
echo "c2VjbGFiezdoaXMgSTUgSnVzNyBBIHc0Um1JbmcgVVB9" | base64 -d
```

---

## 2. XOR

**Flag: `seclab{iN xoR w3 Tru5t}`**

```bash
python3 -c "
import base64
def xor_decrypt(cipher_b64, key):
    cb = base64.b64decode(cipher_b64)
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(cb)).decode()
print(xor_decrypt('EBcaHBUNGBs3UAwAMVIOQ1Q7EQdMBAk=', b'crypto'))
"
```

---

## 3. KPT (Partial Known-Plaintext)

**Flag: `seclab{rEp3A7inG KEY is VUlNeRab1E 70 know Pl4iN7ExT aT7ACK}`** (key recuperada: `f\xdc\xe1_\xb3=\xea`)

```bash
python3 -c "
import base64
c = base64.b64decode('FbmCM9JfkRSZkWzyCoMIm8EU9mTKD6/BCeZRpAOOgD2CeMpR7ME03VKdRoyNa9pz3SOktX/Sad0nn6oi')
known = b'seclab{'
key = bytes([c[i] ^ known[i] for i in range(7)])
pt  = bytes(c[i] ^ key[i % 7] for i in range(len(c)))
print('key =', key)
print(pt.decode())
"
```

---

## 4. Bruteforcing

**Flag: `seclab{SM41L k3Y sP4C3 I5 VEry 345Y to CRAck}`** (clave de 9 bytes, con 1 byte recuperado por fuerza bruta)

```bash
python3 -c "
import base64
c = base64.b64decode('6qLfwiD7b3+GrfbwjiqqTQy4yfP/nWHQIQyd3LXFjnKtIXXr7aic7RPYd0e2')
key_length = 9
key = [None] * key_length
known = b'seclab{'
for i in range(len(known)):
    key[i] = c[i] ^ known[i]
key[(len(c)-1) % 9] = c[-1] ^ ord('}')

def decrypt1(c, key):
    return bytes(c[i] ^ key[i % len(key)] for i in range(len(c)))

for b in range(256):
    key[7] = b
    pt = decrypt1(c, key)
    try:
        s = pt.decode('utf-8')
    except UnicodeDecodeError:
        continue
    if s.startswith('seclab{') and s.endswith('}') and 'CRAck' in s and all(32 <= ord(ch) <= 126 for ch in s):
        print(bytes(key), s)
"
```

---

## 5. Not a PRNG

**Flag: `seclab{uSe S74nd4RD crYPTO 1ib5, 41W4yS, NEVer YOUr oWn}`** (seed encontrada: `1710986171`, epoch del 2024-03-20)

```bash
python3 -c "
import base64, random
c = base64.b64decode('LU121a5FdPmwCsZ96VPg8kncEC9XUj4Zvoklt05k+zLsCG+251aDs1J1hs1OTJoUJze26OpLBAI=')
for seed in range(1710892800, 1713582000):
    rnd = random.Random(seed)
    ks = rnd.randbytes(len(c))
    flag = bytes(a ^ b for a, b in zip(c, ks))
    if b'seclab{' in flag:
        print(seed, flag)
        break
"
```

---

## 6. MT19937 (necesita conexión)

Clonar el estado del Mersenne Twister a partir de los primeros 624 números de 4 bytes filtrados por un header conocido, y usar la continuación del PRNG para descifrar el resto.

`ciphertext` y `header.txt` los da la página del challenge (son por instancia/equipo), así que esto no se puede precalcular sin conexión.

```bash
pip install cryptonita
python3 << 'EOF'
from cryptonita import B
from cryptonita.attacks.prng import clone_mt19937
import struct

cipher = open('ciphertext', 'rt').read()
c = B(cipher, encoding=64)

text = open('header.txt', 'rt').read()
t = B(text)

partial_key = c[:len(t)] ^ t

prefix = partial_key[:624*4].tobytes()
numbers = struct.unpack(">624I", prefix)

g = clone_mt19937(numbers)

cont_nums = []
for n in g:
    cont_nums.append(n)
    if len(cont_nums) == 1000:
        break

cont_bytes = struct.pack(">1000I", *cont_nums)

c_left = c[624*4:]
pt_tail = c_left ^ B(cont_bytes[:len(c_left)])

print(pt_tail.decode())
EOF
```
