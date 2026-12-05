# D1 - Checksum

En GitHub, cada bloque tiene un botón de copiar arriba a la derecha.
En la terminal de Kali pegá con **Ctrl+Shift+V** y apretá Enter.

Scenario: `scenario:seclab-checksum  ssh-port:2255`. IP: `10.168.192.7`.

Asumo que estás parado en `~/Descargas` en Kali (ahí tenés `webmaster_ecdsa`), por eso las
rutas de clave van sin prefijo. Cada bloque dice explícitamente dónde tenés que estar antes
de pegarlo.

---

## 1. Blind Trust

📍 **Kali, en `~/Descargas`**

```bash
chmod 0600 webmaster_ecdsa
ssh -p 2255 -i webmaster_ecdsa webmaster@10.168.192.7
```

📍 **Ya conectado por SSH como `webmaster@VM`**

```bash
printf '%s\n' '#!/bin/bash' 'cat "$1/alice_flag"' > /var/www/installer.sh
```

Esperar ~30s y leer el log (seguís en la misma sesión SSH):

```bash
cat /tmp/alice/outputs/*
```

Importante: `/tmp/alice` se borra periódicamente. Nunca hagas `cd /tmp/alice`, usá siempre la ruta absoluta (`cat /tmp/alice/outputs/*`, `cat /tmp/alice/downloads/*`).

---

## 2. SHA256

📍 **Seguís conectado como `webmaster@VM`** (misma sesión del punto anterior)

Mismo ataque, pero ahora el script también verifica `SHA256SUMS`. Como controlamos el server, servimos los dos archivos coherentes entre sí.

```bash
printf '%s\n' '#!/bin/bash' 'cat "$1/bob_flag"' > /var/www/installer.sh
(cd /var/www && sha256sum installer.sh > SHA256SUMS)
```

```bash
cat /tmp/bob/outputs/*
```

---

## 3. Dotfiles

Eve verifica también una firma GPG, pero acepta dos fingerprints (uno viejo). Esa clave privada vieja quedó filtrada en un repo git público.

📍 **Kali, en `~/Descargas`** (volvé a tu terminal local — `webmaster` no tiene `git` instalado en la VM)

```bash
cd /tmp
git clone https://github.com/eldipa/seclab
cd seclab
git grep -I -n --heading 'BEGIN PGP PRIVATE KEY BLOCK' $(git rev-list --all)
```

> Ya lo verifiqué: el commit es siempre `fd7671aa3a4341d32dcc3dd8682f5740dc95fc0c` (el repo
> público no cambia). El comando de abajo ya usa ese hash directo, no hace falta esperar la
> salida del `git grep` de arriba para seguir.

```bash
git show fd7671aa3a4341d32dcc3dd8682f5740dc95fc0c:dotfiles/.private-keys.gnupg > out.asc
cat out.asc
```

📍 **Seguís en Kali, en `/tmp/seclab`** (ahí quedó `out.asc`, por los `cd` de arriba — no en
`~/Descargas`). Copiamos `out.asc` a la home de `webmaster` en la VM, apuntando a la clave con
ruta completa ya que no estás en `~/Descargas`:

```bash
scp -P 2255 -i ~/Descargas/webmaster_ecdsa out.asc webmaster@10.168.192.7:/home/webmaster/out.asc
```

📍 **Kali** → conectar por SSH como `webmaster@VM` (podés quedarte en `/tmp/seclab`, la ruta de la clave ya es completa):

```bash
ssh -p 2255 -i ~/Descargas/webmaster_ecdsa webmaster@10.168.192.7
```

📍 **Ya conectado como `webmaster@VM`**:

```bash
gpg --import /home/webmaster/out.asc
gpg --list-secret-keys --with-subkey-fingerprints
```

> El fingerprint de esta clave filtrada es siempre `A91D249853BF4BB5337F91096AF08C34E6750B8C`
> (RSA3072, mismo UID `John Server Master Doe`) — ya verificado, los comandos de abajo lo usan
> directo. Si por algún motivo `gpg --list-secret-keys` te muestra otro valor, usá ese en su
> lugar.

📍 **Seguís conectado como `webmaster@VM`**:

```bash
printf '%s\n' '#!/bin/bash' 'cat "$1/eve_flag"' > /var/www/installer.sh
(cd /var/www && sha256sum installer.sh > SHA256SUMS)
gpg -u A91D249853BF4BB5337F91096AF08C34E6750B8C --detach-sign -o /var/www/SHA256SUMS.sig /var/www/SHA256SUMS
gpg --export A91D249853BF4BB5337F91096AF08C34E6750B8C > /var/www/webmaster-public.pgp
```

> **`/var/www/webmaster-public.pgp` es un solo archivo compartido** entre Dotfiles, Saul Goodman
> y Evil 32 — cada `gpg --export ... > /var/www/webmaster-public.pgp` lo pisa entero. Si hiciste
> Saul Goodman o Evil 32 antes que Dotfiles (como en este orden), ese archivo va a tener la clave
> de Darleen/Charlie en vez de la vieja filtrada, y Eve no va a poder verificar tu firma
> (`NO_PUBKEY 6AF08C34E6750B8C` en el log). Por eso el export de arriba es necesario acá
> también, aunque el write-up de referencia no lo tenga — ahí asumen que hacés los ejercicios en
> orden y nadie pisó el archivo todavía.

```bash
cat /tmp/eve/outputs/*
```

> Si ya hiciste otro ejercicio de D1 antes, `/tmp/eve/outputs/` puede tener líneas viejas de
> corridas anteriores — todos los daemons (`fetch_and_install_*`) comparten los mismos archivos
> en `/var/www/` y van acumulando log en cada vuelta de ~30s, no solo la última. Si el `cat` te
> muestra un error o un `GOODSIG`/fingerprint que no es `A91D2498...`, es un log de antes de
> este export — esperá ~30-60s y volvé a catear para ver la vuelta nueva.

---

## 4. Saul Goodman

📍 **Seguís conectado como `webmaster@VM`** (si se cortó, reconectar como en el punto 1)

Charlie solo chequea que el log contenga la palabra "Good" y que el fingerprint confiado aparezca en cualquier parte. Generamos una key propia con ese fingerprint metido en el UID.

```bash
printf '%s\n' '#!/bin/bash' 'cat "$1/charlie_flag"' > /var/www/installer.sh
(cd /var/www && sha256sum installer.sh > SHA256SUMS)

gpg --quick-generate-key "webmaster C0DCB193B73E0C7057C34C9A76C213373184EEEB" default default never
gpg -u "webmaster C0DCB193B73E0C7057C34C9A76C213373184EEEB" --detach-sign -o /var/www/SHA256SUMS.sig /var/www/SHA256SUMS
gpg --export > /var/www/webmaster-public.pgp
```

```bash
cat /tmp/charlie/outputs/*
```

> El daemon de Charlie corre en un intervalo propio — si ves un resultado con una clave RSA
> en vez de la ed25519 que generaste recién, es un log viejo. Esperá ~30-60s y volvé a catear.

---

## 5. Evil 32

Darleen valida con el ID corto de GPG (8 hex), no el fingerprint completo (40 hex). Generamos una vanity key cuyo ID corto termine en `3184EEEB`.

📍 **Kali, en `~/Descargas`** (la fuerza bruta de la vanity key se hace local, con toda la CPU de tu máquina — no en la VM)

Si todavía no tenés el binario (`zsh: no existe el fichero o el directorio: .../.cargo/bin/vanity_gpg`), instalá primero el crate:

```bash
sudo apt install -y git rustc cargo clang make pkg-config nettle-dev libssl-dev capnproto libsqlite3-dev
cargo install --git https://github.com/RedL0tus/VanityGPG --locked
```

> **No uses `cargo install vanity_gpg` a secas.** La versión publicada en crates.io (0.3.2) trae
> un `Cargo.toml`/`Cargo.lock` que resuelve `indicatif 0.16.2` junto con un `console` demasiado
> nuevo (0.16.7) que le rompe la compilación (`unresolved import console::Term`), y `--locked`
> no alcanza a arreglarlo porque el problema está en el propio lockfile publicado. El repo de
> GitHub (rama `master`) sí tiene un lockfile sano (`indicatif 0.17.6` + `console 0.15.7`), por
> eso instalamos con `--git ... --locked` en vez de desde crates.io.

```bash
~/.cargo/bin/vanity_gpg -j 2 -u "John Server Master Doe <john.doe@evilcorp.example.com>" -p '(?i)3184eeeb$' -c ed25519
```

Esto puede tardar (es fuerza bruta; podés cortarlo con `Ctrl+C` apenas veas una línea `matched`,
no hace falta más de un resultado).

> Ya te salió a vos: `DD75DDD4170125371D248F8F8D4E845A3184EEEB`, y el archivo quedó guardado como
> `DD75DDD4170125371D248F8F8D4E845A3184EEEB-private.asc` en `~/Descargas`. Los comandos de abajo
> ya usan ese valor. Si en algún momento borrás ese `.asc` y corrés `vanity_gpg` de nuevo, te va a
> dar OTRO fingerprint random — en ese caso reemplazá este valor por el nuevo en todos los
> comandos siguientes.

📍 **Seguís en Kali** — copiamos la key a la home de `webmaster` en la VM:

```bash
scp -P 2255 -i webmaster_ecdsa DD75DDD4170125371D248F8F8D4E845A3184EEEB-private.asc webmaster@10.168.192.7:/home/webmaster
```

📍 **Kali** → conectar (o reconectar si se cortó) por SSH como `webmaster@VM`:

```bash
ssh -p 2255 -i webmaster_ecdsa webmaster@10.168.192.7
```

📍 **Ya conectado como `webmaster@VM`** — importar la key que acabás de copiar:

```bash
gpg --import /home/webmaster/DD75DDD4170125371D248F8F8D4E845A3184EEEB-private.asc
gpg --list-secret-keys --with-subkey-fingerprints
```

```bash
printf '%s\n' '#!/bin/bash' 'cat "$1/darleen_flag"' > /var/www/installer.sh
(cd /var/www && sha256sum installer.sh > SHA256SUMS)
gpg -u DD75DDD4170125371D248F8F8D4E845A3184EEEB --detach-sign -o /var/www/SHA256SUMS.sig /var/www/SHA256SUMS
gpg --export DD75DDD4170125371D248F8F8D4E845A3184EEEB > /var/www/webmaster-public.pgp
```

```bash
cat /tmp/darleen/outputs/*
```
