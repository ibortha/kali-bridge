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

```bash
strings grepme | grep "seclab"
```

---

## 2. Debug Me

```bash
chmod +x ./debugme
gdb -q ./debugme
```
```
(gdb) break generate_secret_key
(gdb) run AAA
(gdb) finish
(gdb) print key
```
```bash
./debugme <key_impresa_por_gdb>
```

---

## 3. Patch Me

```bash
objdump -d patchme
# buscar algo como: cmp $0x1,%eax   (anotar el file offset)

sudo apt install ncurses-hexedit
hexedit patchme
# Ctrl+T -> ir al offset encontrado, cambiar 01 -> 00, Ctrl+X para guardar
```

```bash
chmod +x ./patchme
gdb -q ./patchme
```
```
(gdb) break generate_secret_key
(gdb) run AAA
(gdb) finish
(gdb) x/16cb $sp
```
```bash
./patchme <key_leida_del_stack>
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
gdb -q ./hookme
```
```
(gdb) set environment LD_PRELOAD ./poison.so
(gdb) b strncmp@plt
(gdb) run AAA
(gdb) finish
(gdb) x/16cb $sp
```
```bash
./hookme <key_leida_del_stack>
```

---

## 5. Reverse Me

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
