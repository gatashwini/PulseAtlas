"""
Downloads real, open-access technical PDFs into data/ifs_docs/papers/.
Run this from your own machine/Claude Code environment (needs open internet
access, which this sandbox doesn't have).

Usage: python download_papers.py
"""
import os
import urllib.request

PAPERS = {
    "seas5_system_paper.pdf":
        "https://gmd.copernicus.org/articles/12/1087/2019/gmd-12-1087-2019.pdf",
    "seas5_user_guide.pdf":
        "https://www.ecmwf.int/sites/default/files/elibrary/2021/81237-seas5-user-guide_1.pdf",
    "aifs_data_driven_forecasting_system.pdf":
        "https://arxiv.org/pdf/2406.01465",
    "marine_heatwave_predictability_seas5.pdf":
        "https://os.copernicus.org/articles/20/265/2024/os-20-265-2024.pdf",
}

OUT_DIR = os.path.join("data", "ifs_docs", "papers")

def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    headers = {"User-Agent": "Mozilla/5.0 (PulseAtlas research download)"}
    for filename, url in PAPERS.items():
        dest = os.path.join(OUT_DIR, filename)
        print(f"Downloading {filename} ...")
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as resp, open(dest, "wb") as f:
                f.write(resp.read())
            print(f"  saved to {dest}")
        except Exception as e:
            print(f"  FAILED: {e} — download manually from {url}")

if __name__ == "__main__":
    main()
