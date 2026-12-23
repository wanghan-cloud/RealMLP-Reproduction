"""Fetch pinned author implementation and alternative author manuscript."""
import json
from pathlib import Path
from prepare_sources import ROOT, download

if __name__ == '__main__':
    target = ROOT / 'sources'
    repo = 'https://api.github.com/repos/dholzmueller/realmlp-td-s_standalone'
    record = download(repo + '/commits/main', target / 'standalone_commit.json')
    print(record, flush=True)
    commit = json.loads((target / 'standalone_commit.json').read_text())['sha']
    record = download(repo + '/git/trees/' + commit + '?recursive=1', target / 'standalone_tree.json')
    print(record, flush=True)
    tree = json.loads((target / 'standalone_tree.json').read_text())['tree']
    out = ROOT / 'vendor' / 'realmlp_td_s'
    out.mkdir(parents=True, exist_ok=True)
    records = []
    for item in tree:
        if item['type'] == 'blob' and (item['path'].endswith('.py') or item['path'] in ['README.md', 'LICENSE', 'requirements.txt']):
            dest = out / item['path']
            dest.parent.mkdir(parents=True, exist_ok=True)
            records.append(download('https://raw.githubusercontent.com/dholzmueller/realmlp-td-s_standalone/' + commit + '/' + item['path'], dest))
            print(item['path'], flush=True)
    (target / 'standalone_manifest.json').write_text(json.dumps({'commit': commit, 'files': records}, indent=2), encoding='utf-8')
    print(download('https://arxiv.org/pdf/2407.04491v3', target / 'author_manuscript_v3.pdf'), flush=True)
