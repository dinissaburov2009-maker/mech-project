"""Render the complete current loot CDF review as self-contained Russian HTML.
Run from repository root after scripts/loot_balance_model.py and loot_economy_audit_v7.py.
Uses only authorised local exact item group sprites, no external assets or tracking.
"""
from pathlib import Path
import base64,csv,io,json,sys,math
from PIL import Image
sys.path.insert(0,str(Path('scripts').resolve()))
from offline_catalog import catalog
from loot_balance_model import build_model,factory_probability_tables,CONFIG
rows=catalog()[0];by={r['itemID']:r for r in rows};m,f,p,fac=build_model(rows)
summary=json.load(open('data/loot_balance_summary_review.json'))
audit=json.load(open('data/loot_economy_audit_v7.json'))
index={}
for root in ('out/game/items/player','out/game/items/kits_perks','out/game/items/parts','sorted/ui','sorted/items','data/item_images'):
 for path in Path(root).rglob('*.png'):index.setdefault(path.stem,path)
icons=[];seen={};items={}
def icon(item):
 grp=item['_grp'];path=index.get(grp)
 if not path:raise FileNotFoundError(grp)
 if grp not in seen:
  im=Image.open(path).convert('RGBA')
  box=im.getbbox()
  if box:im=im.crop(box)
  im.thumbnail((88,88),Image.Resampling.LANCZOS)
  dst=io.BytesIO();im.save(dst,'WEBP',quality=84,method=4)
  seen[grp]=len(icons);icons.append('data:image/webp;base64,'+base64.b64encode(dst.getvalue()).decode())
 return seen[grp]
for i,x in m.items():
 r=by[i]
 items[i]=[x['name'],x['category'],x['natural'],x['end'],x['tier'],round(x['score']*100,1),x['strength_band'],icon(r),x['weight'],r['damageType'],x['name'] in __import__('loot_balance_model').META_END]
for i in [*fac[15],11711]:
 r=by[i];items[i]=[r['fullName'],'kit',r['specialStatus'],3,r['specialStatus'],None,'—',icon(r),r['weight'],0,False]
data={}
for r in csv.DictReader(open('data/loot_item_chances_review.csv',encoding='utf-8-sig')):
 data.setdefault(r['box_context'],[]).append([int(r['item_id']),float(r['chance_per_card_pct']),float(r['chance_at_least_once_per_box_pct'])])
data['factory_15_review']=[[i,p*100,p*100] for i,p in factory_probability_tables(rows)[15].items()]
labels={
 'premium_pack':('Магазин','Premium Pack · 5 карточек · 335 T'),
 'premium_box':('Магазин','Premium Box · 1 карточка · 75 T'),
 'timed_free':('Магазин','Бесплатный ящик'),
 'timed_fortune':('Магазин','Бесплатный Fortune Box'),
 'daily_login_free_box':('Вход и уровни','Ежедневный Silver Box'),
 'daily_login_premium_box':('Вход и уровни','Ежедневный Premium Box'),
 'level_epic_card':('Вход и уровни','Эпическая карта за уровень'),
 'level_premium_card':('Вход и уровни','Premium за уровень'),
 'campaign_mix':('Кампания','Кампания · MIX'),
 'campaign_fortune':('Кампания','Кампания · Fortune'),
 'campaign_first_boss_random_card':('Кампания','Первый босс · случайная карта'),
 'legacy_unclaimed_mix':('Кампания','Старый неоткрытый MIX'),
 'chapter_premium_pack':('Кампания','Награда главы · Premium Pack'),
 'chapter_premium_box_vandal':('Кампания','Награда главы · шанс Vandal Rage'),
 'chapter6_legendary':('Кампания','Глава 6 · 1 Legendary'),
 'chapter7_legendary':('Кампания','Глава 7 · 2 Legendary'),
}
audit_factory=json.load(open('data/factory_audit.json'))
for k in data:
 if k.startswith('arena_daily_mix_'):
  n=k.split('_')[3];labels[k]=('Арена','Арена · MIX · '+n+' карты')
 elif k.startswith('arena_season_rank_'):
  n=k.split('_')[3];labels[k]=('Арена','Награда сезона · ранг '+n)
 elif k.startswith('factory_'):
  n=int(k.split('_')[1]); q=audit_factory['recipes'][str(n)]
  ru={1:'Обычные',2:'Шанс Rare',3:'Быстро',4:'Дёшево',5:'Корпус / ноги, Common',6:'Оружие, Common',7:'Модули / особые, Common',8:'Супербыстро',9:'Гарант. Rare',10:'Шанс Epic',11:'Корпус / ноги, Rare',12:'Оружие, Rare',13:'Модули / особые, Rare',14:'Очень дёшево',15:'Power Units',16:'Гарант. Epic',17:'Корпус / ноги, Epic',18:'Оружие, Epic',19:'Модули / особые, Epic',20:'Шанс Legendary'}[n]
  labels[k]=('Фабрика','Ур. '+str(n)+' · '+ru+' · '+format(q['price_gold'],',').replace(',',' ')+' G')
# The source summary contains per-card rarity mass and chance at least one.
meta={}
for k in data:
 if k=='factory_15_review':meta[k]=[1,[.8,.2,0,0],0,0]
 else:
  z=summary['contexts'][k]
  meta[k]=[z['mean_cards'],[z['mass_by_rarity'][t] for t in ('Common','Rare','Epic','Legendary')],z['chance_any_legendary_per_box'],z['chance_any_premium_per_box']]
assert set(labels)==set(data) and len(data)==47 and len(items)==469
payload=json.dumps({'items':items,'icons':icons,'data':data,'labels':labels,'meta':meta},ensure_ascii=False,separators=(',',':')).replace('</','<\/')
html=r'''<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Mech Project · Шансы выпадения</title>
<style>
:root{color-scheme:dark;--bg:#0b1120;--panel:#131e30;--panel2:#17263a;--line:#293952;--fg:#e9f1fb;--muted:#9cacc1;--cyan:#60cbff;--gold:#ffbf58;--common:#adbac9;--rare:#70b9fa;--epic:#cb91ff;--legendary:#ffc66c;--mythical:#ff717c;--divine:#f3f5ff}
*{box-sizing:border-box} body{margin:0;background:radial-gradient(ellipse at 70% 0%,#1d334a 0%,var(--bg) 42%);color:var(--fg);font-family:system-ui,-apple-system,Segoe UI,sans-serif;font-size:15px;line-height:1.45}main{max-width:1220px;margin:auto;padding:28px 20px 50px}
.eyebrow{letter-spacing:.13em;text-transform:uppercase;font-size:11px;font-weight:800;color:var(--cyan);margin:0 0 7px} h1{font-size:clamp(28px,5vw,46px);margin:0;line-height:1.1;letter-spacing:-.04em} .intro{color:var(--muted);max-width:730px;margin:12px 0 18px;font-size:14px}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:0 0 20px} .stat{background:#121f32;border:1px solid var(--line);border-radius:14px;padding:13px 15px;min-width:0}.stat strong{font-size:25px;line-height:1.15;display:block;color:var(--cyan);font-weight:850} .stat:nth-child(2) strong,.stat:nth-child(3) strong{color:var(--gold)}.stat span{font-size:12px;color:var(--muted);display:block;margin-top:3px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:17px;padding:16px;margin-bottom:12px}.context{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr);gap:16px;align-items:center}.control{min-width:0}.control label{display:block;color:var(--muted);font-size:11px;text-transform:uppercase;font-weight:750;margin:0 0 6px;letter-spacing:.05em}select,input,button{font:inherit;color:var(--fg);width:100%;border:1px solid #3b506b;border-radius:10px;background:#0e1929;padding:11px 12px;min-height:44px}button{width:auto;cursor:pointer;background:#20354e;color:var(--cyan);border-color:#3a5977;font-weight:700} button:hover,button:focus{border-color:var(--cyan)}input:focus,select:focus{outline:2px solid #50bffc;outline-offset:1px}
.mini{color:var(--muted);font-size:12px}.bar{height:13px;display:flex;overflow:hidden;border-radius:7px;background:#22304a;margin:5px 0 9px}.bar i{display:block;min-width:0}.bc0{background:var(--common)}.bc1{background:var(--rare)}.bc2{background:var(--epic)}.bc3{background:var(--legendary)}.legend{font-size:11px;display:flex;gap:8px;flex-wrap:wrap}.legend b{font-weight:750}.leg0{color:var(--common)}.leg1{color:var(--rare)}.leg2{color:var(--epic)}.leg3{color:var(--legendary)}.leg4{color:var(--mythical)}.leg10{color:var(--divine)}
.controls{display:grid;grid-template-columns:2fr repeat(3,1fr);gap:10px}.secondary{display:grid;grid-template-columns:1fr 1fr 1fr auto;gap:10px;margin-top:10px;align-items:end}.toolbar{display:flex;gap:8px;justify-content:space-between;align-items:center;margin:15px 3px 7px;flex-wrap:wrap}.results{font-size:13px;color:var(--muted)}.reset{font-size:12px;min-height:36px;padding:7px 12px}
.wrap{overflow:auto;background:var(--panel);border:1px solid var(--line);border-radius:16px}table{border-collapse:collapse;width:100%;font-size:13px;text-align:left}thead{background:#1b2b40;color:#bacce0;position:sticky;top:0;z-index:2}th{font-size:11px;letter-spacing:.02em;text-transform:uppercase;padding:12px 9px;white-space:nowrap}td{padding:10px 9px;border-top:1px solid #233249;vertical-align:middle}tbody tr:nth-child(even){background:#152238}tbody tr:hover{background:#1c3147}.item{display:flex;gap:10px;align-items:center;min-width:180px}.icon{width:63px;height:63px;border:1px solid #36465c;background:linear-gradient(145deg,#293950,#121a27);border-radius:10px;display:grid;place-items:center;flex:none}.icon img{width:55px;height:55px;object-fit:contain;filter:drop-shadow(0 3px 2px #03080d88)}.item-name{font-weight:780;font-size:14px;color:#f0f5ff;overflow-wrap:anywhere;line-height:1.25}.item-type{font-size:11px;color:var(--muted);margin:3px 0 0}.badge{display:inline-flex;font-size:11px;font-weight:780;border-radius:5px;padding:3px 7px;background:#253349;white-space:nowrap}.badge.leg3{background:#483923;border:1px solid #76562b}.badge.leg2{background:#382649;border:1px solid #5f3e7d}.badge.leg1{background:#213b57;border:1px solid #355a81}.rarity{font-weight:700;white-space:nowrap}.score{font-weight:800;font-variant-numeric:tabular-nums}.score.S{color:var(--gold)}.score.A{color:#c6a9ff}.score.B{color:var(--cyan)}.score.C,.score.D{color:#a6b0bd}.percent{font-weight:790;color:#a6dcff;font-variant-numeric:tabular-nums;white-space:nowrap}.boxpercent{font-weight:800;color:#f7d189;font-variant-numeric:tabular-nums;white-space:nowrap}.box-count{font-variant-numeric:tabular-nums;color:#afbdd0}.note{font-size:12px;color:var(--muted);margin:10px 2px 0}.empty{padding:30px;text-align:center;color:var(--muted)}.pagination{display:flex;align-items:center;justify-content:center;gap:12px;margin:14px 0 20px}.pagination button{font-size:13px;min-height:40px}.pagination button:disabled{opacity:.45;cursor:default}.guarantees{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:12px}.gift{display:flex;gap:9px;align-items:center;background:var(--panel2);border:1px solid var(--line);border-radius:10px;padding:9px}.gift img{width:40px;height:40px;object-fit:contain}.gift b{font-size:12px}.gift span{display:block;font-size:11px;color:var(--muted)}details{border-top:1px solid var(--line);padding:11px 0;font-size:13px;color:var(--muted)}summary{cursor:pointer;color:var(--fg);font-weight:700}a{color:var(--cyan)}footer{font-size:12px;color:var(--muted);padding:12px 3px} .smallhint{display:block;color:var(--muted);font-size:11px}
@media(max-width:700px){main{padding:18px 10px 35px}.stats{gap:6px}.stat{padding:10px 8px}.stat strong{font-size:22px}.stat span{font-size:10px}.card{padding:12px}.context{grid-template-columns:1fr;gap:9px}.controls{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}.secondary{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}.secondary button{width:100%}table{display:block}thead{display:none}tbody{display:block}tbody tr{display:grid;grid-template-columns:repeat(3,1fr);padding:10px 9px 10px;gap:7px 6px;border-top:1px solid var(--line)}td{border:0;padding:0;min-width:0}td:nth-child(1){grid-column:1 / -1}.item{min-width:0}.icon{width:51px;height:51px}.icon img{width:46px;height:46px}.item-name{font-size:15px}td:not(:first-child)::before{content:attr(data-label);display:block;color:var(--muted);font-size:10px;line-height:1.1;margin-bottom:4px}td:nth-child(2){grid-column:1}td:nth-child(3){grid-column:2}td:nth-child(4){grid-column:3}td:nth-child(5){grid-column:1}td:nth-child(6){grid-column:2}td:nth-child(7){grid-column:3}.guarantees{grid-template-columns:1fr}.item-type{font-size:11px}.wrap{overflow:visible}.intro{font-size:13px}.score{font-size:13px}.percent,.boxpercent{font-size:14px}.badge{font-size:11px}.toolbar{font-size:12px}.note{font-size:11px}}
</style></head>
<body><main><p class="eyebrow">Dot 52 · Mech Project · Shop v7 · strict</p><h1>Шансы выпадения<br><span style="color:var(--cyan)">каждого предмета</span></h1>
<p class="intro">Данные нашей игры с иконками оригинальных предметов. Шансы рассчитаны по стартовой редкости, характеристикам и ценности в мете. Каждый чистый Legendary выпадает реже любого Legendary с Epic-старта в том же источнике. Это приближённая модель, а не скрытая официальная таблица сервера.</p>
<div class="stats"><div class="stat"><strong>466</strong><span>вариантов снаряжения</span></div><div class="stat"><strong>15%</strong><span>Legendary / карта Premium</span></div><div class="stat"><strong>×1,50</strong><span>чаще E-start Legendary в среднем</span></div></div>
<section class="card context"><div class="control"><label for="context">Выбери ящик или источник</label><select id="context" aria-label="Источник"></select><p class="mini" id="ctxnote"></p></div><div><div class="mini" id="masshead"></div><div class="bar" id="raritybar"></div><div class="legend" id="legend"></div><p class="mini" id="boxsummary"></p></div></section>
<section class="card"><div class="controls"><div class="control"><label for="search">Поиск предмета</label><input id="search" placeholder="Например, Swoop" autocomplete="off"></div><div class="control"><label for="rarity">Выпавшая редкость</label><select id="rarity"></select></div><div class="control"><label for="natural">Стартовая редкость</label><select id="natural"></select></div><div class="control"><label for="type">Тип предмета</label><select id="type"></select></div></div><div class="secondary"><div class="control"><label for="element">Элемент</label><select id="element"></select></div><div class="control"><label for="band">Ценность в мете</label><select id="band"></select></div><div class="control"><label for="sort">Сортировка</label><select id="sort"><option value="meta">Мета: сильные выше</option><option value="rarest">Самые редкие выше</option><option value="commonest">Частые выше</option><option value="name">По алфавиту</option></select></div><button id="reset">Сбросить</button></div></section>
<div class="toolbar"><div class="results" id="results"></div><button class="reset" id="download">Скачать текущий список CSV</button></div>
<div class="wrap"><table><thead><tr><th>Предмет</th><th>Путь редкости</th><th>Выпадает</th><th>Мета / 100</th><th>На 1 карту</th><th>На весь ящик</th><th>Ящиков в среднем</th></tr></thead><tbody id="body"></tbody></table><div class="empty" id="empty" hidden>Ничего не найдено. Измени фильтры или выбери другой ящик.</div></div>
<div class="pagination"><button id="prev">← Назад</button><span class="results" id="page"></span><button id="next">Далее →</button></div>
<p class="note"><b>На 1 карту</b> — шанс данной редкости конкретного предмета за одну карточку. <b>На весь ящик</b> — вероятность получить его хотя бы раз (Premium Pack содержит 5 карт). <b>Ящиков в среднем</b> — математическое ожидание до первого выпадения, а не гарантия. У всех предметов внутри одной редкости шанс разный. Оценки S/A/B/C/D показывают нашу расчётную полезность, а не официальные ранги предметов.</p>
<section class="card" style="margin-top:20px"><h2 style="margin:0;font-size:19px">Гарантированные призы отдельно</h2><p class="mini">Не являются случайным лутом обычных ящиков.</p><div class="guarantees" id="gifts"></div></section>
<section class="card"><details open><summary>Как оценивалась мета</summary><p>Характеристики оригинала, вес, расход энергии и тепла, урон и разрушение сопротивлений, дальность, количество применений, отбрасывание и мобильность, восстановление ресурсов, совместимость предметов в сборке, максимальная редкость, цена и усилия прокачки. Дополнительные ориентиры — современные сборки игроков. Мета не зависит от того, сколько ты уже потратил.</p></details><details><summary>Откуда взяты общие шансы</summary><p><a href="https://www.reddit.com/r/SuperMechs/comments/1ibc0x2/" target="_blank" rel="noopener">202 Premium Pack, 1010 карточек</a> · <a href="https://www.reddit.com/r/SuperMechs/comments/1jyqcda/" target="_blank" rel="noopener">557 запусков MIX в кампании</a> · <a href="https://community.supermechs.com/topic/12343-best-items-of-every-category/" target="_blank" rel="noopener">Мета и лучшие предметы по категориям, 2026</a>. Точная вероятность конкретного предмета на сервере неизвестна.</p></details><details><summary>Почему не все 274 семейства в обычном луте?</summary><p>Четыре предмета Mythical-only (Sabretooth, Rusty Cyber Armor, Fractured Cyber Armor, Hollow Cyber Armor) не имеют Common–Legendary стадии. Их параметры сохранены, но в обычные ящики они не добавлены. Power Unit — отдельный рецепт фабрики и специальные награды.</p></details></section>
<footer>Mech Project · Локальная модель v7 strict · 47 источников с учётом Power Unit · Оффлайн-таблица, не подключается к игре.</footer>
</main><script>const D=__PAYLOAD__;</script>
<script>
const $=s=>document.getElementById(s),R={0:"Common",1:"Rare",2:"Epic",3:"Legendary",4:"Mythical",10:"Divine"},T={torso:"Корпус",leg:"Ноги",sideWeapon:"Боковое оружие",topWeapon:"Верхнее оружие",drone:"Дрон",module:"Модуль",utility:"Особое",kit:"Power Unit"},EL={0:"Без элемента",1:"Физический",2:"Тепловой",3:"Энергетический"};
function fmt(n){if(n===0)return "0%";return n.toLocaleString("ru-RU",{minimumFractionDigits:n<.1?4:2,maximumFractionDigits:n<.001?6:n<.1?4:n<1?3:2})+"%";}
function opt(el,items){el.replaceChildren();items.forEach(a=>{let o=document.createElement("option");o.value=a[0];o.textContent=a[1];el.append(o)})}
const groups={};Object.keys(D.labels).forEach(k=>{let [g,t]=D.labels[k];(groups[g]||(groups[g]=[])).push([k,t])});
for(const [g,arr] of Object.entries(groups)){let el=document.createElement("optgroup");el.label=g;arr.sort((a,b)=>{if(g==="Фабрика")return Number(a[0].split("_")[1])-Number(b[0].split("_")[1]);return 0});for(const [k,t] of arr){let o=document.createElement("option");o.value=k;o.textContent=t;el.append(o)}$("context").append(el)}
$("context").value="premium_pack";
opt($("rarity"),[["all","Все"],...Object.entries(R).slice(0,4)]);
opt($("natural"),[["all","Все"],...Object.entries(R).slice(0,4)]);
opt($("type"),[["all","Все"],...Object.entries(T)]);
opt($("element"),[["all","Все"],...Object.entries(EL)]);
opt($("band"),[["all","Все"],["S","S · высшая"],["A","A · высокая"],["B","B · хорошая"],["C","C · нишевая"],["D","D · низкая"]]);
let page=0,limit=35,filtered=[];
const esc=s=>String(s).replace(/[&<>"']/g,x=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[x]));
function rarity(t){return '<span class="leg'+t+'">'+R[t]+'</span>'}
function row(x){
 let [id,p,b]=x, a=D.items[id], [name,type,nat,end,tier,s,band,img,w,el,anchor]=a;
 let expected=b>0?Math.round(100/b).toLocaleString("ru-RU"):"—";
 return '<tr><td><div class="item"><div class="icon"><img loading="lazy" src="'+D.icons[img]+'" alt=""></div><div><div class="item-name">'+esc(name)+'</div><div class="item-type">'+T[type]+' · '+EL[el]+' · '+w+' кг</div></div></div></td><td data-label="Путь">'+rarity(nat)+(nat!==end?' → '+rarity(end):'')+'</td><td data-label="Выпадает"><span class="badge leg'+tier+'">'+R[tier]+'</span></td><td data-label="Мета"><span class="score '+band+'">'+band+(s!==null?' · '+s.toLocaleString("ru-RU"):'')+'</span></td><td data-label="За карту" class="percent">'+fmt(p)+'</td><td data-label="За ящик" class="boxpercent">'+fmt(b)+'</td><td data-label="В среднем" class="box-count">'+expected+'</td></tr>'
}
function update(reset=true){if(reset)page=0;let k=$("context").value, a=D.data[k], c=D.meta[k]; 
 $("ctxnote").textContent=k==="campaign_first_boss_random_card"?"Одна случайная карточка плюс отдельный гарантированный Epic Power Unit.":k==="factory_15_review"?"Только Common/Rare Power Units.":c[0]===2.5?"2 или 3 карточки с одинаковой вероятностью.":"Карточек в открытии: "+c[0].toLocaleString("ru-RU");
 $("masshead").textContent="Вероятности редкостей на одну карточку";
 $("raritybar").innerHTML=c[1].map((v,i)=>'<i class="bc'+i+'" style="width:'+100*v+'%" title="'+R[i]+': '+fmt(100*v)+'"></i>').join("");
 $("legend").innerHTML=c[1].map((v,i)=>v>0?'<b class="leg'+i+'">'+R[i]+' '+fmt(100*v)+'</b>':"").join("");
 $("boxsummary").textContent=c[2]>0?"Хотя бы 1 Legendary за открытие: "+fmt(100*c[2])+" · настоящий Premium: "+fmt(100*c[3]):"В этом источнике Legendary не выпадает.";
 let q=$("search").value.trim().toLowerCase().replace(/\s+/g,""),v=$("rarity").value,n=$("natural").value,t=$("type").value,e=$("element").value,band=$("band").value;
 filtered=a.filter(r=>{let x=D.items[r[0]];return(!q||x[0].toLowerCase().replace(/\s+/g,"").includes(q)||String(r[0]).includes(q))&&(v==="all"||x[4]===+v)&&(n==="all"||x[2]===+n)&&(t==="all"||x[1]===t)&&(e==="all"||x[9]===+e)&&(band==="all"||x[6]===band)});
 let sort=$("sort").value;
 filtered.sort((a,b)=>{if(sort==="rarest")return a[2]-b[2];if(sort==="commonest")return b[2]-a[2];if(sort==="name")return D.items[a[0]][0].localeCompare(D.items[b[0]][0]);return (D.items[b[0]][5]||0)-(D.items[a[0]][5]||0)||a[2]-b[2]});
 let pages=Math.max(1,Math.ceil(filtered.length/limit));page=Math.min(page,pages-1);
 $("results").textContent="Найдено "+filtered.length+" из "+a.length+" вариантов";
 $("body").innerHTML=filtered.slice(page*limit,(page+1)*limit).map(row).join("");
 $("empty").hidden=filtered.length>0;
 $("page").textContent="Страница "+(page+1)+" из "+pages;
 $("prev").disabled=page===0;$("next").disabled=page>=pages-1;
}
for(const id of ["context","rarity","natural","type","element","band","sort"])$(id).addEventListener("change",()=>update());
$("search").addEventListener("input",()=>update());
$("reset").onclick=()=>{for(const id of ["rarity","natural","type","element","band"])$(id).value="all";$("search").value="";$("sort").value="meta";update()};
$("prev").onclick=()=>{if(page>0){page--;update(false);document.querySelector(".toolbar").scrollIntoView({block:"start"})}};
$("next").onclick=()=>{if((page+1)*limit<filtered.length){page++;update(false);document.querySelector(".toolbar").scrollIntoView({block:"start"})}};
$("download").onclick=()=>{const lines=[["Предмет","Тип","Стартовая редкость","Выпавшая редкость","Мета","На карту %","На ящик %"].join(";")];for(const [id,p,b] of filtered){let x=D.items[id];lines.push([x[0],T[x[1]],R[x[2]],R[x[4]],x[5]||"",p,b].join(";"))}let url=URL.createObjectURL(new Blob(["\ufeff"+lines.join("\n")],{type:"text/csv;charset=utf-8"}));let a=document.createElement("a");a.href=url;a.download="Mech-odds-"+$("context").value+".csv";a.click();URL.revokeObjectURL(url)};
$("gifts").innerHTML=[[11841,"Уровень 200"],[13301,"Уровень 250"],[11711,"Первый босс"]].map(([i,s])=>'<div class="gift"><img src="'+D.icons[D.items[i][7]]+'" alt=""><div><b>'+esc(D.items[i][0])+'</b><span>'+s+' · '+R[D.items[i][4]]+'</span></div></div>').join("");
update();
</script></body></html>'''
dest=Path(sys.argv[1]) if len(sys.argv)>1 else Path('data/Mech_Project_odds_v7.html')
dest.parent.mkdir(parents=True,exist_ok=True)
dest.write_text(html.replace('__PAYLOAD__',payload),encoding='utf-8')
print(dest,'bytes',dest.stat().st_size,'icons',len(icons),'variants',len(items),'contexts',len(data))
