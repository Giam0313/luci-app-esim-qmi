"""Reproduce three GET RESPONSE chunks with artificial IDs and same field lengths."""
from pathlib import Path
import subprocess,sys
parser=Path(__file__).resolve().parents[1]/'root/usr/share/esim801/tlv.awk'
def tlv(tag,s):
 n=len(s)//2
 return tag+(f'{n:02X}' if n<128 else f'82{n:04X}')+s
def parse(data):
 return subprocess.run(['awk','-f',str(parser)],input=data+'\n',capture_output=True,text=True)
lengths=[(19,6,10),(10,6,10),(0,6,6),(28,8,8),(27,13,16),(15,4,4),(7,6,10),(26,6,10),(31,6,7),(0,7,12)]
ids=['980000000000000000'+x for x in '55 94 F8 F7 F6 F4 35 86 90 F3'.split()]
rows=''
for i,(n,s,p) in enumerate(lengths):
 fields=tlv('5A',ids[i])+tlv('9F70','01' if i==2 else '00')
 if n:fields+=tlv('90','41'*n)
 rows+=tlv('E3',fields+tlv('91','42'*s)+tlv('92','43'*p))
data=tlv('BF2D',tlv('A0',rows))
assert len(data)==569*2
if len(sys.argv)>1 and sys.argv[1]=='--fixture':
 print(data);sys.exit()
res=parse(data)
assert res.returncode==0 and len(res.stdout.splitlines())==10,res
assert res.stdout.splitlines()[2].startswith(ids[2]+'|01|')
for bad in ('8F','FF','A8','F0'+'1'):
 assert parse(data.replace(ids[2],ids[2][:-2]+bad)).returncode!=0
assert parse(data.replace(ids[2],ids[0])).returncode!=0
print('PASS 569 bytes, 10 mixed ICCIDs, malformed padding, duplicate')
