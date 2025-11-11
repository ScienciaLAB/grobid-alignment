import requests, os

BASE_URL = "https://ftp.ncbi.nlm.nih.gov/pub/pmc/oa_package/00/00/"
SAVE_DIR = "data/pmc_oa/tar"
os.makedirs(SAVE_DIR, exist_ok=True)

resp = requests.get(BASE_URL)
links = [line.split('"')[1] for line in resp.text.splitlines() if ".tar.gz" in line]

for i, tar in enumerate(links[:100]):
    url = BASE_URL + tar
    print(f"Downloading {url} ({i+1}/{len(links[:100])})")
    r = requests.get(url)
    with open(os.path.join(SAVE_DIR, tar), "wb") as f:
        f.write(r.content)
