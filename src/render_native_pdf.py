"""Native Word PDF -> per-page PNG QA using the bundled PDFium runtime.

Fallback after the packaged render_docx.py cannot find LibreOffice on Windows.
The Word application exports the actual DOCX layout; this script only rasterizes.
"""
from pathlib import Path
import json
import pypdfium2 as pdfium

root = Path(__file__).resolve().parents[1]
folder = root / 'qa' / 'report'
pdf_path = folder / 'RealMLP期末报告.pdf'
pdf = pdfium.PdfDocument(str(pdf_path))
pages = []
for index in range(len(pdf)):
    page = pdf[index]
    bitmap = page.render(scale=2.0)
    image = bitmap.to_pil()
    target = folder / f'page-{index+1}.png'
    image.save(target)
    pages.append(dict(page=index+1, image=target.name, width=image.width, height=image.height))
    bitmap.close()
    page.close()
pdf.close()
(folder/'render_manifest.json').write_text(json.dumps(dict(backend='Microsoft Word COM export and bundled PDFium',
                                                        pages=pages),indent=2),encoding='utf-8')
print('Rendered',len(pages),'pages')
