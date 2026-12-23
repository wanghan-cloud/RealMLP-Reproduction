"""Download primary sources and record exact bytes and hashes."""
from pathlib import Path
import urllib.request
import hashlib
import json
import time

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'sources'
TARGET.mkdir(exist_ok=True)
URLS = {
    'paper.pdf': 'https://proceedings.neurips.cc/paper_files/paper/2024/file/2ee1c87245956e3eaa71aaba5f5753eb-Paper-Conference.pdf',
    'pypi_v1.json': 'https://pypi.org/pypi/pytabkit/1.0.0/json',
    'tree_v1.json': 'https://api.github.com/repos/dholzmueller/pytabkit/git/trees/v1.0.0?recursive=1',
    'README_v1.md': 'https://raw.githubusercontent.com/dholzmueller/pytabkit/v1.0.0/README.md',
    'README_current.md': 'https://raw.githubusercontent.com/dholzmueller/pytabkit/main/README.md',
}

def download(url, destination):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'AcademicReproduction/1.0'})
            with urllib.request.urlopen(req, timeout=45) as response:
                content = response.read()
            destination.write_bytes(content)
            return {'url': url, 'file': str(destination.relative_to(ROOT)),
                    'bytes': len(content), 'sha256': hashlib.sha256(content).hexdigest()}
        except Exception as exc:
            print(f'RETRY {destination.name}: {exc!r}', flush=True)
            if attempt == 2:
                return {'url': url, 'error': repr(exc)}
            time.sleep(1)

if __name__ == '__main__':
    from concurrent.futures import ThreadPoolExecutor
    def task(item):
        name, url = item
        record = download(url, TARGET / name)
        print(json.dumps(record, ensure_ascii=False), flush=True)
        return record
    records = list(ThreadPoolExecutor(max_workers=5).map(task, URLS.items()))
    (TARGET / 'download_manifest.json').write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding='utf-8')
