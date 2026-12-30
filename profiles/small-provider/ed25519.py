# SPDX-License-Identifier: Apache-2.0
"""Signatures with Ed25519, as in section 5.1 of RFC 8032.

Python's standard library has none. This is only for keys that are made for a
test and thrown away: it is slow, and its timing can give a key away.
"""

import functools
import hashlib

P = 2**255 - 19
ORDER = 2**252 + 27742317777372353535851937790883648493
D = -121665 * pow(121666, -1, P) % P
ROOT = pow(2, (P - 1) // 4, P)
NEUTRAL = (0, 1, 1, 0)


def add(a, b):
    """The sum of two points, each as (X, Y, Z, T) with x = X/Z, y = Y/Z, xy = T/Z."""
    e, f = (a[1] - a[0]) * (b[1] - b[0]) % P, (a[1] + a[0]) * (b[1] + b[0]) % P
    g, h = 2 * a[3] * b[3] * D % P, 2 * a[2] * b[2] % P
    e, f, g, h = f - e, h - g, h + g, f + e
    return e * f % P, g * h % P, f * g % P, e * h % P


def multiply(factor, point):
    result = NEUTRAL
    while factor:
        if factor & 1:
            result = add(result, point)
        point, factor = add(point, point), factor >> 1
    return result


def write(point):
    inverse = pow(point[2], -1, P)
    x, y = point[0] * inverse % P, point[1] * inverse % P
    return (y | (x & 1) << 255).to_bytes(32, "little")


def read(data):
    """The point that 32 bytes stand for, or None."""
    number = int.from_bytes(data, "little")
    y, odd = number & (1 << 255) - 1, number >> 255
    if len(data) != 32 or y >= P:
        return None
    square = (y * y - 1) * pow(D * y * y + 1, -1, P) % P
    x = pow(square, (P + 3) // 8, P)
    if (x * x - square) % P:
        x = x * ROOT % P
    if (x * x - square) % P or (not x and odd):
        return None
    x = P - x if x & 1 != odd else x
    return x, y, 1, x * y % P


BASE = read((4 * pow(5, -1, P) % P).to_bytes(32, "little"))
DOUBLED = [BASE]
while len(DOUBLED) < 256:
    DOUBLED.append(add(DOUBLED[-1], DOUBLED[-1]))


def multiply_base(factor):
    """The same as multiply(factor, BASE), and faster."""
    result = NEUTRAL
    for at, point in enumerate(DOUBLED):
        if factor >> at & 1:
            result = add(result, point)
    return result


def expand(seed):
    digest = hashlib.sha512(seed).digest()
    return int.from_bytes(digest[:32], "little") & (1 << 254) - 8 | 1 << 254, digest[32:]


def number(*parts):
    return int.from_bytes(hashlib.sha512(b"".join(parts)).digest(), "little") % ORDER


@functools.lru_cache(maxsize=64)
def public(seed):
    """The public key that belongs to 32 random bytes."""
    return write(multiply_base(expand(seed)[0]))


def sign(seed, message):
    secret, prefix = expand(seed)
    once = number(prefix, message)
    point = write(multiply_base(once))
    return point + ((once + number(point, public(seed), message) * secret) % ORDER).to_bytes(32, "little")


def verify(key, message, signature):
    point, start = read(key), read(signature[:32])
    factor = int.from_bytes(signature[32:], "little")
    if not point or not start or len(signature) != 64 or factor >= ORDER:
        return False
    return write(multiply_base(factor)) == write(add(start, multiply(number(signature[:32], key, message), point)))
