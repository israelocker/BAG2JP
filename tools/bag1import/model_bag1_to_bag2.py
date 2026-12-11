"""Convert a Bust A Groove 1 model (P_xxxA2.DFS entry 000.bin) to the Bust A Groove 2 layout.

Both games share the model file: u32 bone count, count x 4 s32 links (parent?, child, sibling,
next root), then one record per bone in tree order (roots via link[3], each root recursing
child -> sibling): u32 type, payload, 10 u32 transform.
  type 0: nothing    type 2: u32 bone index (shares that bone's mesh)
  type 3/4: same layout in both games
  type 1 (mesh): header + data. BAG1 header = 0x3C words, BAG2 header = 0x48 words:
    BAG1 [0x01..0x1C] runtime pointers (28)   -> BAG2 [0x01..0x24] (36, 8 new, zero in files)
    BAG1 [0x1D..0x2E] counts (18 words)       -> BAG2 [0x25..0x36]; BAG2 adds [0x37..0x3A] = 0
    BAG1 [0x2F..0x3B] other fields (13)       -> BAG2 [0x3B..0x47]
  The primitive arrays that follow are the same in both games (BAG2 only adds new kinds).
Sizes per mesh (both games, from the parsers at BAG1 0x80029624 / BAG2 0x800220B8)."""
import struct, sys

def walk_order(links):
    order, root = [], 0
    def rec(n):
        if n < 0: return
        order.append(n); rec(links[n][1]); rec(links[n][2])
    while root >= 0:
        rec(root); root = links[root][3]
    return order

def mesh_len_bag1(w, i):
    """words of a type 0-2 mesh starting at w[i] (BAG1 header)."""
    h = lambda k: w[i + k]
    sh = lambda byteoff, hi: struct.unpack('<hh', struct.pack('<i', w[i + byteoff]))[1 if hi else 0]
    p = 0x3C + h(0x1D) * 2
    for _ in range(h(0x1F) + h(0x20)):
        p += w[i + p + 1] * 2 + 2
    p += h(0x21) + h(0x22)
    mult = [(0x23, 2, 2), (0x24, 4, 4), (0x25, 5, 6), (0x26, 3, 3), (0x27, 6, 8), (0x28, 4, 5),
            (0x29, 5, 6), (0x2A, 4, 5), (0x2B, 2, 2), (0x2C, 2, 2), (0x2D, 3, 4), (0x2E, 2, 2)]
    for k, lo, hi in mult:
        p += sh(k, False) * lo + sh(k, True) * hi
    return p

def convert(data, scale=None, flatten_type2=False):
    """scale (num, den): multiply every node's scale and translation (stage world-scale fix).
    flatten_type2: convert type 2 instance nodes into full type 1 mesh copies (needed for BAG1 stages).
    """
    w = list(struct.unpack('<%di' % (len(data) // 4), data[:len(data) // 4 * 4]))
    n = w[0]
    links = [w[1 + 4 * b: 5 + 4 * b] for b in range(n)]
    order = walk_order(links)

    if flatten_type2:
        # Pre-parse all nodes in walk order to extract meshes for reference
        i = 1 + 4 * n
        parsed = {}
        for b in order:
            t = w[i]
            if t == 0:
                parsed[b] = {'type': 0, 'data': w[i:i + 1], 'xf': w[i + 1:i + 11]}
                i += 11
            elif t == 2:
                tgt_rel = w[i + 1]
                target_bone = b + tgt_rel
                parsed[b] = {'type': 2, 'target_bone': target_bone, 'xf': w[i + 2:i + 12]}
                i += 12
            elif t == 3:
                ln = 3 + w[i + 2] * 2
                parsed[b] = {'type': 3, 'data': w[i:i + ln], 'xf': w[i + ln:i + ln + 10]}
                i += ln + 10
            elif t == 4:
                hi = struct.unpack('<hh', struct.pack('<i', w[i + 5]))
                ln = 0x13 + w[i + 4] * 2 + hi[0] * 2 + hi[1] * 2
                parsed[b] = {'type': 4, 'data': w[i:i + ln], 'xf': w[i + ln:i + ln + 10]}
                i += ln + 10
            elif t == 1:
                ln = mesh_len_bag1(w, i)
                hdr = w[i:i + 0x3C]
                new = [hdr[0]] + hdr[1:0x1D] + [0] * 8 + hdr[0x1D:0x2F] + [0] * 4 + hdr[0x2F:0x3C]
                assert len(new) == 0x48
                mesh_bag2 = new + w[i + 0x3C:i + ln]
                parsed[b] = {'type': 1, 'mesh': mesh_bag2, 'xf': w[i + ln:i + ln + 10]}
                i += ln + 10
            else:
                raise ValueError(f'bone {b}: unknown type {t} at word {i}')

        out = w[:1 + 4 * n]
        stats = {}
        for b in order:
            node = parsed[b]
            t = node['type']
            if t == 2:
                # Flatten to type 1 using target bone's mesh
                target_bone = node['target_bone']
                mesh = parsed[target_bone]['mesh']
                out += mesh
                t = 1
            elif t == 1:
                out += node['mesh']
            else:
                out += node['data']
            stats[t] = stats.get(t, 0) + 1

            xf = list(node['xf'])
            if scale:
                xf = xf[:2] + [v * scale[0] // scale[1] for v in xf[2:5]] + xf[5:6] + \
                     [v * scale[0] // scale[1] for v in xf[6:9]] + xf[9:]
            out += xf

        tail = data[i * 4:]
        return struct.pack('<%di' % len(out), *out) + tail, stats, len(tail)

    out = w[:1 + 4 * n]
    i = 1 + 4 * n
    stats = {}
    for b in walk_order(links):
        t = w[i]
        stats[t] = stats.get(t, 0) + 1
        if t == 0:
            out.append(0); i += 1
        elif t == 2:
            out += w[i:i + 2]; i += 2
        elif t == 3:
            ln = 3 + w[i + 2] * 2; out += w[i:i + ln]; i += ln
        elif t == 4:
            hi = struct.unpack('<hh', struct.pack('<i', w[i + 5]))
            ln = 0x13 + w[i + 4] * 2 + hi[0] * 2 + hi[1] * 2
            out += w[i:i + ln]; i += ln
        elif t == 1:
            ln = mesh_len_bag1(w, i)
            hdr = w[i:i + 0x3C]
            new = [hdr[0]] + hdr[1:0x1D] + [0] * 8 + hdr[0x1D:0x2F] + [0] * 4 + hdr[0x2F:0x3C]
            assert len(new) == 0x48
            out += new + w[i + 0x3C:i + ln]; i += ln
        else:
            raise ValueError(f'bone {b}: unknown type {t} at word {i}')
        xf = w[i:i + 10]
        if scale:
            xf = xf[:2] + [v * scale[0] // scale[1] for v in xf[2:5]] + xf[5:6] + \
                 [v * scale[0] // scale[1] for v in xf[6:9]] + xf[9:]
        out += xf; i += 10
    tail = data[i * 4:]
    return struct.pack('<%di' % len(out), *out) + tail, stats, len(tail)

if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    data = open(src, 'rb').read()
    res, stats, tail = convert(data)
    open(dst, 'wb').write(res)
    print(f'{src}: {len(data)} -> {len(res)} bytes, node types {stats}, {tail} trailing bytes')

def mesh_len_bag2(w, i):
    h = lambda k: w[i + k]
    sh = lambda k, hi: struct.unpack('<hh', struct.pack('<i', w[i + k]))[1 if hi else 0]
    p = 0x48 + h(0x25) * 2
    for _ in range(h(0x27) + h(0x28)):
        p += w[i + p + 1] * 2 + 2
    p += h(0x29) + h(0x2A)
    mult = [(0x2B, 2, 2), (0x2C, 4, 4), (0x2D, 5, 6), (0x2E, 3, 3), (0x2F, 6, 8), (0x30, 4, 5),
            (0x31, 5, 6), (0x32, 4, 5), (0x33, 2, 2), (0x34, 2, 2), (0x35, 3, 4), (0x36, 2, 2),
            (0x37, 4, 5), (0x38, 6, 8), (0x39, 6, 8)]
    for k, lo, hi in mult:
        p += sh(k, False) * lo + sh(k, True) * hi
    p += sh(0x3A, False) * 4
    return p * 4 + sh(0x3A, True) * 0x14     # bytes

def check_bag2(data):
    """Walk a BAG2-layout model; returns trailing bytes (0 = the layout parses exactly)."""
    w = list(struct.unpack('<%di' % (len(data) // 4), data[:len(data) // 4 * 4]))
    n = w[0]; links = [w[1 + 4 * b: 5 + 4 * b] for b in range(n)]
    i = (1 + 4 * n) * 4
    for b in walk_order(links):
        wi = i // 4; t = w[wi]
        if t == 0: i += 4
        elif t == 2: i += 8
        elif t == 3: i += (3 + w[wi + 2] * 2) * 4
        elif t == 4:
            hi = struct.unpack('<hh', struct.pack('<i', w[wi + 5])); i += (0x13 + w[wi + 4] * 2 + hi[0] * 2 + hi[1] * 2) * 4
        elif t == 1: i += mesh_len_bag2(w, wi)
        else: raise ValueError(f'bone {b}: type {t}')
        i += 40
    return len(data) - i


def pad_colombo_24_to_26(data):
    """Pad converted 24-bone BAG1 Colombo to 26 bones matching BAG2 002.bin/003.bin."""
    w = list(struct.unpack('<%di' % (len(data) // 4), data[:len(data) // 4 * 4]))
    if w[0] != 24:
        raise ValueError(f'Expected 24-bone Colombo model, got {w[0]}')
    links24 = [list(w[1 + 4 * b : 5 + 4 * b]) for b in range(24)]
    blocks = {}
    i = (1 + 4 * 24) * 4
    for b in walk_order(links24):
        start = i
        wi = i // 4
        t = w[wi]
        if t == 0: i += 4
        elif t == 2: i += 8
        elif t == 3: i += (3 + w[wi + 2] * 2) * 4
        elif t == 4:
            hi = struct.unpack('<hh', struct.pack('<i', w[wi + 5]))
            i += (0x13 + w[wi + 4] * 2 + hi[0] * 2 + hi[1] * 2) * 4
        elif t == 1: i += mesh_len_bag2(w, wi)
        else: raise ValueError(f'bone {b}: type {t}')
        i += 40
        blocks[b] = data[start:i]
    if i != len(data):
        raise ValueError(f'Unparsed trailing bytes in 24-bone Colombo: {len(data) - i}')

    bmap = {b: (b if b <= 13 else b + 1 if b == 14 else b + 2) for b in range(24)}
    links26 = [None] * 26
    for b in range(24):
        links26[bmap[b]] = [bmap[x] if x >= 0 else -1 for x in links24[b]]
    if links26[13][2] != -1 or links26[15][2] != -1:
        raise ValueError('Unexpected child links on Colombo bones 13/15')
    links26[13][2] = 14
    links26[14] = [13, -1, -1, -1]
    links26[15][2] = 16
    links26[16] = [15, -1, -1, -1]

    empty_t0 = struct.pack('<6i4i', 0, 0, 0, 4096, 4096, 4096, 0, 0, 0, 0) + struct.pack('<i', 0)
    blocks26 = {bmap[b]: blocks[b] for b in range(24)}
    blocks26[14] = empty_t0
    blocks26[16] = empty_t0
    out = bytearray(struct.pack('<i', 26))
    for l in links26:
        out.extend(struct.pack('<4i', *l))
    for b in walk_order(links26):
        out.extend(blocks26[b])
    if check_bag2(out) != 0:
        raise ValueError('Padded 26-bone Colombo failed check_bag2()')
    return bytes(out)
