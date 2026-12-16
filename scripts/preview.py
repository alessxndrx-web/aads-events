"""Construye el lote de archivos para la API de Vercel a partir de objetos Git."""
import base64
import hashlib
import json
import re
import subprocess
import sys


def git(*args):
    return subprocess.check_output(['git', *args])


def bundle(ref, revision):
    if not re.fullmatch('[a-f0-9]{40}', revision):
        raise ValueError('SHA GitHub incompleto')
    tree = git('rev-parse', ref+'^{tree}').decode().strip()
    paths = git('ls-tree','-r','--name-only',tree).decode().splitlines()
    allowed = {'.python-version','manage.py','requirements.txt','vercel.json','build.sh'}
    files = {}
    for path in paths:
        if path.startswith(('portal/', 'aula/')) or path in allowed:
            files[path] = git('show',tree+':'+path)
    assert 'portal/revision.py' not in files
    hashes = {name:hashlib.sha256(raw).hexdigest() for name,raw in files.items()}
    source = hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest()
    meta = dict(revision=revision, tree=tree, source=source)
    files['portal/revision.py'] = ('RELEASE = '+repr(meta)+'\n').encode()
    return dict(meta=meta, files=[dict(file=name,encoding='base64',
                data=base64.b64encode(raw).decode()) for name,raw in files.items()])


if __name__ == '__main__':
    print(json.dumps(bundle(sys.argv[1],sys.argv[2])))
