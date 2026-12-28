// Executes translated pure AS and stock-widget adapter using actual native
// field names, but no Android rendering or grant path.
const fs=require('fs'),vm=require('vm'),path=require('path'),assert=require('assert');
const root=path.resolve(__dirname,'..');
let code=fs.readFileSync(path.join(root,'scripts/LocalClanWarRewardPreview.as'),'utf8')
 .replace(/package\s*\{\s*public\s+class\s+\w+\s*\{/,'').replace(/\}\s*\}\s*$/,'')
 .replace(/\b(?:public|private) static const (\w+):\w+/g,'const $1')
 .replace(/\b(?:public|private) static function (\w+)\(([^)]*)\):\w+/g,(_,n,a)=>'function '+n+'('+a.replace(/:(?:\w+|\*)/g,'')+')')
 .replace(/\bvar (\w+):(?:\w+|\*)/g,'var $1').replace(/\b([\w.]+) is String\b/g,'(typeof $1=="string")')
 .replace(/catch\((\w+):Error\)/g,'catch($1)');
const api=vm.runInNewContext(code+'\n({make,show})');
let n=0;function eq(a,b){n++;assert.strictEqual(JSON.stringify(a),JSON.stringify(b))}function ok(a){n++;assert.ok(a)}
const tiers=['D','C','B','A','S','S+'];
for(let idx=0;idx<5;idx++)for(const p of [0,1,249,250,499,500,749,750,999,1000,1234,10000,18000000]){
 const v=api.make(p,tiers[idx],true,true),coins=Math.floor(p*.002);
 eq(v,{scope:'local-clan-war-v1',provenance:'local-preview',claimable:false,personal:p,defaultBox:900+idx,winBox:901+idx,defaultTier:tiers[idx],winTier:tiers[idx+1],defaultCoins:coins,winCoins:2*coins});
}
for(const p of [NaN,Infinity,-1,0.5,18000001,'500',null,undefined,{}])eq(api.make(p,'D',true,true),null);
for(const t of ['S+','Z','',null,undefined,900,{},'d'])eq(api.make(500,t,true,true),null);
eq(api.make(500,'D',false,true),null);eq(api.make(500,'D',true,false),null);
// Need floor first: 749 -> 1 coin lost / 2 if victory, not floor(2.996).
eq(api.make(749,'S',true,true).winCoins,2);
function mock(){return {visible:true,mouseEnabled:true,mouseChildren:true,txtRewardTitle1:{},txtRewardTitle2:{},txtClanCoins1:{},txtClanCoins2:{},
 mcBoxes1:{gotoAndStop(x){this.frame=x}},mcBoxes2:{gotoAndStop(x){this.frame=x}}}}
for(let i=0;i<5;i++){
 const w=mock();ok(api.show(w,1749,tiers[i],true,true));ok(w.visible);eq(w.mouseEnabled,false);eq(w.mouseChildren,false);
 eq([w.txtRewardTitle1.text,w.txtRewardTitle2.text],['LOCAL PREVIEW','IF WIN (LOCAL)']);
 eq([w.txtClanCoins1.text,w.txtClanCoins2.text],['3','6']);eq([w.mcBoxes1.frame,w.mcBoxes2.frame],['box'+(900+i),'box'+(901+i)]);
 ok(api.show(w,2000,tiers[i],true,true));eq([w.txtClanCoins1.text,w.txtClanCoins2.text],['4','8']);
 eq(api.show(w,2000,tiers[i],false,true),false);eq(w.visible,false);
}
let w=mock();w.mcBoxes2.gotoAndStop=()=>{throw Error('missing frame')};eq(api.show(w,500,'C',true,true),false);eq(w.visible,false);
w=mock();delete w.txtClanCoins2;eq(api.show(w,500,'S',true,true),false);eq(w.visible,false);
eq(api.show(null,500,'S',true,true),false);
// Exact native-source field mapping from the captured repo. Rank is server
// prizeTier, not locally derived from captured rank threshold numbers.
const nativeRoot=path.join(root,'extracted/bmmClientCC/scripts/net/battleMechsMulti');
const manager=fs.readFileSync(path.join(nativeRoot,'managers/clanWars/BMClanWarsManager.as'),'utf8');
const art=fs.readFileSync(path.join(nativeRoot,'screens/clan/BMClanWarRewards.as'),'utf8');
const battle=fs.readFileSync(path.join(nativeRoot,'screens/clan/BMScreenClanWarBattle.as'),'utf8');
const menu=fs.readFileSync(path.join(nativeRoot,'screens/clan/BMScreenClanMenu.as'),'utf8');
for(const k of ['txtRewardTitle1','txtRewardTitle2','txtClanCoins1','txtClanCoins2','mcBoxes1','mcBoxes2'])ok(art.includes('public var '+k+':'));
ok(manager.includes('private function get defaultPrizeClanCoins() : uint'));ok(manager.includes('this.myScore * this.clanWarsData.rewards.scoreToClanCoinsRatio'));
ok(manager.includes('this.defaultPrizeClanCoins * 2'));ok(manager.includes('_loc1_ = this._clanWarData.prizeTier'));
ok(battle.includes('this.mcReward.initialize(_loc1_,_loc2_,_loc3_,_loc4_)'));ok(battle.includes('this.mcReward.visible = false'));
ok(menu.includes('this.clanWarRewardCeremonyFinished'));ok(menu.includes('remoteM.socketM.clanWar_collectReward()'));
ok(!/remoteM\.|socketM\.|handleGotRewardData\(|\.flush\(|\.initialize\(/.test(code));
console.log('PASS',n,'War reward preview source/stock adapter checks; no grant/claim and no native rendering.');
