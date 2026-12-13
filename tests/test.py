"""Run the real shell worker with a synthetic 10-profile qmicli."""
from pathlib import Path
import os, tempfile, subprocess, json
base=Path(__file__).resolve().parents[1]
app=base/'root/usr/share/esim801'
def tlv(tag,data):
 n=len(data)//2
 return tag+(f'{n:02X}' if n<128 else f'82{n:04X}')+data
def card(nick,count=10):
 rows=''
 for i in range(count):
  raw=f'980000000000000000{i:02d}'
  if i==1:raw='980000000000000000F8'
  name=('示例' +str(i)).encode().hex().upper()
  rows+=tlv('E3',tlv('5A',raw)+'9F7001'+('01' if i==0 else '00')+tlv('90',nick if i==1 else name)+tlv('91','54657374')+tlv('92',name)+(tlv('9F25','010000') if i==1 else ''))
 return tlv('BF2D',tlv('A0',rows))
target='980000000000000000F8'
new='新名字'.encode().hex().upper()
with tempfile.TemporaryDirectory() as td:
 d=Path(td)
 def exe(name,s):
  p=d/name;p.write_text('#!/bin/sh\n'+s);p.chmod(0o755)
 exe('qmicli',r"""
echo "$*" >>log
case "$*" in
 *--uim-open*) echo "Open Logical Channel operation successfully completed: 1"; echo " CID: '7'"; exit;;
 *--uim-read*) echo 'Read result:';echo 98:00:00:00:00:00:00:00:00:F8;exit;;
 *--client-cid=7*) ;;
 *) exit 2;;
esac
case "$*" in
 *--uim-close*) exit 0;;
 *81E2910003BF2200) result=BF22128103020100840B81010A82030100008301009000;;
 *81E2910006BF3E035C015A) result=BF3E125A10000000000000000000000000000000009000;;
 *81E291000DBF2D0A5C085A9F709091929F25)
  if [ "$MODE" = ready ];then result=6A80;else cp card pending;result=6100;fi;;
 *81E291000BBF2D085C065A9F70909192) cp card pending;result=6100;;
 *01C00000*)
  if [ -e switch ];then echo timeout >&2;exit 1;fi
  chunk=$(cut -c1-512 pending); rest=$(cut -c513- pending)
  echo "$rest" >pending
  if [ -z "$rest" ];then result=${chunk}9000;elif [ "${#rest}" -ge 512 ];then result=${chunk}6100;else result=${chunk}61$(printf '%02X' $((${#rest}/2%256)));fi;;
 *81E291000FBF330C5A0A980000000000000000F8)
  case "$MODE" in
   timeout) exit 1;;
   delete_rejected) result=BF33038001039000;;
   delete_unknown) result=BF33038001009000;;
   *) cp newcard card;result=BF33038001009000;;
  esac;;
 *81E2910014BF3111A00C5A0A980000000000000000F88101FF)
  if [ "$MODE" = rejected ];then result=BF31038001039000;else touch switch;result=6106;fi;;
 *81E291001ABF29175A0A980000000000000000F89009E696B0E5908DE5AD97) cp newcard card;result=BF29038001009000;;
 *) echo "unexpected $*" >&2; exit 1;;
esac
echo "Send APDU operation successfully completed: $(echo "$result"|sed 's/../&:/g;s/:$//')"
""")
 exe('ifstatus','touch queried; exit 1')
 exe('jsonfilter','echo true')
 exe('sleep','echo 15 > clock')
 w=(app/'worker').read_text().replace('/var/run/esim801',td).replace('/usr/share/esim801',str(app)).replace('/proc/uptime','clock')
 (d/'worker').write_text(w)
 for action,expected in [('refresh','ready'),('rename','renamed'),('enable','rejected'),('enable','switched'),('enable','already'),('enable','missing'),('enable','list_error')]:
  (d/'lock').mkdir();(d/'clock').write_text('0');(d/'log').write_text('')
  (d/'card').write_text(card('4142')[:-2] if expected=='list_error' else card('4142'))
  if expected=='ready':
   (d/'card').write_bytes(subprocess.check_output(['python3',str(base/'tests/mixed.py'),'--fixture']))
  (d/'newcard').write_text(card(new))
  (d/'switch').unlink(missing_ok=True)
  t='98000000000000000000' if expected=='already' else target
  if expected=='missing':t='98000000000000009999'
  subprocess.run(['sh','worker',action,t,new],cwd=d,env=dict(os.environ,PATH=td+':'+os.environ['PATH'],MODE=expected),timeout=30)
  s=json.loads((d/'state').read_text());log=(d/'log').read_text()
  assert s['phase']==expected,(s,log)
  assert not (d/'lock').exists() and '--uim-close' in log
  assert log.count('BF3111')==int(expected in ['switched','rejected'])
  assert 'online' not in s and not (d/'queried').exists()
  if expected=='switched':
   assert target+'|01|' in s['rows'] and s['chip'] and s['elapsed']==0
   assert '|010000;' in s['rows'] and 'BF2D085C' not in log
   assert log.count('--uim-read')==1 and (d/'clock').read_text()=='0'
  if expected=='ready':
   assert 'BF2D085C' in log and 'BF2D0A5C' in log
   assert len(s['eid'])==32 and s['rows'].count(';')==10 and s['chip'].startswith('BF22')
   assert log.count('01C0000000')==2 and '01C0000039' in log
  print('PASS',expected)

 for mode in ['deleted','delete_active','card_changed','delete_rejected','delete_unknown','timeout','missing']:
  (d/'lock').mkdir();(d/'log').write_text('')
  (d/'card').write_text(card('4142',2))
  (d/'newcard').write_text(card('4142',1))
  t={'delete_active':'98000000000000000000','missing':'98000000000000009999'}.get(mode,target)
  subprocess.run(['sh','worker','delete',t,('1' if mode=='card_changed' else '0')*32],cwd=d,env=dict(os.environ,PATH=td+':'+os.environ['PATH'],MODE=mode),timeout=30)
  s=json.loads((d/'state').read_text());log=(d/'log').read_text()
  assert s['phase']==('delete_unknown' if mode=='timeout' else mode),(s,log)
  assert log.count('BF33')==int(mode not in ['delete_active','card_changed','missing'])
  assert not (d/'lock').exists()
  if mode=='deleted':assert target not in s['rows'] and '|01|' in s['rows']
  print('PASS delete',mode)
 import shutil,time
 shutil.copy(app/'tlv.awk',d/'tlv.awk')
 (d/'worker').write_text(w.replace(str(app),td))
 exe('download',"""payload=$(cat)
 case "$payload" in *SAMPLE-123*) :;; *) exit 1;; esac
 test "$1" = 7 && test "$2" = 1 && test "${#3}" = 32 || exit 1
 cp newcard card
 echo dl_done
 """)
 rpc=(base/'root/usr/libexec/rpcd/esim801').read_text().replace('/var/run/esim801',td).replace('/usr/share/esim801',td)
 (d/'rpc').write_text(rpc)
 for count in (10,11):
  (d/'card').write_text(card('4142'))
  (d/'newcard').write_text(card('4142',count))
  (d/'log').write_text('')
  r=subprocess.check_output(['sh','rpc','call','download'],input=b'{"code":"LPA:1$demo.example.org$SAMPLE-123","cc":"","eid":"00000000000000000000000000000000"}',cwd=d,env=dict(os.environ,PATH=td+':'+os.environ['PATH']))
  assert json.loads(r)['ok']
  for _ in range(300):
   if not (d/'lock').exists():break
   time.sleep(.1)
  s=json.loads((d/'state').read_text())
  assert s['phase']==('dl_done' if count==11 else 'dl_verify'),s
  assert 'SAMPLE-123' not in str(s) and 'BF3111' not in (d/'log').read_text()
  print('PASS async download',s['phase'])
