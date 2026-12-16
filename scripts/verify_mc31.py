"""Contrasta los bytes reconstruidos con los identificadores de origen de Vercel."""
import base64
import hashlib
import json
import sys
from pathlib import Path
from preview import bundle

proof=json.loads(Path('docs/evidence/mc31-vercel.json').read_text())
data=bundle(sys.argv[1] if len(sys.argv)>1 else proof['revision'],proof['revision'])
assert all(proof[k]==value for k,value in data['meta'].items())
remote={entry['path']:entry['uid'] for entry in proof['files']}
expected={'src/'+item['file']:hashlib.sha1(base64.b64decode(item['data']),usedforsecurity=False).hexdigest()
          for item in data['files']}
print('Candidato',len(expected),'Vercel',len(remote))
for k in sorted(set(remote)|set(expected)):
    if remote.get(k)!=expected.get(k):
        print('Diferencia',k)
assert remote==expected
print('Fuentes y revisión verificadas',proof['revision'])
