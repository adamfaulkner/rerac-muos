"""Measure only the managed SD2 shader cache, not the game dataset."""
from pathlib import Path
import json,os,subprocess
from common import work as root, ssh, ssh_env
remote='''from pathlib import Path
import json,os,struct,subprocess
p=Path('/mnt/sdcard/rerac/cache/gl-programs-v1')
if not any(row[1]=='/mnt/sdcard' for row in (line.split() for line in Path('/proc/mounts').read_text().splitlines())):raise RuntimeError('SD2 missing')
if any(x.is_symlink() for x in [p,*p.parents]):raise RuntimeError('Symlink')
files=[];formats=set()
for f in sorted(p.iterdir()):
 if f.is_symlink() or not f.is_file() or f.suffix!='.glbin':raise RuntimeError('Unexpected cache entry '+str(f))
 st=f.stat()
 with f.open('rb') as stream:header=stream.read(24)
 if len(header)!=24 or header[:8]!=b'RRCGLB01':raise RuntimeError('Invalid cache header')
 formats.add(struct.unpack('<I',header[12:16])[0])
 files.append({'name':f.name,'bytes':st.st_size,'allocated_bytes':st.st_blocks*512,'mtime_ns':st.st_mtime_ns})
du=subprocess.check_output(['du','-sk',str(p)],text=True)
print(json.dumps({'path':str(p),'entries':len(files),'file_bytes':sum(f['bytes'] for f in files),'allocated_bytes_including_directory':int(du.split()[0])*1024,'formats':sorted(formats),'files':files}))
'''
r=subprocess.run(ssh,input=remote.encode(),capture_output=True,env=ssh_env(),timeout=30)
if r.returncode:raise RuntimeError(r.stderr.decode())
data=json.loads(r.stdout);(root/'cache-size.json').write_text(json.dumps(data,indent=2))
print(json.dumps({k:v for k,v in data.items() if k!='files'}))
