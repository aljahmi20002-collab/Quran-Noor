import requests, struct, io, os, json, re, sys

FILE_ID = "1eUV-4RxxX5_AN2w1NKj7wpe-0BzKDqEN"
TOTAL = 3572859500

class Remote:
    def __init__(self):
        self.s = requests.Session()
        r = self.s.get("https://drive.usercontent.google.com/download",
                       params={"id": FILE_ID, "export": "download"}, timeout=60)
        inputs = dict(re.findall(r'<input[^>]*name="([^"]+)"[^>]*value="([^"]*)"', r.text))
        self.params = inputs
        self.url = "https://drive.usercontent.google.com/download"
        self.cache = {}
    def read(self, start, length):
        end = start + length - 1
        for attempt in range(4):
            try:
                r = self.s.get(self.url, params=self.params,
                               headers={"Range": f"bytes={start}-{end}"}, timeout=180)
                if r.status_code in (200, 206):
                    return r.content
            except Exception as e:
                print("retry", e, file=sys.stderr)
        raise IOError(f"failed {start} {length}")

def parse_extra(extra, need64):
    # returns dict of zip64 values
    i = 0
    vals = {}
    while i + 4 <= len(extra):
        hid, hsz = struct.unpack("<HH", extra[i:i+4])
        data = extra[i+4:i+4+hsz]
        if hid == 0x0001:
            vals['zip64'] = data
        i += 4 + hsz
    return vals

def list_entries(remote):
    tail_len = 200 + 65535
    tail = remote.read(TOTAL - tail_len, tail_len)
    idx = tail.rfind(b"PK\x05\x06")
    eocd = tail[idx:idx+22]
    (sig, disk, cd_disk, n_this, n_total, cd_size, cd_off, clen) = struct.unpack("<IHHHHIIH", eocd)
    zip64 = None
    if cd_off == 0xFFFFFFFF or n_total == 0xFFFF:
        loc_idx = tail.rfind(b"PK\x06\x07")
        (_, diskz, off64) = struct.unpack("<IIQ", tail[loc_idx:loc_idx+20])
        rec = remote.read(off64, 56)
        (sig64, size64, verm, verneed, diskno, cddisk, n_this64, n_total64, cd_size64, cd_off64) = struct.unpack("<IQHHIIQQQQ", rec[:56])
        cd_off = cd_off64; cd_size = cd_size64; n_total = n_total64
    print("entries", n_total, "cd_off", cd_off, "cd_size", cd_size, file=sys.stderr)
    cd = remote.read(cd_off, cd_size)
    entries = []
    i = 0
    while i < len(cd) - 4 and cd[i:i+4] == b"PK\x01\x02":
        (sig, vmade, vneed, flag, method, mtime, mdate, crc, csize, usize,
         nlen, elen, clen2, dstart, iattr, eattr, lho) = struct.unpack("<IHHHHHHIIIHHHHHII", cd[i:i+46])
        name = cd[i+46:i+46+nlen].decode("utf-8", "replace")
        extra = cd[i+46+nlen:i+46+nlen+elen]
        if csize == 0xFFFFFFFF or usize == 0xFFFFFFFF or lho == 0xFFFFFFFF:
            vals = parse_extra(extra, True).get('zip64')
            if vals:
                p = 0
                if usize == 0xFFFFFFFF:
                    usize = struct.unpack("<Q", vals[p:p+8])[0]; p += 8
                if csize == 0xFFFFFFFF:
                    csize = struct.unpack("<Q", vals[p:p+8])[0]; p += 8
                if lho == 0xFFFFFFFF:
                    lho = struct.unpack("<Q", vals[p+8:p+16])[0]
        entries.append(dict(name=name, method=method, csize=csize, usize=usize, lho=lho, flag=flag))
        i += 46 + nlen + elen + clen2
    return entries
