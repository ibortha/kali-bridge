# I2 - Reversing

En GitHub, cada bloque tiene un botón de copiar arriba a la derecha.
En la terminal de Kali pegá con **Ctrl+Shift+V** y apretá Enter.

> Necesita los binarios de cada ejercicio, que los da la página de seclab (o están en la VM).
> Si no estás en x86-64 para correr el ELF, usar [GitHub Codespaces](https://github.com/codespaces).
> Nada de esto se puede resolver sin el binario en mano.
>
> 📍 **Todo este archivo corre en Kali** (o en Codespaces si no estás en x86-64) — no hace
> falta SSH a la VM.

---

## 1. Grep Me

**Flag: `seclab{C and C++ prOgramS 4Re M0rE dyN4mic Th4N YOU 7hInK}`**

```bash
strings grepme | grep "seclab"
```

---

## 2. Debug Me

El script corre gdb en modo batch (sin consola interactiva), parsea el valor de `key` que
imprime, y corre el binario con ese valor — un solo paso, sin copiar nada a mano:

```bash
chmod +x ./debugme
cat > /tmp/i2_debugme.sh << 'EOF'
#!/bin/bash
OUT=$(gdb -q --batch \
  -ex 'break generate_secret_key' \
  -ex 'run AAA' \
  -ex 'finish' \
  -ex 'print key' \
  ./debugme 2>/dev/null)
echo "$OUT"
KEY=$(echo "$OUT" | grep '^\$1 =' | sed -E 's/.*"(.*)".*/\1/; t; s/^\$1 = //')
echo "key extraida: $KEY"
./debugme "$KEY"
EOF
chmod +x /tmp/i2_debugme.sh
/tmp/i2_debugme.sh
```

---

## 3. Patch Me

En vez de `objdump` a ojo + `hexedit` a mano, un script busca la instrucción `cmp $0x1,%eax`,
saca su file offset del propio `objdump`, y le cambia el último byte (`01` → `00`) directo en
el archivo:

```bash
cat > /tmp/i2_patchme.py << 'EOF'
import re, subprocess

out = subprocess.run(["objdump", "-d", "patchme"], capture_output=True, text=True).stdout
m = re.search(r'^\s*([0-9a-f]+):\s*([0-9a-f ]+)\s*cmp\s+\$0x1,%eax', out, re.M)
if not m:
    print("No encontré la instrucción 'cmp $0x1,%eax' -- revisar el objdump a mano:")
    print(out)
    raise SystemExit(1)

offset = int(m.group(1), 16)
nbytes = len(m.group(2).split())
print(f"Instrucción en offset 0x{offset:x} ({nbytes} bytes)")

with open("patchme", "r+b") as f:
    f.seek(offset)
    data = bytearray(f.read(nbytes))
    print("bytes actuales:", data.hex())
    if data[-1] != 0x01:
        print("el último byte no es 0x01, revisar a mano:", data.hex())
        raise SystemExit(1)
    data[-1] = 0x00
    f.seek(offset)
    f.write(data)
    print("bytes nuevos:  ", data.hex())
EOF
python3 /tmp/i2_patchme.py
```

Con el binario ya parchado, el siguiente script lee el stack vía gdb (`dump memory` en vez de
leer `x/16cb` a ojo) y corre el binario con el valor leakeado:

```bash
chmod +x ./patchme
cat > /tmp/i2_patchme_run.sh << 'EOF'
#!/bin/bash
rm -f /tmp/i2_stack.bin
gdb -q --batch \
  -ex 'break generate_secret_key' \
  -ex 'run AAA' \
  -ex 'finish' \
  -ex 'dump memory /tmp/i2_stack.bin $sp $sp+16' \
  ./patchme 2>/dev/null
xxd /tmp/i2_stack.bin
KEY=$(python3 -c "d=open('/tmp/i2_stack.bin','rb').read(); print(d.split(b'\x00')[0].decode('latin1'))")
echo "key extraída: $KEY"
./patchme "$KEY"
EOF
chmod +x /tmp/i2_patchme_run.sh
/tmp/i2_patchme_run.sh
```

---

## 4. Hook Me Up (LD_PRELOAD)

```c
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <stdarg.h>
#include <sys/types.h>
#include <sys/ptrace.h>
#include <unistd.h>

static long (*real_ptrace)(enum __ptrace_request, ...);

__attribute__((constructor))
static void init_real(void) {
    real_ptrace = (long (*)(enum __ptrace_request, ...)) dlsym(RTLD_NEXT, "ptrace");
}

unsigned int alarm(unsigned int seconds) {
    return 0;  // neutraliza alarm()
}

long ptrace(enum __ptrace_request request, ...) {
    if (request == PTRACE_TRACEME) {
        static int seen = 0;
        if (!seen) { seen = 1; return 0; }
        errno = EPERM;
        return -1;
    }
    va_list ap;
    va_start(ap, request);
    pid_t pid  = va_arg(ap, pid_t);
    void *addr = va_arg(ap, void *);
    void *data = va_arg(ap, void *);
    va_end(ap);
    if (real_ptrace) return real_ptrace(request, pid, addr, data);
    errno = ENOSYS;
    return -1;
}
```

```bash
gcc -shared -fPIC -O2 -ldl -o poison.so poison.c
chmod +x ./hookme ./poison.so
```

Mismo truco que en Patch Me: `dump memory` en vez de leer `x/16cb` a ojo, y correr el binario
con el valor leakeado en el mismo script:

```bash
cat > /tmp/i2_hookme.sh << 'EOF'
#!/bin/bash
rm -f /tmp/i2_stack2.bin
gdb -q --batch \
  -ex 'set environment LD_PRELOAD ./poison.so' \
  -ex 'break strncmp@plt' \
  -ex 'run AAA' \
  -ex 'finish' \
  -ex 'dump memory /tmp/i2_stack2.bin $sp $sp+16' \
  ./hookme 2>/dev/null
xxd /tmp/i2_stack2.bin
KEY=$(python3 -c "d=open('/tmp/i2_stack2.bin','rb').read(); print(d.split(b'\x00')[0].decode('latin1'))")
echo "key extraída: $KEY"
./hookme "$KEY"
EOF
chmod +x /tmp/i2_hookme.sh
/tmp/i2_hookme.sh
```

---

## 5. Reverse Me

**Flag: `seclab{Now you ar3 S3EiNg the m4TRIx}`**

```bash
objdump -d reverseme | less
```

Traducir el ensamblador a C (o pegarlo en algo como [CodeConvert](https://www.codeconvert.ai/assembly-to-c-converter)) y correr la lógica reconstruida localmente para sacar la key, sin necesidad de ejecutar el binario original.

Si el algoritmo es "alternar +0x40/+0x43 según paridad del índice" (como en el write-up de referencia), la key de 16 bytes resultante es:

```
@DBFDHFJHLJNLPNR
```

```bash
./reverseme @DBFDHFJHLJNLPNR
```

> Si tu binario tiene otra constante/lógica, hay que re-derivarla del desensamblado — esta key
> puntual corresponde al binario del write-up de referencia, no es necesariamente la tuya.
