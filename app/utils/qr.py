"""QR code as a boolean matrix, so screens can draw it on a canvas. Returns None when the qrcode package is missing."""


def matrix(text):
    try:
        import qrcode
    except ImportError:
        return None
    code = qrcode.QRCode(border=0, error_correction=qrcode.constants.ERROR_CORRECT_M)
    code.add_data(text)
    code.make(fit=True)
    return code.get_matrix()


def draw(canvas, text, size, fg="#111111", bg="#FFFFFF"):
    rows = matrix(text)
    canvas.delete("all")
    canvas.configure(width=size, height=size, bg=bg)
    if not rows:
        canvas.create_text(size // 2, size // 2, text="QR unavailable\n(install qrcode)", fill=fg, justify="center")
        return
    cell = size / len(rows)
    for y, row in enumerate(rows):
        for x, on in enumerate(row):
            if on:
                canvas.create_rectangle(x * cell, y * cell, (x + 1) * cell, (y + 1) * cell, fill=fg, outline=fg)
