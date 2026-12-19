"""Section-local V2 codecs. Integer fields and bit streams are big endian."""

from struct import Struct
from numba.typed import List
import numpy as np
from numba import njit, prange


@njit(cache=True)
def rice(a, o):
    n = len(a) - 1
    mean = (a[n] - a[0]) // max(1, n)
    mid = 0
    while mean > 1:
        mid += 1
        mean >>= 1
    best = 1 << 60
    k = 0
    # Compare exact lengths near the mean gap, including unary terminators.
    for j in range(max(0, mid - 1), min(32, mid + 1) + 1):
        cost = n * (j + 1)
        for i in range(n):
            cost += (a[i + 1] - a[i]) >> j
        if cost < best:
            best = cost
            k = j
    o[8] = k
    pos = 9
    bits = 0
    buf = 0
    mask = (1 << k) - 1
    for i in range(n):
        x = a[i + 1] - a[i]
        q = x >> k
        while q >= 8:
            o[pos] = buf << (8 - bits)
            pos += 1
            buf = 0
            q -= 8
        buf = (buf << (q + 1 + k)) | (1 << k) | (x & mask)
        bits += q + 1 + k
        while bits >= 8:
            bits -= 8
            o[pos] = buf >> bits
            pos += 1
        buf &= (1 << bits) - 1
    if bits:
        o[pos] = buf << (8 - bits)
        pos += 1
    return pos


LENS = np.array([i.bit_length() for i in range(256)], np.int64)


@njit(cache=True)
def decode_rice(a, o):
    if len(a) < 9 or a[8] > 32:
        return False
    k = int(a[8])
    mask = (1 << k) - 1
    pos = 9
    buf = bits = 0
    for i in range(1, len(o)):
        q = 0
        while buf == 0:
            q += bits
            if pos >= len(a):
                return False
            buf = int(a[pos])
            bits = 8
            pos += 1
        r = LENS[buf]
        q += bits - r
        bits = r - 1
        while bits < k:
            if pos >= len(a):
                return False
            buf = (buf << 8) | a[pos]
            pos += 1
            bits += 8
        bits -= k
        delta = (q << k) + ((buf >> bits) & mask)
        if delta > 0xFFFFFFFF or o[i - 1] > 0x7FFFFFFFFFFFFFFF - delta:
            return False
        o[i] = o[i - 1] + delta
        buf &= (1 << bits) - 1

    return pos == len(a) and buf == 0


@njit(cache=True)
def models():
    # Two marginal byte models and 256 conditional ones, with Fenwick trees.
    f = np.ones((258, 256), np.int32)
    tree = np.empty((258, 257), np.int32)
    for j in range(258):
        for i in range(1, 257):
            tree[j, i] = i & -i
    return f, tree


@njit(inline="always")
def update(f, t, m, x):
    f[m, x] += 1
    j = x + 1
    while j <= 256:
        t[m, j] += 1
        j += j & -j
    if t[m, 256] >= 65536:
        total = 0
        for j in range(1, 257):
            v = (f[m, j - 1] + 1) // 2
            f[m, j - 1] = v
            total += v
            t[m, j] = total
        for j in range(256, 0, -1):
            prev = j - (j & -j)
            if prev:
                t[m, j] -= t[m, prev]


@njit(inline="always")
def shift(o, pos, low, cache, pending):
    # Delay bytes that could still receive a carry.
    v = low & 0xFFFFFFFF
    carry = low >> 32
    if v < 0xFF000000 or carry:
        o[pos] = cache + carry
        for j in range(1, pending):
            o[pos + j] = 255 + carry
        pos += pending
        pending = 0
        cache = v >> 24
    return pos, (v << 8) & 0xFFFFFFFF, cache, pending + 1


@njit(cache=True)
def arithmetic(a, o):
    f, t = models()
    pos = 8
    low = cache = 0
    pending = 1
    span = 0xFFFFFFFF
    for i in range(1, len(a)):
        d = a[i] - a[i - 1]
        mid = (d >> 16) & 255
        for b in range(3):
            m = b if b < 2 else 2 + mid
            x = (d >> (24 - 8 * b)) & 255
            j = x
            below = 0
            while j:
                below += t[m, j]
                j &= j - 1
            unit = span // t[m, 256]
            low += below * unit
            span = unit * f[m, x]
            while span < (1 << 24):
                span <<= 8
                pos, low, cache, pending = shift(o, pos, low, cache, pending)
            update(f, t, m, x)
    for _ in range(5):
        pos, low, cache, pending = shift(o, pos, low, cache, pending)
    for i in range(1, len(a)):
        o[pos + i - 1] = a[i] - a[i - 1]
    return pos + len(a) - 1


@njit(cache=True)
def decode_arithmetic(a, o):
    f, t = models()
    if len(a) < 12 + len(o) or a[8] != 0:
        return False
    pos = 13
    code = 0
    for j in range(8, 13):
        code = (code << 8) | a[j]
    span = 0xFFFFFFFF
    tail = len(a) - len(o)
    for i in range(1, len(o)):
        d = 0
        for b in range(3):
            m = b if b < 2 else 2 + (d & 255)
            unit = span // t[m, 256]
            z = code // unit
            if z >= t[m, 256]:
                return False
            residual = z
            x = 0
            step = 128
            while step:
                v = t[m, x + step]
                if v <= residual:
                    residual -= v
                    x += step
                step >>= 1
            code -= (z - residual) * unit
            span = unit * f[m, x]
            while span < (1 << 24):
                span <<= 8
                if pos > tail:
                    return False
                code = (code << 8) | a[pos]
                pos += 1
            update(f, t, m, x)
            d = (d << 8) | x
        delta = (d << 8) + a[tail + i]
        if o[i - 1] > 0x7FFFFFFFFFFFFFFF - delta:
            return False
        o[i] = o[i - 1] + delta
    return pos == tail + 1 and code == 0


# Each section stores its event count and a raw (0) / coded (1) flag.
HEADER = Struct(">IB")
SECTION_SIZE = 100000


@njit(cache=True)
def encode_section(a, o, use_rice):
    # Compare timestamps before subtracting to catch signed overflow.
    for i in range(1, len(a)):
        if a[i] < a[i - 1]:
            return 0
        # Subtract modulo 2**64. Signed subtraction can overflow across zero.
        if np.uint64(a[i]) - np.uint64(a[i - 1]) > np.uint64(0xFFFFFFFF):
            return 0
    if len(a) == 1:
        return 0
    for j in range(8):
        o[j] = a[0] >> (56 - 8 * j)
    size = rice(a, o) if use_rice else arithmetic(a, o)
    return size if size < 8 * len(a) else 0


@njit(parallel=True, cache=True)
def encode_sections(src, out, lengths, use_rice):
    for idx in prange(len(src)):
        i = np.int64(idx)
        lengths[i] = encode_section(src[i], out[i], use_rice)


@njit(parallel=True, cache=True)
def decode_sections(src, out, valid, use_rice):
    for idx in prange(len(src)):
        i = np.int64(idx)
        a = src[i]
        o = out[i]
        v = 0
        for j in range(8):
            v = (v << 8) | a[j]
        o[0] = v
        valid[i] = decode_rice(a, o) if use_rice else decode_arithmetic(a, o)


class V2Serializer:
    protocol = "DataBlock_V2"

    def __init__(self, codec):
        self.codec = codec

    def serialize(self, contents):
        channels = [
            np.require(a, dtype=np.int64, requirements=["C", "W"]) for a in contents
        ]
        parts = [
            [a[i : i + SECTION_SIZE] for i in range(0, len(a), SECTION_SIZE)]
            for a in channels
        ]
        src = [a for row in parts for a in row]
        lengths = np.empty(len(src), np.int64)
        # Each range-coded symbol emits at most two bytes, plus one raw byte per gap.
        out = [np.empty(8 * len(a) + 16, np.uint8) for a in src]
        if src:
            encode_sections(List(src), List(out), lengths, self.codec == "rice")
        blocks = []
        sizes = []
        i = 0
        for row in parts:
            entries = []
            sizes.append([len(a) for a in row])
            for a in row:
                n = int(lengths[i])
                body = out[i][:n].tobytes() if n else a.astype(">i8").tobytes()
                entries.append(HEADER.pack(len(a), int(n > 0)) + body)
                i += 1
            blocks.append(entries)
        return blocks, sizes

    def deserialize(self, datas, sizes=None, hints=None):
        if sizes is not None and len(datas) != len(sizes):
            raise ValueError("V2 channel count mismatch")
        channels = []
        src = []
        out = []
        for ch, row in enumerate(datas):
            sections = []
            total = 0
            for entry in row:
                if not isinstance(entry, bytes) or len(entry) < HEADER.size + 8:
                    raise ValueError("Truncated V2 section")
                n, flag = HEADER.unpack_from(entry)
                length = len(entry) - HEADER.size
                if not 1 <= n <= SECTION_SIZE or flag not in (0, 1):
                    raise ValueError("Invalid V2 section header")
                if flag == 0 and length != n * 8:
                    raise ValueError("Invalid raw V2 section length")
                if flag and (
                    n < 2
                    or length < (9 + (n + 6) // 8 if self.codec == "rice" else 12 + n)
                ):
                    raise ValueError("Truncated V2 stream")
                sections.append((n, flag, entry))
                total += n
            if sizes is not None and total != sizes[ch]:
                raise ValueError("V2 event count mismatch")
            channel = np.empty(total, np.int64)
            channels.append(channel)
            pos = 0
            for n, flag, entry in sections:
                target = channel[pos : pos + n]
                if flag:
                    src.append(np.frombuffer(entry, np.uint8, offset=HEADER.size))
                    out.append(target)
                else:
                    target[:] = np.frombuffer(entry, ">i8", offset=HEADER.size)
                pos += n
        if src:
            valid = np.zeros(len(src), np.bool_)
            decode_sections(List(src), List(out), valid, self.codec == "rice")
            if not valid.all():
                raise ValueError("Invalid V2 coded section")
        return channels
