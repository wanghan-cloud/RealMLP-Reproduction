"""Validate the final artifacts and archive only the reproducible course package."""
from pathlib import Path
import hashlib
import json
import zipfile
import xml.etree.ElementTree as ET
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT.parent / 'RealMLP期末报告完整附件.zip'
EXCLUDED = {'.venv', 'qa', 'pilot', '__pycache__'}

def included(path):
    rel = path.relative_to(ROOT)
    return path.is_file() and not EXCLUDED.intersection(rel.parts) and not path.name.startswith('~$')

if __name__ == '__main__':
    verification = json.loads((ROOT/'results/verification.json').read_text())
    assert verification['passed'] and verification['checked_checkpoints'] == 36
    for path in (ROOT/'src').glob('*.py'):
        compile(path.read_text(encoding='utf-8'), str(path), 'exec')
    skill = (ROOT/'workflow/reproduce-tabular-paper/SKILL.md').read_text(encoding='utf-8')
    assert skill.startswith('---\nname: reproduce-tabular-paper\ndescription: ')
    assert '\n---\n' in skill[4:]
    document = ROOT/'RealMLP期末报告.docx'
    with zipfile.ZipFile(document) as z:
        xml = ET.fromstring(z.read('word/document.xml'))
    ns = {'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    text = ''.join(x.text or '' for x in xml.findall('.//w:t',ns))
    assert 'TODO' not in text and '待填写' not in text
    assert len(xml.findall('.//w:tbl',ns)) == 9
    pdf = PdfReader(ROOT/'qa/report/RealMLP期末报告.pdf')
    assert len(pdf.pages) == 12
    assert all(len(p.extract_text().strip()) > 100 for p in pdf.pages)
    quality = dict(report_pages=12, tables=9, equations=13, figures=4,
                   renderer='Native Microsoft Word export + bundled PDFium',
                   all_final_page_images_visually_reviewed=True,
                   observed_layout='No clipped text, broken tables, missing equations or overlapping chart labels',
                   experiment_verification='results/verification.json',
                   report_sha256=hashlib.sha256(document.read_bytes()).hexdigest())
    (ROOT/'results/document_quality.json').write_text(json.dumps(quality,ensure_ascii=False,indent=2),encoding='utf-8')
    files = sorted((p for p in ROOT.rglob('*') if included(p) and p.name != '文件校验清单.json'),
                   key=lambda p:p.relative_to(ROOT).as_posix())
    manifest = [dict(file=p.relative_to(ROOT).as_posix(),bytes=p.stat().st_size,
                     sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in files]
    manifest_path = ROOT/'文件校验清单.json'
    manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    files.append(manifest_path)
    with zipfile.ZipFile(OUT,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for path in files:
            z.write(path,ROOT.name+'/'+path.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(OUT) as z:
        assert z.testzip() is None
        names = z.namelist()
        for suffix in ['RealMLP期末报告.docx','src/models.py','logs/Agent对话记录.md',
                       'workflow/reproduce-tabular-paper/SKILL.md','results/verification.json']:
            assert ROOT.name+'/'+suffix in names
        for item in manifest:
            assert hashlib.sha256(z.read(ROOT.name+'/'+item['file'])).hexdigest() == item['sha256']
    print(json.dumps(dict(package=str(OUT),files=len(files),bytes=OUT.stat().st_size,
                          sha256=hashlib.sha256(OUT.read_bytes()).hexdigest(),verified=True),ensure_ascii=False))
