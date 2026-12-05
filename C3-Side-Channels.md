# C3 - Side Channels

En GitHub, cada bloque tiene un botón de copiar arriba a la derecha.
En la terminal de Kali pegá con **Ctrl+Shift+V** y apretá Enter.

## 1. Power Attack

No necesita script: se leen los bits del diagrama SVG a mano y se agrupan de 8 en 8.
Resultado: `seclab{power attack}`

---

## 2. Timing Attack

Objetivo: Explotar diferencias de tiempo en la validación de contraseñas.

> La primera versión (un solo sample por carácter, `r.elapsed.microseconds`) es rápida pero
> ruidosa: un error temprano arruina toda la contraseña porque cada posición depende de la
> anterior. Esta versión toma varias muestras por carácter y se queda con el **mínimo**
> (el ruido de red solo puede sumar atraso, nunca restarlo, así que el mínimo se acerca más
> al tiempo real del servidor), y muestra el top5 de cada posición para ver si la señal es clara.
>
> También tiene `timeout` en la request: sin eso, si el server deja de responder a mitad de
> una conexión, Python se queda esperando **para siempre** en el socket (nos pasó, hubo que
> cortar con Ctrl+C). Con timeout, esa muestra puntual se descarta y sigue con las demás.

### Crear el script

```bash
cat > /tmp/timing.py << 'EOF'
import requests
import string

URL = "http://10.168.192.7:7138"
REPEATS = 15      # muestras por caracter
TIMEOUT = 3       # segundos; evita que una conexión colgada frene todo

def try_password(password: str):
    return requests.get(URL, auth=("admin", password), timeout=TIMEOUT)

def best_time(password: str):
    best = None
    for _ in range(REPEATS):
        try:
            r = try_password(password)
        except requests.exceptions.RequestException:
            continue  # descartamos esta muestra puntual, seguimos con las demas
        if r.status_code != 401:
            return None, r  # contraseña encontrada
        t = r.elapsed.total_seconds()
        if best is None or t < best:
            best = t
    return best, None

def main():
    possible_characters = list(string.ascii_lowercase + string.ascii_uppercase + string.digits)
    password = ""

    pos = 0
    while pos < 12:
        scores = []
        for c in possible_characters:
            t, r = best_time(password + c)
            if r is not None:
                print(password + c)
                return
            if t is not None:  # si las 15 muestras fallaron (timeout), la descartamos
                scores.append((t, c))

        if not scores:
            print(f"[{pos + 1:02d}/12] el server no respondió ninguna muestra, reintentando esta posición")
            continue  # no avanza pos: vuelve a probar la misma posición

        scores.sort(reverse=True)
        best_c = scores[0][1]
        password += best_c
        pos += 1

        top5 = ", ".join(f"{c!r}:{t*1000:.1f}ms" for t, c in scores[:5])
        print(f"[{pos:02d}/12] password={password}  top5=[{top5}]")

    print(password)

if __name__ == "__main__":
    main()
EOF
```

### Correrlo

Tarda más que la versión de un solo sample (15 muestras x 62 caracteres x 12 posiciones), pero
el "top5" que imprime en cada paso sirve para ver si hay señal real o si una posición quedó dudosa:

```bash
python3 /tmp/timing.py
```

### Verificar la contraseña encontrada

Reemplazá `PASSWORD` por lo que imprimió `timing.py` (no es un valor fijo, lo calcula el script):

```bash
curl -u admin:PASSWORD http://10.168.192.7:7138
```

---

## 3. Padding Oracle Attack

### Crear el script

```bash
cat > /tmp/padding_oracle.py << 'EOF'
import binascii
import requests

BASE: str = "http://10.168.192.7:7195"

def get_q() -> tuple[bytes, bytearray]:
    r: requests.Response = requests.get(f"{BASE}/encrypt")
    r.raise_for_status()
    b: bytes = binascii.unhexlify(r.text.strip())
    nonce: bytes = b[:12]
    c_bytes: bytearray = bytearray(b[12:])
    return nonce, c_bytes

def get_oracle(nonce: bytes, c_bytes: bytearray) -> int:
    r: requests.Response = requests.get(f"{BASE}/verify", params={"q": (nonce + c_bytes).hex()})
    return r.status_code

def recover_cookie() -> bytes:
    nonce, c = get_q()
    rec: list[int] = [0] * 15
    t_prev: int = 0x01

    for k in range(1, 16):
        t: int = k + 1
        base: bytearray = bytearray(c)
        delta_all: int = t_prev ^ t
        for j in range(k):
            base[-1 - j] ^= delta_all
        idx: int = -1 - k
        for g in range(256):
            trial: bytearray = bytearray(base)
            trial[idx] ^= g ^ t
            s = get_oracle(nonce, trial)
            if s in (403, 200):
                rec[-k] = g
                c = trial
                t_prev = t
                break
        val: int = rec[-k]
        print(f"[{k:02d}/15] {chr(val)} (0x{val:02x})")
    return bytes(rec)

def get_flag(cookie: str) -> None:
    r: requests.Response = requests.get(f"{BASE}/flag", params={"q": cookie}, timeout=(3, 10))
    print("\n/flag ->", r.status_code, "->", r.text.strip())

def main() -> None:
    cookie: str = recover_cookie().decode("utf-8")
    print("-------------------------------")
    print("Cookie:", cookie)
    get_flag(cookie)

if __name__ == "__main__":
    main()
EOF
```

### Correrlo

```bash
python3 /tmp/padding_oracle.py
```

---

## 4. CRIME Attack

### Crear el script

```bash
cat > /tmp/crime.py << 'EOF'
import requests, string

URL = "http://10.168.192.7:7422"
ALPH = string.ascii_letters + string.digits + " -<>{}"
K = 8

def L(q):
    return int(requests.get(URL, params={"q": q}).headers["Content-Length"])

known = "seclab{"

while len(known) < 23:
    base = L(known * K)
    best = min((L((known + c) * K) - base, c) for c in ALPH if c not in known)[1]
    known += best
    print(known)
EOF
```

### Correrlo

```bash
python3 /tmp/crime.py
```
