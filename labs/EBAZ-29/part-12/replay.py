"""Offline SLCR map validation. No board access."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root / 'KonSol-1.7.0'))
import ebaz_slcr as slcr

path = Path(sys.argv[1]) if len(sys.argv)>1 else root/'evidence/reconstructed.txt'
if path.suffix.lower()=='.dtb':
    data = slcr.offline(path)
else:
    raw = path.read_text(encoding='utf-8-sig')
    data = slcr.parse(json.loads(raw)['raw'] if path.suffix.lower()=='.json' else raw)
result = slcr.analyze(data)
result.update(model=data['model'], bindings=data['bindings'], maps=data['maps'], config=data['config'])
if data['model'] != 'KonSol EBAZ4205 ETH125 v1.2':
    result['warnings'].append('model')
result['dt_pass'] = not result['warnings']
print(json.dumps(result, indent=2, sort_keys=True))
sys.exit(int(not result['dt_pass']))
