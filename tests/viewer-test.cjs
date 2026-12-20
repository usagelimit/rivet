/* Run from the repo root after creating a Rivet trace:
 * node tests/viewer-test.cjs /path/to/trace.json
 * Tests viewer logic with DOM and Canvas doubles, not browser rendering.
 */
const fs=require('node:fs'),assert=require('node:assert/strict'),vm=require('node:vm');
class Element{
 constructor(){this.children=[];this.handlers={};this.width=1000;this.height=750;this.textContent=''}
 addEventListener(k,v){this.handlers[k]=v}
 append(v){this.children.push(v)}
 replaceChildren(){this.children=[]}
 getContext(){return new Proxy({},{get(o,k){return o[k]??(()=>{})}})}
}
const els=Object.fromEntries(['field','source','play','step','scrub','stamp','status','telemetry','events'].map(x=>[x,new Element()]));
const ctx=vm.createContext({document:{getElementById:id=>els[id],createElement:()=>new Element()},cancelAnimationFrame(){},requestAnimationFrame(){return 1}});
const html=fs.readFileSync('viewer/index.html','utf8');
const code=html.split('<script>')[1].split('</script>')[0];
vm.runInContext(code,ctx);
assert.match(els.status.textContent||html,/Open the trace/);
const fixture=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
ctx.fixture=fixture;
vm.runInContext('loadTrace(fixture)',ctx);
assert.match(els.status.textContent,new RegExp(fixture.summary.scenario));
assert.equal(els.scrub.max,fixture.frames.length-1);
assert.equal(els.stamp.textContent,'0.00 s');
els.step.onclick();
assert.equal(els.scrub.value,'1');
assert.ok(els.events.children.length>0);
els.events.children.at(-1).onclick();
assert.match(els.telemetry.textContent,/BLUE \d.*ORANGE \d/);
els.scrub.value='0';
els.scrub.oninput();
assert.equal(els.stamp.textContent,'0.00 s');
els.play.onclick();assert.equal(els.play.textContent,'Pause');els.play.onclick();assert.equal(els.play.textContent,'Play');
ctx.broken=structuredClone(fixture);ctx.broken.frames[1].cars[0].yaw=Infinity;
assert.throws(()=>vm.runInContext('loadTrace(broken)',ctx),/invalid frame/);
assert.throws(()=>vm.runInContext('loadTrace({})',ctx),/not a Rivet trace/);
console.log('PASS: viewer loads real exported trace, seeks, restricts input and toggles playback');
