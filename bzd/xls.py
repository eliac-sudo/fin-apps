"""Minimal reader for old .xls (OLE2 + BIFF8): numbers and strings of every sheet."""
import struct, sys

def ole_stream(data, name="Workbook"):
    ssz = 1 << struct.unpack_from("<H", data, 30)[0]; mssz = 1 << struct.unpack_from("<H", data, 32)[0]
    nfat, dir0, _, minicut, mfat0, nmfat, difat0, ndifat = struct.unpack_from("<IIIIIIII", data, 44)
    sec = lambda i: data[512 + i * ssz: 512 + (i + 1) * ssz]
    difat = list(struct.unpack_from("<109I", data, 76))
    d = difat0
    for _ in range(ndifat):
        b = sec(d); difat += struct.unpack_from(f"<{ssz//4-1}I", b); d = struct.unpack_from("<I", b, ssz - 4)[0]
    fat = []
    for s in difat[:nfat]:
        fat += struct.unpack_from(f"<{ssz//4}I", sec(s))
    def chain(s):
        out = b""
        while s < 0xFFFFFFFA:
            out += sec(s); s = fat[s]
        return out
    dirs = chain(dir0)
    entries = []
    for i in range(len(dirs) // 128):
        e = dirs[i * 128:(i + 1) * 128]; nl = struct.unpack_from("<H", e, 64)[0]
        entries.append((e[:max(0, nl - 2)].decode("utf-16-le"), e[66], struct.unpack_from("<I", e, 116)[0], struct.unpack_from("<I", e, 120)[0]))
    root = entries[0]
    for n, t, start, size in entries:
        if n in (name, "Book"):
            if size >= minicut:
                return chain(start)[:size]
            mini = chain(root[2]); mfat = []
            s = mfat0
            while s < 0xFFFFFFFA:
                mfat += struct.unpack_from(f"<{ssz//4}I", sec(s)); s = fat[s]
            out = b""; s = start
            while s < 0xFFFFFFFA:
                out += mini[s * mssz:(s + 1) * mssz]; s = mfat[s]
            return out[:size]
    raise ValueError("no workbook")

def rk(v):
    """An RK number: a 30-bit integer or the top 30 bits of a double, maybe times 100."""
    if v & 2:
        x = v >> 2
        if x & (1 << 29):
            x -= 1 << 30
    else:
        x = struct.unpack("<d", struct.pack("<Q", (v & 0xFFFFFFFC) << 32))[0]
    return x / 100 if v & 1 else x

def sheets(src):
    """{sheet name: {(row, col): value}} from a path or the file's bytes."""
    wb = ole_stream(src if isinstance(src, bytes) else open(src, "rb").read())
    sst, names, out, cur, pos = [], [], {}, None, 0
    recs = []
    while pos + 4 <= len(wb):
        typ, ln = struct.unpack_from("<HH", wb, pos); recs.append((typ, wb[pos + 4:pos + 4 + ln])); pos += 4 + ln
    i = 0
    while i < len(recs):
        typ, b = recs[i]
        if typ == 0x00FC:  # SST, with CONTINUE records
            parts = [b]; j = i + 1
            while j < len(recs) and recs[j][0] == 0x003C: parts.append(recs[j][1]); j += 1
            sst = _sst(parts)
        elif typ == 0x0085:
            nl, fl = b[6], b[7]; names.append(b[8:8 + nl * (2 if fl & 1 else 1)].decode("utf-16-le" if fl & 1 else "latin-1"))
        elif typ == 0x0809 and struct.unpack_from("<H", b, 2)[0] == 0x10:
            cur = names[len(out)] if len(out) < len(names) else str(len(out)); out[cur] = {}
        elif cur is not None and typ == 0x0203:
            r, c = struct.unpack_from("<HH", b); out[cur][(r, c)] = struct.unpack_from("<d", b, 6)[0]
        elif cur is not None and typ == 0x027E:
            r, c = struct.unpack_from("<HH", b); out[cur][(r, c)] = rk(struct.unpack_from("<I", b, 6)[0])
        elif cur is not None and typ == 0x00BD:
            r, c0 = struct.unpack_from("<HH", b); n = (len(b) - 6) // 6
            for k in range(n): out[cur][(r, c0 + k)] = rk(struct.unpack_from("<I", b, 4 + k * 6 + 2)[0])
        elif cur is not None and typ == 0x00FD:
            r, c, _, idx = struct.unpack_from("<HHHI", b); out[cur][(r, c)] = sst[idx] if idx < len(sst) else None
        i += 1
    return out

def _sst(parts):
    total, uniq = struct.unpack_from("<II", parts[0]); out = []; p, k = 8, 0
    data = parts[0]
    for _ in range(uniq):
        if p >= len(data): k += 1; data, p = parts[k], 0
        nch, fl = struct.unpack_from("<HB", data, p); p += 3
        rt = struct.unpack_from("<H", data, p)[0] if fl & 8 else 0; p += 2 if fl & 8 else 0
        ext = struct.unpack_from("<I", data, p)[0] if fl & 4 else 0; p += 4 if fl & 4 else 0
        s, left, wide = "", nch, fl & 1
        while left:
            avail = (len(data) - p) // (2 if wide else 1); take = min(left, avail)
            s += data[p:p + take * (2 if wide else 1)].decode("utf-16-le" if wide else "latin-1"); p += take * (2 if wide else 1); left -= take
            if left: k += 1; data = parts[k]; wide = data[0] & 1; p = 1
        p += rt * 4 + ext
        while p > len(data): p -= len(data); k += 1; data = parts[k]
        out.append(s)
    return out

if __name__ == "__main__":
    for n, cells in sheets(sys.argv[1]).items():
        rows = max(r for r, _ in cells) + 1 if cells else 0
        print(n, rows)
        for r in list(range(min(6, rows))) + list(range(max(0, rows - 3), rows)):
            print(" ", r, [cells.get((r, c)) for c in range(4)])
