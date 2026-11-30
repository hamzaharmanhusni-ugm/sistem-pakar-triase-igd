"""Rakit paket Hugging Face Space di build/hf-space/ (folder ini di-gitignore).
Isi: berkas space/ (space_app.py, requirements.txt) + app/, kb/, web/, dan README.md yang dibangkitkan dari
README repo (frontmatter diambil dari space/README.md). README Space alamat ringkas ikut dibangkitkan ke
build/hf-pintu/README.md dengan frontmatter space-pintu/README.md, sehingga kedua Space selalu sama dengan GitHub.
Tidak membawa data/, .env, tes, dokumen, maupun berkas GraphDB lokal.
Pemakaian:  python tools/build_space.py   lalu
            hf upload Hamzaharman/sistem-pakar-triase-igd build/hf-space . --repo-type space
            hf upload SistemPakar/triase-igd build/hf-pintu/README.md README.md --repo-type space"""
import re
import shutil
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'build' / 'hf-space'
PINTU = ROOT / 'build' / 'hf-pintu'
SKIP = shutil.ignore_patterns('__pycache__', '*.pyc', 'triagekg.*', 'visits.csv', 'build_evidence.py')
REPO = 'hamzaharmanhusni-ugm/sistem-pakar-triase-igd'


def frontmatter(path):
    text = path.read_text(encoding='utf-8')
    return text[:text.index('---', 3) + 3] + '\n\n'


def readme_for_hf():
    """README repo dengan tautan relatif diubah menjadi tautan GitHub (gambar lewat raw), dan alert GitHub
    ([!IMPORTANT]) diubah menjadi kutipan biasa karena Hugging Face tidak mengenalnya."""
    body = (ROOT / 'README.md').read_text(encoding='utf-8')

    def absolute(m):
        img, label, target = m.group(1), m.group(2), m.group(3) or m.group(4)
        if re.match(r'^(https?:|#|mailto:)', target):
            return m.group(0)
        base = f'https://raw.githubusercontent.com/{REPO}/main/' if img else f'https://github.com/{REPO}/blob/main/'
        return f'{img}[{label}]({base}{quote(target)})'

    body = re.sub(r'(!?)\[([^\]]*)\]\((?:<([^>]+)>|([^)\s]+))\)', absolute, body)
    return body.replace('> [!IMPORTANT]\n> ', '> **Penting:** ')


if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir(parents=True)
for f in (ROOT / 'space').iterdir():
    shutil.copy2(f, OUT / f.name)
for d in ['app', 'kb', 'web']:
    shutil.copytree(ROOT / d, OUT / d, ignore=SKIP)
hf_body = readme_for_hf()
(OUT / 'README.md').write_text(frontmatter(ROOT / 'space' / 'README.md') + hf_body, encoding='utf-8')
PINTU.mkdir(parents=True, exist_ok=True)
(PINTU / 'README.md').write_text(frontmatter(ROOT / 'space-pintu' / 'README.md') + hf_body, encoding='utf-8')
files = sorted(p.relative_to(OUT).as_posix() for p in OUT.rglob('*') if p.is_file())
assert not any(n.endswith('.env') or n.startswith('data/') for n in files), 'berkas rahasia/data ikut terbawa'
print(f'{len(files)} berkas di {OUT}; README Space alamat ringkas di {PINTU / "README.md"}')
