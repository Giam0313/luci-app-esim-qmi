from playwright.sync_api import sync_playwright
from pathlib import Path
import os
source=(Path(__file__).resolve().parents[1]/'root/www/luci-static/resources/view/esim801.js').read_text()
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.getenv('CHROME'),timeout=8000,args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 page=browser.new_page(viewport={'width':375,'height':760})
 page.set_default_timeout(4000)
 page.set_content('<meta charset=utf-8><main></main>')
 page.evaluate("""(source)=>{
 window.events=[];
 function E(t,a={},children=[]){
 const e=document.createElement(t);
 Object.entries(a).forEach(([k,v])=>{if(typeof v=='function')e.addEventListener(k,v);else if(v!=null)e.setAttribute(k,v)});
 e.append(...children);return e;}
 const view={extend:o=>o},rpc={declare:({method})=>async (...args)=>{
 events.push([method,...args]);if(method==='status')return {phase:'ready',chip:'BF22128103020100840B81010A8203010000830100',eid:'00000000000000000000000000001234',rows:'98000000000000000000|01|E4B8ADE69687|41|42;98000000000000000001|00|45736B696D6F|41|42|010000;'};return {ok:true};}};
 const ui={showModal:(t,children)=>document.body.append(E('section',{},children)),hideModal:()=>document.querySelector('section').remove()};
 document.querySelector('main').append(new Function('E','view','rpc','ui',source)(E,view,rpc,ui).render());
}""",source)
 page.get_by_text('Eskimo',exact=True).wait_for(timeout=3000)
 assert page.evaluate('document.body.scrollWidth<=innerWidth')
 assert '89000000000000000010' not in page.inner_text('body')
 page.get_by_text('显示隐藏信息').click()
 assert '89000000000000000010' in page.inner_text('body')
 assert page.get_by_text('切换',exact=True).first.is_disabled()
 assert page.get_by_text('删除',exact=True).first.is_disabled()
 assert page.get_by_text('改昵称',exact=True).first.is_enabled()
 assert '00000000000000000000000000001234' in page.inner_text('body')
 assert page.locator('.es-size').all_text_contents()==['—','64.0 KiB']
 page.locator('.es-name strong').first.evaluate("(e)=>e.textContent='A'.repeat(64)")
 for width in [320,375,760,920,1280,2048]:
  page.set_viewport_size({'width':width,'height':850})
  assert page.evaluate('''()=>{
   const rect=e=>e.getBoundingClientRect();
   return document.body.scrollWidth<=innerWidth && Array.from(document.querySelectorAll('.es-row')).every(row=>{
    const blocks=Array.from(row.children).map(rect);
    return blocks.every((a,i)=>blocks.slice(i+1).every(b=>a.right<=b.left||b.right<=a.left||a.bottom<=b.top||b.bottom<=a.top));
   })
  }'''),width
 page.get_by_text('隐藏敏感信息').click()
 assert '00000000000000000000000000001234' not in page.inner_text('body')
 assert '89000000000000000010' not in page.inner_text('body')
 page.set_viewport_size({'width':375,'height':760})
 print('PASS 320-2048 px layout, size, privacy, disabled buttons')
 page.get_by_text('切换',exact=True).last.click()
 page.get_by_text('取消').click()
 assert not page.evaluate("events.some(e=>e[0]=='enable')")
 page.get_by_text('切换',exact=True).last.click()
 page.get_by_text('确认切换').click()
 assert page.evaluate("events.filter(e=>e[0]=='enable').length")==1
 page.get_by_text('改昵称').first.click()
 page.locator('input').fill('中文')
 page.get_by_text('写入昵称').click()
 assert page.evaluate("events.find(e=>e[0]=='rename')[2]")=='E4B8ADE69687'
 print('PASS Chromium mobile, privacy, cancel, confirm, UTF-8')
 assert '64.0 KiB' in page.inner_text('body')
 page.add_script_tag(path=str(Path(__file__).resolve().parents[1]/'root/www/luci-static/resources/esim801/jsQR.js'))
 code='LPA:1$demo.example.org$SAMPLE-123'
 for mode in range(3):
  page.get_by_text('下载 eSIM',exact=True).click()
  if mode==0:
   page.locator('input[type=file]').set_input_files(str(Path(__file__).with_name('example.gif')))
   page.get_by_text('识别成功',exact=False).wait_for()
  if mode==1:
   page.get_by_text('完整激活码',exact=True).first.click()
   page.locator('input[aria-label="完整激活码"]').fill(code)
  if mode==2:
   page.get_by_text('分段输入',exact=True).click()
   page.locator('input[aria-label="SM-DP+ 地址"]').fill('demo.example.org')
   page.locator('input[aria-label="匹配码"]').fill('SAMPLE-123')
  page.get_by_text('核对信息',exact=True).click()
  assert page.evaluate("events.filter(e=>e[0]=='download').length")==mode
  page.get_by_text('确认下载并安装',exact=True).click()
  assert page.evaluate("events.filter(e=>e[0]=='download').at(-1)[1]")==code
 print('PASS QR image, full code, separate fields, 64 KiB')
 assert page.get_by_text('删除',exact=True).count()==2
 page.get_by_text('删除',exact=True).last.click()
 page.get_by_text('取消').click()
 assert not page.evaluate("events.some(e=>e[0]=='delete')")
 page.get_by_text('删除',exact=True).last.click()
 page.locator('input').fill('9999')
 assert page.get_by_text('永久删除',exact=True).is_disabled()
 page.locator('input').fill('0010')
 page.get_by_text('永久删除',exact=True).click()
 assert page.evaluate("events.filter(e=>e[0]=='delete')")==[['delete','98000000000000000001','00000000000000000000000000001234']]
 print('PASS delete UI')
 browser.close()
