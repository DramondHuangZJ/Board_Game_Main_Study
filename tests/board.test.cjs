const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs');
const {JSDOM}=require('jsdom');const fixture=JSON.parse(fs.readFileSync('tests/fixtures.json','utf8'));
function mount(game,lang='en',readonly=false,options={}){
 const messages=[],resizeCallbacks=[];let args,viewportHeight=600;
 const dom=new JSDOM(fs.readFileSync('game_component/index.html','utf8'),{runScripts:'dangerously',url:'http://localhost/component/app.interactive_board/index.html',beforeParse(w){
  w.ResizeObserver=class{constructor(cb){resizeCallbacks.push(cb)}observe(){}};
  w.HTMLElement.prototype.getBoundingClientRect=()=>({height:820});
  w.postMessage=v=>{messages.push(v);if(options.echoHeight&&v.type==='streamlit:setFrameHeight'){viewportHeight=v.height;if(messages.filter(x=>x.type==='streamlit:setFrameHeight').length<8&&args)receive()}};
  w.crypto.randomUUID=()=> 'test-event';
 }});
 const w=dom.window;
 Object.defineProperty(w.document.documentElement,'scrollHeight',{get:()=>viewportHeight});
 args={state:{...fixture[game].state,game:game==='dragon_castle'?'Chinese game':'Portuguese game'},render_id:1,language:lang,readonly,ivory:'assets/chinese_tile_texture.png',square:'assets/portuguese_tile_texture.png'};
 function receive(patch={}){args={...args,...patch};w.dispatchEvent(new w.MessageEvent('message',{source:w,data:{type:'streamlit:render',args}}))}
 receive();return {w,doc:w.document,messages,dom,receive,resizeCallbacks};
}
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

test('Height feedback and repeated render messages preserve clickable nodes',()=>{
 const {doc,messages,dom,receive,resizeCallbacks}=mount('azul','en',false,{echoHeight:true});
 const first=doc.querySelector('.factory button');
 receive();receive();for(let i=0;i<10;i++)resizeCallbacks.forEach(cb=>cb());
 assert.equal(doc.querySelector('.factory button'),first,'identical parent renders must not rebuild controls');
 const heights=messages.filter(x=>x.type==='streamlit:setFrameHeight');
 assert.equal(heights.length,1,'height echo must settle instead of growing with the iframe viewport');assert.equal(heights[0].height,832);
 first.click();assert.ok(doc.querySelector('.factory button.sel'));assert.match(doc.getElementById('status').textContent,/Step 2/);dom.window.close();
});
test('Whole pattern line supports pointer and keyboard selection with visible feedback',()=>{
 const {doc,dom}=mount('azul','zh');doc.querySelector('.factory button').click();
 doc.querySelectorAll('.line')[2].click();assert.ok(doc.querySelectorAll('.line')[2].classList.contains('sel'));
 assert.match(doc.getElementById('status').textContent,/图案行 3/);
 doc.querySelectorAll('.line')[1].dispatchEvent(new dom.window.KeyboardEvent('keydown',{key:'Enter',bubbles:true}));
 assert.equal(doc.querySelectorAll('.line')[1].getAttribute('aria-pressed'),'true');
 clickText(doc,'清除选择');assert.equal(doc.querySelectorAll('.sel').length,0);assert.match(doc.getElementById('status').textContent,/第1步/);dom.window.close();
});
test('A new server render unlocks a rejected move even if revision is unchanged',()=>{
 const {doc,messages,dom,receive}=mount('azul');doc.querySelector('.factory button').click();doc.querySelectorAll('.line')[0].click();
 clickText(doc,'Confirm draft and placement');assert.ok(messages.find(x=>x.type==='streamlit:setComponentValue'));assert.ok([...doc.querySelectorAll('button')].every(b=>b.disabled));
 receive({render_id:2});assert.ok(!doc.querySelector('.factory button').disabled);assert.ok(doc.querySelector('.line.sel'));
 receive({render_id:3,state:{...fixture.azul.state,game:'Portuguese game',revision:1}});assert.equal(doc.querySelectorAll('.sel').length,0);dom.window.close();
});
test('Readonly pattern-line surfaces do not select or send actions',()=>{
 const {doc,messages,dom}=mount('azul','en',true);const line=doc.querySelector('.line');line.click();line.dispatchEvent(new dom.window.KeyboardEvent('keydown',{key:' ',bubbles:true}));
 assert.equal(doc.querySelectorAll('.sel').length,0);assert.equal(line.getAttribute('aria-disabled'),'true');assert.equal(line.tabIndex,-1);assert.ok(!messages.some(x=>x.type==='streamlit:setComponentValue'));dom.window.close();
});
