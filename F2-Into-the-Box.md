# F2 - Into the Box

En GitHub, cada bloque tiene un botón de copiar arriba a la derecha.
En la terminal de Kali pegá con **Ctrl+Shift+V** y apretá Enter.

> Esta categoría no está en el repo de referencia (NicoDeGiacomo/SEGINF-CHALLENGES) — se arma
> acá a medida que la resolvemos en vivo. Todo necesita la VM levantada (`10.168.192.7`).
>
> 📍 **Todo esto corre en Kali** salvo que se indique lo contrario.

---

## 1. Unauthorized

**Flag: `seclab{you m4y SurPrISE hOw M4NY TIMEs 7hi5 7rIvI4L TrICK W0rKs}`**

📍 **Kali, en `~/Descargas`.** La clave que da seclab se llama `alice_ecdsa` pero el contenido
es en realidad `ssh-ed25519` (el nombre del archivo no importa, `ssh` detecta el tipo solo).

```bash
chmod 0600 alice_ecdsa
ssh -p 2331 -i alice_ecdsa alice@10.168.192.7
```

Al conectar tira un banner de "Unauthorized" y corta la conexión (`Connection to ... closed`)
antes de darte una shell. Ese cartel+exit suele estar en un script que solo corre al abrir una
shell **interactiva** de login (tipo `.bash_profile`/`.bashrc` con un `exit` al final) — no en el
login en sí. Pedile a SSH que ejecute un comando directo en vez de una shell interactiva, y ese
script ni se llega a correr:

```bash
ssh -p 2331 -i alice_ecdsa alice@10.168.192.7 "whoami && ls -la ~"
```

```bash
ssh -p 2331 -i alice_ecdsa alice@10.168.192.7 "cat ~/*flag* 2>/dev/null"
```

> Si el `Connection refused` aparece antes de llegar al banner, es que el scenario de seclab no
> está "running" todavía — hay que iniciarlo desde la página (no alcanza con tener el passcode).

---

## 2. The Force be with You

**Flag: `seclab{tHis IS 4 Pr3mI3r Of a command injection, mOre CHaLLENGes Ar3 c0MiNg}`**

📍 **Kali, en `~/Descargas`.** `eve` configuró su SSH del lado del server con `ForceCommand`
apuntando a un script propio: cualquier comando que mandes por SSH se ignora y en su lugar corre
ese script, que solo deja pasar si le pedís exactamente `date`. La idea es que el script valida
el comando con algo tipo `[[ $SSH_ORIGINAL_COMMAND == date* ]]` y después lo ejecuta tal cual
(sin sanitizar) — si el comando empieza con `date` pero tiene un separador de shell después
(`;`, `&&`, `|`), el script lo deja pasar y el segundo comando también se ejecuta:

```bash
chmod 0600 eve_ecdsa
ssh -p 2331 -i eve_ecdsa eve@10.168.192.7 "date; ls -la ~"
```

Con eso viendo el home, sacar el flag:

```bash
ssh -p 2331 -i eve_ecdsa eve@10.168.192.7 "date; cat ~/*flag* 2>/dev/null"
```

> Si `date; ...` no cuela, probar otros separadores de shell en el mismo lugar: `date && ...`,
> `date | ...`, o con substitución de comando tipo `` date `cat ~/flag` ``/`date $(cat ~/flag)`.

---

## 3. You Accept Too Much

📍 **Kali, en `~/Descargas`** (necesitás la clave `bob_ecdsa` que da seclab para este ejercicio).

El server tiene `AcceptEnv LESS*` en su `sshd_config`: eso le dice a sshd que acepte del cliente
cualquier variable de entorno que empiece con `LESS` (`LESSOPEN`, `LESSCLOSE`, `LESSPIPE`) y la
meta en el entorno de la sesión de login. El problema es que `LESSOPEN`/`LESSCLOSE` **son
comandos** — `less` los ejecuta como preprocesador/postprocesador de cualquier archivo que abra.
Si en algún momento de la sesión de bob (manual o automático, por ejemplo un script de bienvenida
que hace `less motd.txt`) se invoca `less`, lo que pusiste en `LESSOPEN` corre como shell.

Por default `ssh` NO manda esas variables aunque el server las acepte — hay que pedírselo
explícitamente con `SendEnv`.

> Confirmado: conectar como `bob` te tira **directo** a un `less` interactivo forzado (ves
> "The owls are not what they seem." y el prompt `(END)`), no hace falta disparar `less` a mano.
> Dentro de ese `less`, el escape de shell clásico (`!bash` + Enter) no abrió una shell — mostró
> la pantalla de ayuda, así que probablemente está deshabilitado (`LESSSECURE`). Por eso el
> camino es `LESSOPEN`, no el bang-escape.

> Dentro del `less` forzado solo se puede `q` (salir) o `h` (ayuda) — no hay prompt de comandos,
> así que no se puede diagnosticar desde ahí adentro. Hay que verificar desde afuera, antes de
> que la sesión caiga en el pager.

**Ojo con `-o SendEnv="A B C"` (comillas con espacios adentro) — un solo `-o` así NO se parsea
como 3 patrones separados, hay que repetir `-o SendEnv=` una vez por variable.** Lo confirmamos
en vivo: con el `-o` de una sola comilla no se mandaba nada (el único log que aparecía era el
header genérico `Sending environment.`, no una línea `Sending env LESSOPEN = ...` real).

También confirmado en vivo: si mandás `LESSOPEN` pero no `LESSSECURE`, el script del server
imprime `LESSSECURE environment variable is unset. Defaulting to LESSSECURE=1` y cierra la
conexión sin llegar a `less` — `LESSSECURE` también empieza con `LESS`, así que **también** hay
que mandarla (en `0`) para que no te bloquee `LESSOPEN`. Ese es el "entre otras" que menciona la
consigna.

Diagnóstico — confirmar que el cliente realmente manda las 4 variables (usamos `-T` para no
quedar colgados en el pager):

```bash
export LESSSECURE=0
export LESSOPEN='|/usr/bin/id #%s'
ssh -v -T -p 2331 -i bob_ecdsa -o SendEnv=LESSOPEN -o SendEnv=LESSCLOSE -o SendEnv=LESSPIPE -o SendEnv=LESSSECURE bob@10.168.192.7 < /dev/null 2>&1 | grep -i "sending env "
```

Si ahí aparecen las líneas `Sending env LESSOPEN = ...` y `Sending env LESSSECURE = ...`, repetir
sin `-T` (con pty) para ver si `less` muestra la salida de `id` en vez de los búhos:

```bash
export LESSSECURE=0
export LESSOPEN='|/usr/bin/id #%s'
ssh -p 2331 -i bob_ecdsa -o SendEnv=LESSOPEN -o SendEnv=LESSCLOSE -o SendEnv=LESSPIPE -o SendEnv=LESSSECURE bob@10.168.192.7
```

Si eso funciona, pasar al payload real:

```bash
export LESSSECURE=0
export LESSOPEN='|/bin/sh -c "id; cat ~/*flag* 2>/dev/null; cat /home/*/*flag* 2>/dev/null" #%s'
export LESSCLOSE='/bin/true'
ssh -p 2331 -i bob_ecdsa -o SendEnv=LESSOPEN -o SendEnv=LESSCLOSE -o SendEnv=LESSPIPE -o SendEnv=LESSSECURE bob@10.168.192.7
```

> Confirmado en vivo: con los `-o SendEnv=` repetidos (uno por variable) y `LESSSECURE=0`, ya no
> aparece el warning/cierre — pero `LESSOPEN` sigue sin tener efecto, seguís viendo los búhos en
> vez de la salida de `id`. Posible causa: `less` solo dispara `LESSOPEN` cuando recibe un
> **nombre de archivo** como argumento; si el script del server hace algo tipo `cat archivo |
> less` (le pasa el contenido por stdin en vez de pasarle el nombre), `LESSOPEN` nunca se activa
> — es una limitación real de `less`, no de la inyección de entorno.
>
> Para confirmar esto, adentro del `less` forzado (conexión normal, sin `-T`) apretar `=` (una
> sola tecla, sin Enter) — te muestra qué archivo cree que está mostrando. Si dice algo como
> `(standard input)` en vez de un path real, confirma que viene por stdin y hay que buscar otro
> vector (por ejemplo `LESSPIPE`, que sí se usa para contenido recibido por un pipe/stdin).
