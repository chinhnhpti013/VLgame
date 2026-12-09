#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Dựng dữ liệu cho trang web tĩnh trong docs/.

Copy 13 file JSON từ out/ sang docs/data/ rồi ghi thêm docs/data/meta.json.
Không tính toán gì: mọi con số trên trang đến từ các file mà refresh_655.py
sinh ra, nên trang không bao giờ lệch với dữ liệu.

    python scripts/lam_trang.py                     # out/ -> docs/data/
    python scripts/lam_trang.py --out out --docs docs

meta.json chỉ chứa thời điểm dựng và danh sách file kèm kích thước. Cửa sổ kỳ,
kỳ tiếp theo và số kỳ đang chờ đều do trang tự suy ra từ ky_quay.json ở phía
trình duyệt — như vậy chúng không cũ đi giữa hai lần dựng.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import pathlib
import shutil
import sys

# 13 file dataset, đúng thứ tự mà đường ống sinh ra.
DATASETS = [
    "ky_quay.json",
    "quy_luat.json",
    "quy_luat_chi_tiet.json",
    "du_doan.json",
    "boi_canh.json",
    "backtest.json",
    "chien_luoc.json",
    "ve_cuoc.json",
    "thuat_toan.json",
    "thuat_toan_chi_tiet.json",
    "xac_suat_so.json",
    "kiem_dinh.json",
    "du_doan_ensemble.json",
]

# File phụ, thiếu cũng không sao.
TUY_CHON = ["power655_200ky.csv"]


def bam(duong_dan: pathlib.Path) -> str:
    h = hashlib.sha256()
    with duong_dan.open("rb") as f:
        for khoi in iter(lambda: f.read(65536), b""):
            h.update(khoi)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description="Dựng docs/data/ từ out/")
    ap.add_argument("--out", default="out", help="thư mục dữ liệu sinh ra (mặc định: out)")
    ap.add_argument("--docs", default="docs", help="thư mục trang web (mặc định: docs)")
    doi = ap.parse_args()

    goc = pathlib.Path(__file__).resolve().parent.parent
    nguon = (goc / doi.out).resolve()
    dich = (goc / doi.docs / "data").resolve()

    if not nguon.is_dir():
        print(f"LOI: khong thay thu muc {nguon}", file=sys.stderr)
        print("     chay refresh_655.py truoc:", file=sys.stderr)
        print("     python .claude/skills/power655/scripts/refresh_655.py --out out", file=sys.stderr)
        return 1

    thieu = [t for t in DATASETS if not (nguon / t).is_file()]
    if thieu:
        print(f"LOI: thieu {len(thieu)}/13 file trong {nguon}:", file=sys.stderr)
        for t in thieu:
            print(f"     - {t}", file=sys.stderr)
        print("     chay lai refresh_655.py (bo --no-ml neu da dung)", file=sys.stderr)
        return 1

    dich.mkdir(parents=True, exist_ok=True)

    files_meta = []
    for ten in DATASETS + TUY_CHON:
        src = nguon / ten
        if not src.is_file():
            continue

        # JSON phải parse được trước khi lên trang: file hỏng thì trang trắng,
        # và lỗi đó rất khó thấy nếu chỉ copy mù.
        if ten.endswith(".json"):
            try:
                noi_dung = json.loads(src.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError) as e:
                print(f"LOI: {ten} khong phai JSON hop le: {e}", file=sys.stderr)
                return 1
            so_dong = len(noi_dung) if isinstance(noi_dung, list) else None
        else:
            so_dong = None

        shutil.copy2(src, dich / ten)
        muc = {"ten": ten, "bytes": src.stat().st_size, "sha256": bam(src)[:16]}
        if so_dong is not None:
            muc["so_dong"] = so_dong
        files_meta.append(muc)
        dong = f"{so_dong} dòng" if so_dong is not None else ""
        print(f"  {ten:<28} {src.stat().st_size:>8,} B  {dong}")

    meta = {
        "tao_luc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "so_dataset": len(DATASETS),
        "files": files_meta,
    }
    (dich / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )

    print(f"\n{len(files_meta)} file -> {dich}")
    print(f"meta.json tao_luc = {meta['tao_luc']}")
    print("\nXem thu o may:  python -m http.server -d docs 8000   ->  http://localhost:8000")
    print("Day len web:    git add docs && git commit && git push")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
