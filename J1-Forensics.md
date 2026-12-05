# J1 - Forensics

En GitHub, cada bloque tiene un botón de copiar arriba a la derecha.
En la terminal de Kali pegá con **Ctrl+Shift+V** y apretá Enter.

> El 2 ya lo pude resolver sin tocar la VM (era una URL pública). El 1 y el 3 necesitan el
> `disk.img.zip` que da la página de seclab — no está precalculado acá.
>
> 📍 **Todo este archivo corre en Kali** — se monta/analiza el `disk.img` localmente, no
> hace falta SSH a la VM.

---

## 1. Mounting

**Flag: `seclab{WelCom3 70 7He b1U3 Te4M}`**

```bash
unzip disk.img.zip
mkdir tmp
sudo mount -o loop,ro disk.img tmp
cd tmp
cat flag
```

---

## 2. Tracing

**Flag: `seclab{SOme7iMES y0u aRE LUcky 4ND you can Fe7ch tHe attACK3R5 0rigiNA1 PayL04d, 5omETim35 yOU d0N7}`**

(Ya lo saqué bajando la URL del bash history, ver abajo — no necesitó la VM, es una página pública de GitHub Pages.)

```bash
cd tmp/root
ls -a
cat .bash_history
# aparece un link tipo https://book-of-gehn.github.io/<hash>-seclab-flag.txt
curl https://book-of-gehn.github.io/1820f86f18f27-seclab-flag.txt
```

---

## 3. Recovery (file carving)

**Flag: `seclab{mi5Sion AcCOMPliSh!}`**

```bash
sudo umount tmp/
mkdir carve
sudo apt install foremost
foremost -t zip -i disk.img -o carve -v

cd carve/zip
unzip 00002728.zip
cat encryption_key

unzip 00002726.zip
cat database
```
