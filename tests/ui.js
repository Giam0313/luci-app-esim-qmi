const assert=require('assert'),fs=require('fs');
const source=fs.readFileSync(__dirname+'/../root/www/luci-static/resources/view/esim801.js','utf8');
function E(t,a={},children=[]){return {t,...a,children,addEventListener(k,f){this[k]=f},append(...c){this.children.push(...c)},replaceChildren(){this.children=[]}}}
let events=[],modal,root;
const view={extend:o=>o},rpc={declare:({method})=>async (...args)=>{
 events.push([method,...args]);if(method==='status')return {phase:'switched',chip:'BF22128103020100840B81010A8203010000830100',eid:'00000000000000000000000000001234',rows:'98000000000000000000|01|E4B8ADE69687|41|42;980000000000000000F8|00|45736B696D6F|41|42;'};return {ok:true};}};
const ui={showModal:(t,children)=>modal=E('section',{},children),hideModal:()=>modal=null};
root=new Function('E','view','rpc','ui',source)(E,view,rpc,ui).render();
function nodes(o){return o.children?[o,...o.children.flatMap(nodes)]:[]}
const click=t=>nodes(modal||root).find(n=>n.t==='button'&&!n.disabled&&n.children[0]===t).click();
const tick=()=>new Promise(r=>setImmediate(r));
(async()=>{
 await tick();
 assert(!JSON.stringify(root).includes('8900000000000000008'));
 const rendered=()=>JSON.stringify(root);
 assert(rendered().includes('64.0 KiB')&&rendered().includes('000000000000••••'));
 assert(!/蜂窝接口|当前套餐|卡片信息|00001234|运行内存|总容量|总存储|填写/.test(rendered()));
 console.log('PASS switched, storage, EID');
 click('显示隐藏信息');assert(rendered().includes('00001234'));assert(JSON.stringify(root).includes('8900000000000000008'));
 click('切换');click('取消');assert(!events.some(e=>e[0]==='enable'));
 click('切换');click('确认切换');await tick();
 assert.deepEqual(events.filter(e=>e[0]==='enable'),[['enable','980000000000000000F8']]);
 click('改昵称');nodes(modal).find(n=>n.t==='input').value='中文';click('写入昵称');await tick();
 assert.equal(events.find(e=>e[0]==='rename')[2],'E4B8ADE69687');
 assert.equal(nodes(root).filter(e=>e.children[0]==='删除').length,2);
 click('删除');click('取消');assert(!events.some(e=>e[0]==='delete'));
 click('删除');
 const field=nodes(modal).find(e=>e.t==='input'),submit=nodes(modal).find(e=>e.children[0]==='永久删除');
 field.value='9999';field.input();assert(submit.disabled);submit.click();assert(modal);
 field.value='0008';field.input();assert(!submit.disabled);submit.click();await tick();
 assert.deepEqual(events.filter(e=>e[0]==='delete'),[['delete','980000000000000000F8','00000000000000000000000000001234']]);
 console.log('PASS delete confirmation');
 console.log('PASS UI mock, mask, cancel, confirm, UTF-8');
})();
