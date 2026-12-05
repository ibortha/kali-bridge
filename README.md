# kali-bridge

Repo para pasar scripts de Windows a Kali sin copiar y pegar textos largos.

## En Kali

```bash
git clone https://github.com/ibortha/kali-bridge.git
cd kali-bridge
bash send.sh
```

Para actualizar después de que se suban cambios nuevos:

```bash
cd ~/kali-bridge && git pull
```

## Guías por categoría (SEGINF-CHALLENGES)

Adaptadas de [NicoDeGiacomo/SEGINF-CHALLENGES](https://github.com/NicoDeGiacomo/SEGINF-CHALLENGES), con la IP
del lab (`10.168.192.7`) ya puesta. A1-C2 ya los resolví directo en el marcador. Cada archivo dice si
necesita la VM levantada o si ya está resuelto offline (flag incluido):

- [A1-Permisos.md](A1-Permisos.md)
- [A2-Links.md](A2-Links.md)
- [B1-Sudo.md](B1-Sudo.md)
- [B2-Effective-UID.md](B2-Effective-UID.md)
- [C1-Stream-Cipher.md](C1-Stream-Cipher.md) — 5/6 resueltos offline, flags incluidos
- [C2-Block-Cipher.md](C2-Block-Cipher.md) — ejercicio 4 resuelto offline
- [C3-Side-Channels.md](C3-Side-Channels.md) — ejercicio 1 (Power Attack) resuelto offline
- [D1-Checksum.md](D1-Checksum.md)
- [E1-Keyed-Hash.md](E1-Keyed-Hash.md)
- [F1-Password.md](F1-Password.md)
- [G1-Port-Scan.md](G1-Port-Scan.md)
- [G2-Exfiltration.md](G2-Exfiltration.md) — ejercicio 5 resuelto offline
- [H1-Web.md](H1-Web.md)
- [I1-Exploit.md](I1-Exploit.md)
- [I2-Reversing.md](I2-Reversing.md)
- [J1-Forensics.md](J1-Forensics.md) — ejercicio 2 resuelto offline

F2 (Into the Box) no está en el repo de referencia, se arma acá en vivo a medida que se resuelve:

- [F2-Into-the-Box.md](F2-Into-the-Box.md)
