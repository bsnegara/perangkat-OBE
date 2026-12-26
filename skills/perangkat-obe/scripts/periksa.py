#!/usr/bin/env python3
"""Memeriksa keselarasan mk.json. Kode keluar 1 bila masih ada yang SALAH."""
import argparse
import sys

import obe

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("mk", help="berkas mk.json")
a = p.parse_args()
d = obe.muat(a.mk)
temuan = obe.periksa(d)
for tingkat, letak, pesan in sorted(temuan, key=lambda x: x[0] != "SALAH"):
    print(f"{tingkat:<10} {letak}: {pesan}")
n = sum(x[0] == "SALAH" for x in temuan)
print(f"\n{n} SALAH, {len(temuan) - n} PERHATIAN")
print("Bobot CPMK:", ", ".join(f"{k} {obe.angka(v)}%" for k, v in obe.bobot_cpmk(d).items()))
print("Bobot CPL :", ", ".join(f"{k} {obe.angka(v)}%" for k, v in obe.bobot_cpl(d).items()))
sys.exit(1 if n else 0)
