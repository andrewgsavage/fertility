"""The Global Living Arrangements Database (GLAD), ages 25-39 from 2000, as a small table.

    https://zenodo.org/records/15655910/files/CORESIDENCE_GLAD_2025.Rda  (84 MB, md5 74cb9f7ccf9d6e7101f10b3979f133a9; CC BY 4.0)
    Galeano, Esteve, Turu, Garcia-Roman, Becca, Fang, Pohl, Trias-Prats 2025, Scientific Data, https://doi.org/10.1038/s41597-025-05787-y

The R file unpacks to 3.3 GB, too much for pyreadr here, so this reads R's serialization format as a stream, one column at a time, and keeps
only the rows and columns wanted. Each row is a count of people by sample, sex, age, marital status, education and living arrangement.
LAT puts a lone parent who lives with their own parents under "with children" (6x), so the index LAI, which lists who is in the home, is kept for those.
Writes data_dir("NSO")/living_arrangements/glad/glad_25_39.csv: sample, iso, year, source, country, sex, age, marst, edu, lat, lai (6x only), n, w.
"""

import gzip
import struct

import numpy as np
import pandas as pd

from common.paths import data_dir

GLAD = data_dir("NSO") / "living_arrangements" / "glad"
KEEP = {"SAMPLE", "CNTRY_ISO", "YEAR", "SOURCE", "CNTRY", "SEX", "AGE", "AGE2", "MARST", "EDATTAIN", "LAT", "LAI", "POP", "POPW"}
ORDER = ["SAMPLE", "CNTRY_ISO", "YEAR", "SOURCE", "CNTRY", "SUBCONTINENT", "CONTINENT", "SEX", "AGE", "MARST", "EDATTAIN", "LAT", "LAI", "POP", "POPW"]
BLOCK = 1 << 24


class Stream:
    def __init__(self, path):
        self.f, self.buf, self.at = gzip.open(path, "rb"), b"", 0

    def need(self, n):
        if len(self.buf) - self.at < n:
            self.buf = self.buf[self.at:] + self.f.read(max(n, BLOCK))
            self.at = 0
        return len(self.buf) - self.at

    def take(self, n):
        if self.need(n) < n:
            raise EOFError
        out = self.buf[self.at:self.at + n]
        self.at += n
        return out

    def int(self):
        return struct.unpack(">i", self.take(4))[0]


def strings(s, n, mask, width):
    """A character vector, as bytes of `width`, rows in `mask` only; None to skip it. Reads runs of equally long strings together."""
    out, done = [], 0
    while done < n:
        s.need(8)
        head = s.buf[s.at:s.at + 8]
        size = 8 + max(0, struct.unpack(">i", head[4:])[0])
        k = min(n - done, max(1, s.need(size) // size))
        a = np.frombuffer(s.buf, np.uint8, k * size, s.at).reshape(k, size)
        same = (a[:, :8] == np.frombuffer(head, np.uint8)).all(axis=1)
        k = k if same.all() else int(np.argmin(same))
        if width:
            m = slice(None) if mask is None else mask[done:done + k]
            text = a[:k, 8:8 + width][m]
            pad = np.zeros((len(text), width), np.uint8)
            pad[:, :text.shape[1]] = text
            out.append(pad.view(f"S{width}").ravel().copy())
        s.at += k * size
        done += k
    return np.concatenate(out) if out else None


def item(s, mask=None, keep=True, width=24, refs=None):
    """One R object. Long vectors come back as arrays; attributes of vectors are read and returned with them."""
    flags = s.int()
    kind, has_attr, has_tag = flags & 255, flags & 512, flags & 1024
    if kind == 254:
        return None
    if kind == 255:
        return refs[(flags >> 8) - 1]
    if kind == 1:  # symbol
        s.int()
        refs.append(s.take(s.int()).decode())
        return refs[-1]
    if kind == 2:  # pairlist
        out = {}
        while True:
            attr = item(s, refs=refs) if has_attr else None
            tag = item(s, refs=refs) if has_tag else None
            out[tag] = item(s, refs=refs)
            flags = s.int()
            kind, has_attr, has_tag = flags & 255, flags & 512, flags & 1024
            if kind == 254:
                return out
            assert kind == 2, kind
    if kind == 238:  # compact row names
        item(s, refs=refs), item(s, refs=refs), item(s, refs=refs)
        return None
    n = s.int()
    if kind == 16:
        v = strings(s, n, mask, width if keep else 0)
    elif kind in (10, 13, 14):
        size, out = (8, ">f8") if kind == 14 else (4, ">i4"), []
        size, kind_ = size
        for a in range(0, n, 1_000_000):
            x = np.frombuffer(s.take(size * min(1_000_000, n - a)), kind_)
            if keep:
                out.append((x if mask is None else x[mask[a:a + len(x)]]).astype(kind_[1:]))
        v = np.concatenate(out) if out else None
    else:
        raise ValueError(f"R type {kind}")
    attr = item(s, refs=refs) if has_attr else None
    return (v, attr) if attr else v


def main():
    s, refs = Stream(GLAD / "CORESIDENCE_GLAD_2025.Rda"), []
    assert s.take(7) == b"RDX3\nX\n"
    s.take(12)
    s.take(s.int())  # encoding
    s.int()
    assert item(s, refs=refs) == "GLAD"
    s.int(), s.int()
    out = []
    for name in ("single ages", "census age groups", "labour force survey age groups"):  # the fourth table repeats the second and third
        flags, cols = s.int(), s.int()
        assert flags & 255 == 19 and cols == len(ORDER)
        want, got, mask = name != "single ages", {}, None
        for column in ORDER:
            keep = want and column in KEEP
            v = item(s, mask, keep, 24 if column in ("SAMPLE", "CNTRY") else 16, refs)
            if column == "SAMPLE" and want:
                mask = pd.Series(v).str.decode("latin-1").str.extract(r"_(\d{4})")[0].astype(float).ge(2000).to_numpy()
                v = v[mask]
            if keep:
                got[column] = v
        names = [x.decode().replace("AGE2", "AGE") for x in item(s, refs=refs)["names"]]
        assert names == ORDER, names
        if not want:
            continue
        d = pd.DataFrame(got)
        d = d[d.AGE.isin([b"25-29", b"30-34", b"35-39"])]
        for c in d.columns:
            if d[c].dtype == object or d[c].dtype.kind == "S":
                d[c] = d[c].map(lambda b: b.decode("latin-1"))
        d["EDATTAIN"] = d.EDATTAIN.astype(str)
        d["LAI"] = d.LAI.where(d.LAT.str[0] == "6", "")
        out.append(d.groupby(["SAMPLE", "CNTRY_ISO", "YEAR", "SOURCE", "CNTRY", "SEX", "AGE", "MARST", "EDATTAIN", "LAT", "LAI"])[["POP", "POPW"]].sum().reset_index())
        print(name, len(out[-1]), "rows")
    d = pd.concat(out)
    d.columns = ["sample", "iso", "year", "source", "country", "sex", "age", "marst", "edu", "lat", "lai", "n", "w"]
    d.to_csv(GLAD / "glad_25_39.csv", index=False)


if __name__ == "__main__":
    main()
