"""QR code SVG generator using `qrcode` if installed, else pure-Python ISO/IEC 18004 (Byte, ECC-L, V1–V4)."""

from __future__ import annotations

import io
from html import escape

try:
    import qrcode
    import qrcode.image.svg

    HAS_QRCODE = True
except ImportError:  # pragma: no cover - pure-Python fallback used in minimal VM
    qrcode = None
    HAS_QRCODE = False

# Version -> (size, data_codewords, ec_codewords, alignment_centers)
_VERSION_SPECS: dict[int, tuple[int, int, int, tuple[int, ...]]] = {
    1: (21, 19, 7, ()),
    2: (25, 34, 10, (6, 18)),
    3: (29, 55, 15, (6, 22)),
    4: (33, 80, 20, (6, 26)),
}

# GF(256) log/exp tables with primitive polynomial 0x11d
_GF_EXP = [0] * 512
_GF_LOG = [0] * 256
_x = 1
for _i in range(255):
    _GF_EXP[_i] = _x
    _GF_LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]


def _gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_generator(ec_len: int) -> list[int]:
    poly = [1]
    for i in range(ec_len):
        factor = [1, _GF_EXP[i]]
        nxt = [0] * (len(poly) + 1)
        for j, a in enumerate(poly):
            for k, b in enumerate(factor):
                nxt[j + k] ^= _gf_mul(a, b)
        poly = nxt
    return poly


def _rs_encode(data: list[int], ec_len: int) -> list[int]:
    gen = _rs_generator(ec_len)
    buf = data + [0] * ec_len
    for i in range(len(data)):
        coef = buf[i]
        if coef != 0:
            for j in range(1, len(gen)):
                buf[i + j] ^= _gf_mul(gen[j], coef)
    return buf[len(data) :]


def _encode_data_bits(payload: bytes, version: int) -> list[int]:
    _, data_cw, ec_cw, _ = _VERSION_SPECS[version]
    bits: list[int] = []

    def _append(val: int, length: int) -> None:
        for i in range(length - 1, -1, -1):
            bits.append((val >> i) & 1)

    _append(0b0100, 4)  # Byte mode
    _append(len(payload), 8)  # 8-bit count for versions 1-9
    for byte in payload:
        _append(byte, 8)

    max_bits = data_cw * 8
    term_len = min(4, max_bits - len(bits))
    _append(0, term_len)
    while len(bits) % 8 != 0:
        bits.append(0)

    data_bytes: list[int] = []
    for i in range(0, len(bits), 8):
        b = 0
        for bit in bits[i : i + 8]:
            b = (b << 1) | bit
        data_bytes.append(b)

    pad_seq = (0xEC, 0x11)
    pad_idx = 0
    while len(data_bytes) < data_cw:
        data_bytes.append(pad_seq[pad_idx % 2])
        pad_idx += 1

    ec_bytes = _rs_encode(data_bytes, ec_cw)
    all_bytes = data_bytes + ec_bytes
    out_bits: list[int] = []
    for byte in all_bytes:
        for i in range(7, -1, -1):
            out_bits.append((byte >> i) & 1)
    return out_bits


def _format_bits(ecc_bits: int, mask_id: int) -> int:
    data = (ecc_bits << 3) | mask_id
    rem = data << 10
    gen = 0x537
    for i in range(14, 9, -1):
        if (rem >> i) & 1:
            rem ^= gen << (i - 10)
    return ((data << 10) | rem) ^ 0x5412


def _make_base_matrix(version: int) -> tuple[list[list[bool | None]], list[list[bool]]]:
    size, _, _, align = _VERSION_SPECS[version]
    mat: list[list[bool | None]] = [[None] * size for _ in range(size)]
    func: list[list[bool]] = [[False] * size for _ in range(size)]

    def _set_func(r: int, c: int, val: bool) -> None:
        mat[r][c] = val
        func[r][c] = True

    def _place_finder(tr: int, tc: int) -> None:
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = tr + dr, tc + dc
                if 0 <= r < size and 0 <= c < size:
                    in_outer = 0 <= dr <= 6 and 0 <= dc <= 6
                    dark = in_outer and (
                        dr in (0, 6) or dc in (0, 6) or (2 <= dr <= 4 and 2 <= dc <= 4)
                    )
                    _set_func(r, c, dark)

    _place_finder(0, 0)
    _place_finder(0, size - 7)
    _place_finder(size - 7, 0)

    # Timing patterns
    for i in range(8, size - 8):
        dark = i % 2 == 0
        _set_func(6, i, dark)
        _set_func(i, 6, dark)

    # Alignment patterns
    for r_c in align:
        for c_c in align:
            if func[r_c][c_c]:
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    dark = max(abs(dr), abs(dc)) != 1
                    _set_func(r_c + dr, c_c + dc, dark)

    # Dark module
    _set_func(4 * version + 9, 8, True)

    # Reserve format info strips
    for i in range(9):
        if not func[8][i]:
            _set_func(8, i, False)
        if not func[i][8]:
            _set_func(i, 8, False)
    for i in range(8):
        _set_func(8, size - 1 - i, False)
    for i in range(7):
        _set_func(size - 1 - i, 8, False)

    return mat, func


def _mask_bit(mask_id: int, r: int, c: int) -> bool:
    if mask_id == 0:
        return (r + c) % 2 == 0
    if mask_id == 1:
        return r % 2 == 0
    if mask_id == 2:
        return c % 3 == 0
    if mask_id == 3:
        return (r + c) % 3 == 0
    if mask_id == 4:
        return ((r // 2) + (c // 3)) % 2 == 0
    if mask_id == 5:
        return ((r * c) % 2) + ((r * c) % 3) == 0
    if mask_id == 6:
        return (((r * c) % 2) + ((r * c) % 3)) % 2 == 0
    return (((r + c) % 2) + ((r * c) % 3)) % 2 == 0


def _apply_format(mat: list[list[bool]], size: int, mask_id: int) -> None:
    fmt = _format_bits(0b01, mask_id)  # ECC Level L = 01
    coords1 = (
        [(8, i) for i in range(6)]
        + [(8, 7), (8, 8), (7, 8)]
        + [(5 - i, 8) for i in range(6)]
    )
    coords2 = (
        [(size - 1 - i, 8) for i in range(7)]
        + [(8, size - 8 + i) for i in range(8)]
    )
    for i in range(15):
        bit = bool((fmt >> i) & 1)
        r1, c1 = coords1[i]
        r2, c2 = coords2[i]
        mat[r1][c1] = bit
        mat[r2][c2] = bit


def _penalty(mat: list[list[bool]]) -> int:
    n = len(mat)
    score = 0
    # Rule 1: runs of 5+
    for r in range(n):
        run = 1
        for c in range(1, n):
            if mat[r][c] == mat[r][c - 1]:
                run += 1
            else:
                if run >= 5:
                    score += 3 + (run - 5)
                run = 1
        if run >= 5:
            score += 3 + (run - 5)
    for c in range(n):
        run = 1
        for r in range(1, n):
            if mat[r][c] == mat[r - 1][c]:
                run += 1
            else:
                if run >= 5:
                    score += 3 + (run - 5)
                run = 1
        if run >= 5:
            score += 3 + (run - 5)
    # Rule 2: 2x2 blocks
    for r in range(n - 1):
        for c in range(n - 1):
            v = mat[r][c]
            if mat[r][c + 1] == v and mat[r + 1][c] == v and mat[r + 1][c + 1] == v:
                score += 3
    # Rule 4: dark ratio
    dark = sum(1 for row in mat for cell in row if cell)
    pct = (dark * 100.0) / (n * n)
    score += int(abs(pct - 50.0) // 5) * 10
    return score


def encode_qr_matrix(data: str) -> list[list[bool]]:
    """Encode UTF-8 string into a QR Code boolean matrix (Versions 1-4, ECC-L)."""
    payload = data.encode("utf-8")
    version = None
    for v, (_, data_cw, _, _) in _VERSION_SPECS.items():
        if len(payload) <= data_cw - 2:
            version = v
            break
    if version is None:
        raise ValueError(f"QR payload too long ({len(payload)} bytes; max 78 for pure-Python encoder)")

    size = _VERSION_SPECS[version][0]
    bits = _encode_data_bits(payload, version)
    base, func = _make_base_matrix(version)

    # Zig-zag data placement
    bit_idx = 0
    upward = True
    col = size - 1
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for row in rows:
            for dc in (0, -1):
                c = col + dc
                if not func[row][c]:
                    val = bool(bits[bit_idx]) if bit_idx < len(bits) else False
                    base[row][c] = val
                    bit_idx += 1
        upward = not upward
        col -= 2

    best_mat: list[list[bool]] | None = None
    best_score = 10**9
    for mask_id in range(8):
        cand: list[list[bool]] = [
            [
                bool(base[r][c]) ^ (not func[r][c] and _mask_bit(mask_id, r, c))
                for c in range(size)
            ]
            for r in range(size)
        ]
        _apply_format(cand, size, mask_id)
        sc = _penalty(cand)
        if sc < best_score:
            best_score = sc
            best_mat = cand
    assert best_mat is not None
    return best_mat


def generate_qr_svg(data: str, border: int = 3) -> str:
    """Return a clean scannable inline SVG QR Code for `data`."""
    if HAS_QRCODE and qrcode is not None:
        qr = qrcode.QRCode(border=border, box_size=10)
        qr.add_data(data)
        qr.make(fit=True)
        img = qr.make_image(image_factory=qrcode.image.svg.SvgPathImage)
        buf = io.BytesIO()
        img.save(buf)
        return buf.getvalue().decode("utf-8")

    matrix = encode_qr_matrix(data)
    n = len(matrix)
    vb = n + border * 2
    rects: list[str] = []
    for r, row in enumerate(matrix):
        for c, dark in enumerate(row):
            if dark:
                rects.append(f"M{c + border},{r + border}h1v1h-1z")
    path_d = "".join(rects)
    safe_label = escape(data)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vb} {vb}" '
        f'shape-rendering="crispEdges" role="img" aria-label="QR code for {safe_label}">'
        f'<rect width="{vb}" height="{vb}" fill="#f7f5ef" rx="0.8"/>'
        f'<path d="{path_d}" fill="#111214"/>'
        f"</svg>"
    )
