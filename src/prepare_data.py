"""Download two real UCI datasets also appearing in the paper's benchmarks."""
from pathlib import Path
from prepare_sources import ROOT, download
import json

URLS = {
    'spambase.data': 'https://archive.ics.uci.edu/static/public/94/spambase.zip',
    'german.data': 'https://archive.ics.uci.edu/static/public/144/statlog+german+credit+data.zip',
}

if __name__ == '__main__':
    import zipfile
    records = []
    for filename, url in URLS.items():
        dest = ROOT / 'data' / (filename + '.zip')
        record = download(url, dest)
        if not dest.exists():
            raise RuntimeError(record)
        with zipfile.ZipFile(dest) as archive:
            match = next(n for n in archive.namelist() if Path(n).name == filename)
            (ROOT / 'data' / filename).write_bytes(archive.read(match))
        records.append(record)
        print(record, flush=True)
    (ROOT / 'data' / 'sources.json').write_text(json.dumps(records, indent=2), encoding='utf-8')
