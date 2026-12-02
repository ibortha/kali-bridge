import base64

# Ciphertext original (04_ctext_base64) del ejercicio C2-4 Cut and Paste
c = base64.b64decode(
    "3XX1uoqeoBCVdBAR74VxUIuNzWu2HKSR9xu00q9O2U/dGqPqyv94m6kPF6R3p3Mjji+FOOPd9wJFwFJPu1Q4XTR7dwBLQ3ivizyb/Yh0Bsl1NYmUbO0tMFEzG7U0sQIarTj/H98RnCMz6pmIhQY6GA=="
)
b = [c[i:i + 16] for i in range(0, len(c), 16)]
new = b[0] + b[1] + b[3] + b[5] + b[6]
print(base64.b64encode(new).decode())
