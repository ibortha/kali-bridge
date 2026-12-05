# C2 - Block Cipher

En GitHub, cada bloque tiene un botón de copiar arriba a la derecha.
En la terminal de Kali pegá con **Ctrl+Shift+V** y apretá Enter.

> Los ejercicios 1-3 son demos de la primitiva (padding / AES-ECB) sobre datos de ejemplo,
> no tienen un "flag" fijo — la consigna real (clave/dato a cifrar) la da la página de seclab
> para tu instancia. El 4 (Cut and Paste) sí es autocontenido y **no necesita conexión**
> para calcular el payload; solo se necesita red para mandarlo al server.
>
> 📍 **Todo este archivo corre en Kali** — no hace falta SSH a la VM, solo HTTP hacia ella.

---

## 1. Padding (PKCS#7)

```bash
pip install cryptonita
python3 -c "
from cryptonita import B
print(B('hello').pad(16, 'pkcs#7').encode(64))
"
```

---

## 2. AES (ECB)

```bash
python3 -c "
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
from base64 import b64encode

data = b'hello AES'
key = b'a secret 16b key'

cipher = AES.new(key, AES.MODE_ECB)
ct_bytes = cipher.encrypt(pad(data, AES.block_size, style='pkcs7'))
print(b64encode(ct_bytes))
"
```

---

## 3. ECB (bloques repetidos)

```bash
python3 -c "
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
from base64 import b64encode

data = b'AES is very fast and secure, and it is the de facto standard for symmetric encryption.'
key = b'a secret 16b key'

cipher = AES.new(key, AES.MODE_ECB)
ct_bytes = cipher.encrypt(pad(data, AES.block_size, style='pkcs7'))
print(b64encode(ct_bytes))
"
```

---

## 4. Cut and Paste

**Idea**: el ciphertext viaja en modo ECB (cada bloque de 16 bytes se cifra independiente).
Reordenando los bloques cifrados se puede reordenar el JSON plano resultante sin romper el cifrado.
Esto ya se puede calcular **offline, sin tocar la VM** — ya lo resolvimos y el resultado a mandar es:

```
3XX1uoqeoBCVdBAR74VxUIuNzWu2HKSR9xu00q9O2U+OL4U44933AkXAUk+7VDhddTWJlGztLTBRMxu1NLECGq04/x/fEZwjM+qZiIUGOhg=
```

### Todo junto (un solo bloque, requiere red hacia la VM)

```bash
cat > /tmp/ct.py << 'EOF'
import base64
c = base64.b64decode("3XX1uoqeoBCVdBAR74VxUIuNzWu2HKSR9xu00q9O2U/dGqPqyv94m6kPF6R3p3Mjji+FOOPd9wJFwFJPu1Q4XTR7dwBLQ3ivizyb/Yh0Bsl1NYmUbO0tMFEzG7U0sQIarTj/H98RnCMz6pmIhQY6GA==")
b = [c[i:i+16] for i in range(0, len(c), 16)]
new = b[0] + b[1] + b[3] + b[5] + b[6]
print(base64.b64encode(new).decode())
EOF
httpx -m POST -d ctext "$(python3 /tmp/ct.py)" http://10.168.192.7:6128
```

### Paso a paso (si lo de arriba falla)

```bash
python3 /tmp/ct.py          # ver que imprime la línea en base64 de arriba
httpx -m POST -d ctext "$(python3 /tmp/ct.py)" http://10.168.192.7:6128
```
