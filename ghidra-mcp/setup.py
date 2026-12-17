"""Install Ghidra and the bridge locally on Fedora x86_64."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

base = Path(__file__).resolve().parent
os.chdir(base)
rt = base/'runtime'
rt.mkdir(exist_ok=True)
run = lambda *args: subprocess.run(args, check=True)

def asset(repo, tag, pattern, expected=None):
    url = f'https://api.github.com/repos/{repo}/releases/tags/{tag}'
    meta = json.loads(subprocess.check_output(['curl','-fsSL','--retry','2',url]))
    item, = [a for a in meta['assets'] if Path(a['name']).match(pattern)]
    dest = rt/Path(item['name']).name
    digest = expected or (item.get('digest') or '').removeprefix('sha256:')
    if len(digest)!=64:
        raise SystemExit(f'Missing SHA-256 for {dest}')
    if not dest.exists():
        part = dest.with_suffix('.part')
        run('curl','-fL','--retry','2','-o',part,item['browser_download_url'])
    else:
        part = dest
    with part.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=digest:
            raise SystemExit(f'SHA-256 mismatch for {part}')
    part.replace(dest)
    return dest

if not Path('SamXAP2/data').exists():
    raise SystemExit('Missing SamXAP2. Run: git clone https://github.com/SamL98/xap2 SamXAP2')
jdk = Path('/usr/lib/jvm/java-25-openjdk')
if not (jdk/'bin/javac').exists() or not (jdk/'lib/libawt_xawt.so').exists():
    raise SystemExit('Please run in a Fedora terminal: sudo dnf install java-25-openjdk java-25-openjdk-devel')
if not (rt/'jdk').exists():
    (rt/'jdk').symlink_to(jdk)
run(rt/'jdk/bin/javac','-version')
archive=asset('NationalSecurityAgency/ghidra','Ghidra_12.2_build','ghidra_12.2_PUBLIC_*.zip',
              '2c2cd776db3c1f6a097ba418922378ac3649cadd5e844a6f5f088ae628a7be67')
repo='bethington/ghidra-mcp'
plugin=asset(repo,'v7.2.0','GhidraMCP-7.2.0.zip')
wheel=asset(repo,'v7.2.0','ghidra_mcp_bridge-7.2.0-py3-none-any.whl')
g=rt/'ghidra'
if not g.exists():
    with tempfile.TemporaryDirectory(dir=rt) as tmp:
        run('unzip','-q',archive,'-d',tmp)
        src=Path(tmp)/'ghidra_12.2_PUBLIC'
        shutil.copytree('../disasm/XAP',src/'Ghidra/Processors/XAP')
        src.rename(g)
if not (g/'Ghidra/Processors/SamXAP2').exists():
    shutil.copytree('SamXAP2',g/'Ghidra/Processors/SamXAP2')
if not (rt/'project').exists():
    shutil.copytree('../disasm/project',rt/'project')
run('bash','check.sh')
run('python3','-m','venv',rt/'venv')
run(rt/'venv/bin/python','-m','pip','install',wheel)
bridge=rt/'venv/bin/bridge-mcp-ghidra'
run(bridge,'--help')
print('Install the extension via File > Install Extensions > +:',plugin,flush=True)
run('bash','start.sh')
