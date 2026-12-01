"""下載官方原始資料與來源雜湊。以 python -m scripts.download_data 執行。"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

RAW = Path(__file__).resolve().parents[1] / 'data' / 'raw'
MOHW = 'https://www.mohw.gov.tw/'
LTC = 'https://1966.gov.tw/LTC/'
RIS = 'https://www.ris.gov.tw/info-popudata/app/awFastDownload/'
RIS_API = 'https://www.ris.gov.tw/rs-opendata/api/v1/datastore/ODRP014/'
STAFF_CSV = ('https://www.opendata.mohw.gov.tw/dataset/opendata/lc/173368/'
             '113%E5%B9%B4%E9%95%B7%E6%9C%9F%E7%85%A7%E9%A1%A7%E5%8D%81%E5%B9%B4%E8%A8%88%E7%95%AB2.0-%E7%85%A7%E9%A1%A7%E6%9C%8D%E5%8B%99%E5%93%A1%E4%BA%BA%E6%95%B8.csv')
ARCHIVE = 'https://scidm.nchc.org.tw/dataset/e97231a3-6479-4ee8-8e9b-56709abcb148/resource/ec2e7dff-7f11-42c6-8783-e4a9f533055b/nchcproxy/%E9%95%B7%E7%85%A7ABC%E6%93%9A%E9%BB%9E'

URLS = {
    'pop.ods': RIS + 'file/y0s5-00000.ods/y0s5/00000/',
    'pop26.json': RIS_API + '11508',
    **{f'pop26-{page}.json': RIS_API + f'11508?page={page}' for page in range(2, 5)},
    'plan.pdf': MOHW + 'dl-98526-31ea7422-1b07-414b-a2a4-51e38c070ee4.html',
    'old.pdf': MOHW + 'dl-88608-9d7a650b-ac63-43cb-a469-7d1cb37a2d77.html',
    'resources.pdf': MOHW + 'dl-89795-52476cf8-4945-4713-9053-80ea95723d9d.html',
    'resources26.pdf': MOHW + 'dl-100155-aa1e7bc3-0c2a-4b3b-bdd5-c24b57461eaf.html',
    'staff.pdf': MOHW + 'dl-94417-d3eff46f-c0ab-4976-9e76-7499c0855779.html',
    'staff24.csv': STAFF_CSV,
    'abc-archive.csv': ARCHIVE,
    'boundaries.zip': 'https://maps.nlsc.gov.tw/download/%E7%B8%A3%E5%B8%82%E7%95%8C%E7%B7%9A%28TWD97%E7%B6%93%E7%B7%AF%E5%BA%A6%29.zip',
}

def download(raw, names):
    raw.mkdir(parents=True, exist_ok=True)
    manifest_path = raw / 'manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8')) if manifest_path.exists() else {}
    for name in names:
        request = Request(URLS[name], headers={'User-Agent': 'LTC-dashboard/1.0 (public statistics)'})
        with urlopen(request, timeout=90) as response:
            content = response.read()
            final_url = response.geturl()
        suffix = Path(name).suffix
        expected = {'.pdf': b'%PDF', '.ods': b'PK', '.zip': b'PK', '.json': b'{'}.get(suffix)
        if expected and not content.lstrip().startswith(expected):
            raise ValueError(f'{name} 下載格式錯誤')
        if suffix == '.csv' and ',' not in content.decode('utf-8-sig').splitlines()[0]:
            raise ValueError(f'{name} 下載格式錯誤')
        temporary = raw / (name + '.tmp')
        temporary.write_bytes(content)
        temporary.replace(raw / name)
        manifest[name] = {
            'download_url': final_url,
            'downloaded_at': datetime.now(timezone.utc).date().isoformat(),
            'sha256': hashlib.sha256(content).hexdigest(),
            'bytes': len(content),
        }
        temporary = manifest_path.with_suffix('.tmp')
        temporary.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        temporary.replace(manifest_path)
        print(f'{name}  {len(content):,} bytes')

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--raw', type=Path, default=RAW)
    parser.add_argument('files', nargs='*')
    args = parser.parse_args()
    download(args.raw, args.files or URLS)
