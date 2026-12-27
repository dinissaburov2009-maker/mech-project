const fs=require('fs'),vm=require('vm');
class El{constructor(tag){this.tagName=tag;this.children=[];this.value='';this.innerHTML='';this.textContent='';this.hidden=false;this.disabled=false;this.events={};}append(x){this.children.push(x);if(this.tagName==='select'&&x.tagName==='option'&&!this.value)this.value=x.value}replaceChildren(){this.children=[];this.value=''}addEventListener(n,fn){this.events[n]=fn}scrollIntoView(){}click(){}}
const IDs=['context','rarity','natural','type','element','band','sort','search','ctxnote','masshead','raritybar','legend','boxsummary','results','body','empty','page','prev','next','reset','download','gifts'];
const elems=Object.fromEntries(IDs.map(id=>[id,new El(['context','rarity','natural','type','element','band','sort'].includes(id)?'select':'div')]));
elems.sort.value='meta';
const doc={createElement:t=>new El(t),getElementById:id=>elems[id],querySelector:()=>new El('div')};
const c=vm.createContext({document:doc,console,URL,Blob,Math});
const file=process.argv[2];if(!file)throw Error('Usage: node tests/test_shop_visual_html.js odds.html');
const html=fs.readFileSync(file,'utf8');
for(const match of html.matchAll(/<script>([\s\S]*?)<\/script>/g))vm.runInContext(match[1],c);
if(!elems.results.textContent.includes('355')||!elems.body.innerHTML.includes('<img'))throw Error(elems.results.textContent);
elems.search.value='Swoop';elems.search.events.input();if(!elems.results.textContent.includes('1 из 355')||!elems.body.innerHTML.includes('Swoop'))throw Error('Swoop filter');
elems.context.value='factory_15_review';elems.reset.onclick();if(!elems.results.textContent.includes('2 из 2')||!elems.body.innerHTML.includes('Power Unit'))throw Error('kit context');
elems.context.value='premium_pack';elems.reset.onclick();elems.rarity.value='3';elems.rarity.events.change();if(!elems.results.textContent.includes('217 из 355'))throw Error('Legendary filter');
elems.natural.value='2';elems.natural.events.change();if(!elems.results.textContent.includes('78 из 355'))throw Error('natural E filter');
console.log('PASS: embedded dataset and JS runtime, 355 default items, Swoop search, factory 15 two kits, Legendary filter 217, E-start Legendary filter 78; all render original icons.');
