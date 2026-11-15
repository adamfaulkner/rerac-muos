"""Resume the explicitly authorized all-level cache population; one run at a time."""
from pathlib import Path
import datetime,json,re,struct,subprocess,sys
from common import work as root, scripts, name_for, host, batch
evidence=root
selector=sys.argv[1]
selected={'candidate':json.loads(Path(selector).read_text()), 'host':host, 'batch':batch}
identity=root/'population-candidate.json'
if identity.exists() and json.loads(identity.read_text()) != selected:
 raise RuntimeError('This population journal belongs to a different candidate; use a new work directory')
if not identity.exists():identity.write_text(json.dumps(selected,indent=2))
levels=[int(x) for x in sys.argv[2:]] or list(range(19))
assert all(0<=x<=18 for x in levels)
journal=root/'population.json'
records=json.loads(journal.read_text()) if journal.exists() else {}
def run(script,*args):
 subprocess.run([sys.executable,str(scripts/script),*map(str,args)],check=True)
for level in levels:
 key=str(level)
 if records.get(key,{}).get('passed'):continue
 name=name_for(level,'sweep')
 out=evidence/name
 print(f'POPULATE start level {level:02d}',flush=True)
 if not (out/'device-queue.py').exists():run('queue.py',selector,level)
 run('collect.py',name)
 controller=json.loads((out/'controller-result.json').read_text())
 log=(out/'last-game.log').read_text()
 png=(out/'frame.png').read_bytes()
 dimensions=struct.unpack('>II',png[16:24])
 assert controller['passed'] and controller['runtime_clean'] and not controller['forced'],controller
 assert dimensions==(640,480),dimensions
 assert 'OpenGL ES' in log, 'Expected actual GLES adapter; inspect device log'
 assert not re.search(r'\bERROR\b|panicked at|failed to create render pipeline|GL binary cache: rejected|GL binary cache: size limit|GL binary cache: write skipped',log), 'Inspect native log'
 hits=log.count('GL binary cache: hit '); stores=log.count('GL binary cache: stored ')
 assert hits+stores>0,'Missing cache evidence'
 record={'passed':True,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'run':name,'hits':hits,'stores':stores,'ready_messages':re.findall(r'shader cache sweep: all (\d+) pipelines ready',log),'bytes_log':len(log.encode()),'dimensions':dimensions}
 run('cleanup.py',name)
 records[key]=record
 tmp=journal.with_suffix('.tmp');tmp.write_text(json.dumps(records,indent=2));tmp.replace(journal)
 print('POPULATE done '+json.dumps(record),flush=True)
print(f'POPULATE retained completion records: {len(records)}/19',flush=True)
