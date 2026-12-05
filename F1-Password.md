# F1 - Password

En GitHub, cada bloque tiene un botón de copiar arriba a la derecha.
En la terminal de Kali pegá con **Ctrl+Shift+V** y apretá Enter.

> Todo esto necesita la VM levantada (`10.168.192.7`) y, en algunos casos, archivos que da
> la página de seclab (la foto del shoulder surfing, el `shadow` para crackear, `rockyou.txt.gz`).
> No hay nada precalculable offline.

---

## 1. Shoulder Surfing

📍 **Kali.** La password está anotada en una esquina de la foto que da la consigna de seclab,
mezclada entre las notas de Taylor — no tiene nada que ver con la matemática de alrededor.

> Ya la leí en la foto: `AkOP!tri`. Si tu instancia te da otra foto, va a tener otra password
> escrita de la misma forma (letras + símbolo suelto en una esquina).

```bash
ssh -p 2260 Kim@10.168.192.7
# password: AkOP!tri
```

---

## 2. Batman (reutilización de contraseñas)

📍 **Kali.** Se conoce una password vieja de Kim. Comparando su hash con los hashes/salts de otros usuarios, buscar quién reutiliza la misma contraseña.

```bash
ssh -p 2260 Spence@10.168.192.7
# ingresar la password que coincide con el hash
```

---

## 3. PW Cracking (diccionario)

📍 **Kali, en `~/Descargas`** (o donde hayas bajado `shadow`/`rockyou.txt.gz` de la página de seclab):

```bash
gunzip rockyou.txt.gz
head -n 7000 rockyou.txt > mini-rockyou.txt

hashcat -m 7400 -a 0 -O -o found.txt shadow mini-rockyou.txt
# found.txt: usuario:password
```

📍 **Kali** → con la password de `found.txt`, conectate a la VM:

```bash
ssh -p 2260 Maynard@10.168.192.7
```

---

## 4. XKCD 936 (reglas de mutación)

📍 **Kali, en la misma carpeta que `shadow`/`mini-rockyou.txt`.** Regla `c$1$2$3$!` = capitaliza la primera letra + agrega "123!" al final.

```bash
printf '%s\n' 'c$1$2$3$!' > rule
hashcat -m 7400 -a 0 -r rule -O -o found.txt shadow mini-rockyou.txt
```

📍 **Kali** → con la password de `found.txt`:

```bash
ssh -p 2260 Cox@10.168.192.7
```
