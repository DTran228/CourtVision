// COU-2: execute actual ReviewScreen source with minimal simulated hooks, no native runtime.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const ts = require('../../mobile/node_modules/typescript');
const source = fs.readFileSync('mobile/screens/ReviewScreen.tsx','utf8');
let states=[], index=0, effects=[], deps=[], ei=0, pending=[];
const hooks = {
 useState(initial) { const i=index++; if (!(i in states)) states[i]=initial; return [states[i],value=>states[i]=typeof value==='function'?value(states[i]):value]; },
 useEffect(fn,d) {const i=ei++; if(!deps[i]||d.some((v,j)=>v!==deps[i][j])) {deps[i]=d;effects.push(fn);} }
};
const jsx=(type,props)=>({type,props});
const player={replaceAsync:()=>Promise.resolve(),addListener:()=>({remove(){}}),currentTime:0};
const summary={makes:0,candidates:1,unknown:1};
const initial={id:'fixture',revision:0,automatic:{events:[],summary,timebase:{duration_seconds:2}},review:{events:[{id:'event',contact_seconds:.5,outcome:'unknown'}],complete:false}};
let resolveSave, sent;
const api={auth:()=>({}),base:()=> 'http://fixture',request:async(c,p,init)=>{
 if(init?.method==='PATCH') {sent=JSON.parse(init.body); return new Promise(resolve=>resolveSave=resolve);}
 return initial;
}};
const modules={'react':hooks,'react/jsx-runtime':{jsx,jsxs:jsx},'react-native':{ActivityIndicator:'ActivityIndicator',Button:'Button',ScrollView:'ScrollView',StyleSheet:{create:v=>v},Switch:'Switch',Text:'Text',TextInput:'TextInput',View:'View'},'expo-video':{useVideoPlayer:()=>player,VideoView:'VideoView'},'../api':api};
const mod={exports:{}};
vm.runInNewContext(ts.transpileModule(source,{compilerOptions:{jsx:ts.JsxEmit.ReactJSX,module:ts.ModuleKind.CommonJS}}).outputText,{require:n=>modules[n],module:mod,exports:mod.exports,console});
function render(){index=0;ei=0;const tree=mod.exports.default({connection:{url:'http://fixture',token:''},id:'fixture',onBack(){}}); const run=effects;effects=[];run.forEach(f=>f());return tree;}
function flatten(v){if(Array.isArray(v)) return v.flatMap(flatten); if(!v||typeof v!=='object') return [];return [v,...flatten(v.props?.children)];}
function button(tree,title){const b=flatten(tree).find(v=>v.type==='Button'&&v.props.title===title);assert(b,'button '+title+' exists');return b;}
(async()=>{
 render();await new Promise(setImmediate);
 let tree=render();button(tree,'made').props.onPress();tree=render();
 const saving=button(tree,'Save review (revision 0)').props.onPress();tree=render();
 assert.equal(button(tree,'Save review (revision 0)').props.disabled,true);
 assert.notEqual(button(tree,'missed').props.disabled,true);
 button(tree,'missed').props.onPress();tree=render();assert.equal(states[1][0].outcome,'missed');
 resolveSave({...initial,revision:1,review:{events:sent.events,complete:sent.complete}});await saving;tree=render();
 assert.equal(sent.events[0].outcome,'made');assert.equal(states[1][0].outcome,'made');assert.equal(states[6],false);
 console.log(JSON.stringify({status:'reproduced',sent_outcome:sent.events[0].outcome,edit_while_save_pending:'missed',outcome_after_response:states[1][0].outcome,dirty_after_response:states[6],scope:'actual transpiled ReviewScreen source, simulated React hooks and API; no native phone test'},null,2));
})().catch(e=>{console.error(e);process.exitCode=1;});
