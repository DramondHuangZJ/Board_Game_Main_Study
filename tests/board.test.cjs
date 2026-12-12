const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs');
const {JSDOM}=require('jsdom');const fixture=JSON.parse(fs.readFileSync('tests/fixtures.json','utf8'));
function mount(game,lang='en',readonly=false){const messages=[];const dom=new JSDOM(fs.readFileSync('game_component/index.html','utf8'),{runScripts:'dangerously',url:'http://localhost/component/app.interactive_board/index.html',beforeParse(w){w.ResizeObserver=class{observe(){}};w.postMessage=(v)=>messages.push(v);w.crypto.randomUUID=()=> 'test-event';}});const w=dom.window;w.dispatchEvent(new w.MessageEvent('message',{source:w,data:{type:'streamlit:render',args:{state:{...fixture[game].state,game:game==='dragon_castle'?'Chinese game':'Portuguese game'},language:lang,readonly,ivory:'assets/chinese_tile_texture.png',square:'assets/portuguese_tile_texture.png'}}}));return {w,doc:w.document,messages,dom}}
function clickText(doc,text){const b=[...doc.querySelectorAll('button')].find(x=>x.textContent===text);assert.ok(b,text);b.click()}
test('Chinese game click-selection emits the legal turn contract',()=>{const {doc,messages,dom}=mount('dragon_castle'),a=fixture.dragon_castle.action;
 if(a.kind!=='pair'){const s=doc.querySelector('select');s.value=a.kind;s.dispatchEvent(new dom.window.Event('change'))}
 const castle=()=>doc.querySelector('.layout .panel:first-child .grid').children;
 castle()[a.first].click();if(a.kind==='pair')castle()[a.second].click();
 for(const i of a.targets)doc.querySelector('.layout .panel:nth-child(2) .grid').children[i].click();
 clickText(doc,'Confirm turn');const out=messages.filter(x=>x.type==='streamlit:setComponentValue').at(-1);
 assert.ok(out);assert.equal(out.value.revision,0);assert.equal(out.value.action.kind,a.kind);assert.deepEqual(Array.from(out.value.action.targets),a.targets);dom.window.close();
});
test('Portuguese game click-selection emits source color and placement',()=>{const {doc,messages,dom}=mount('azul'),a=fixture.azul.action;
 const label=(a.source===5?'Center':'Factory '+(a.source+1))+' '+a.color;
 [...doc.querySelectorAll('button')].find(b=>b.getAttribute('aria-label')===label).click();
 if(a.row===-1)clickText(doc,'All to floor');else doc.querySelectorAll('.rowpick')[a.row].click();
 clickText(doc,'Confirm draft and placement');const out=messages.filter(x=>x.type==='streamlit:setComponentValue').at(-1);
 assert.ok(out);assert.equal(out.value.action.source,a.source);assert.equal(out.value.action.color,a.color);assert.equal(out.value.action.row,a.row);dom.window.close();
});
test('Chinese instructions and readonly review never emit a move',()=>{for(const g of ['dragon_castle','azul']){const {doc,messages,dom}=mount(g,'zh',true);assert.ok(doc.body.textContent.includes('已保存体验'));assert.ok([...doc.querySelectorAll('button')].every(b=>b.disabled));for(const b of doc.querySelectorAll('button'))b.click();assert.equal(messages.filter(x=>x.type==='streamlit:setComponentValue').length,0);dom.window.close()}});
test('Incomplete selections are explained rather than submitted',()=>{for(const g of ['dragon_castle','azul']){const {doc,messages,dom}=mount(g);clickText(doc,g==='azul'?'Confirm draft and placement':'Confirm turn');assert.ok(doc.getElementById('status').textContent);assert.equal(messages.filter(x=>x.type==='streamlit:setComponentValue').length,0);dom.window.close()}});
