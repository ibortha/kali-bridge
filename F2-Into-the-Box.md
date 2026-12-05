# F2 - Into the Box

En GitHub, cada bloque tiene un botón de copiar arriba a la derecha.
En la terminal de Kali pegá con **Ctrl+Shift+V** y apretá Enter.

> Esta categoría no está en el repo de referencia (NicoDeGiacomo/SEGINF-CHALLENGES) — se arma
> acá a medida que la resolvemos en vivo. Todo necesita la VM levantada (`10.168.192.7`).
>
> 📍 **Todo esto corre en Kali** salvo que se indique lo contrario.

---

## 1. Unauthorized

📍 **Kali, en `~/Descargas`.** La clave que da seclab se llama `alice_ecdsa` pero el contenido
es en realidad `ssh-ed25519` (el nombre del archivo no importa, `ssh` detecta el tipo solo). El
server puede tirar un banner de "Unauthorized" al conectar — es solo un mensaje, no bloquea el
login.

```bash
chmod 0600 "alice_ecdsa (2)"
ssh -p 2331 -i "alice_ecdsa (2)" alice@10.168.192.7
```

> Si descargaste la clave sin el sufijo `(2)`, usá `alice_ecdsa` a secas en el comando.

📍 **Ya conectado como `alice@VM`** — buscar el flag en su home:

```bash
ls -la ~
cat ~/*flag* 2>/dev/null
```
