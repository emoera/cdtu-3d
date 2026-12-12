/**
 * Read the public Y48 decoration DWG locally with @mlightcad/libredwg-web
 * 0.9.11. Report aggregate area only. See docs/yibin/training.md.
 */
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';

const [input, prefix] = process.argv.slice(2);
if (!input || !prefix) throw Error('Supply the DWG file and the directory containing node_modules');
const bytes = readFileSync(input);
assert.equal(createHash('sha256').update(bytes).digest('hex'),
  '99f7dbdd1835b3a82ea7d03ae13f96d1ff1a88caa51cf00e93bb0505ca660d64');
const pkg = '@mlightcad/libredwg-web';
const {Dwg_File_Type, LibreDwg} = await import(pathToFileURL(join(resolve(prefix),'node_modules',pkg,'dist','libredwg-web.js')));
const lib = await LibreDwg.create(join(resolve(prefix),'node_modules',pkg,'wasm')+'/');
const doc = lib.convert(lib.dwg_read_data(bytes,Dwg_File_Type.DWG));
// In this file the decoration hatches use a pre-existing drafting pattern.
// Material identity comes from the PDF legend, not the CAD pattern name.
// Traverse model space once. Do not re-add *Model_Space via the block list.
const fills = doc.entities.filter(e=>e.type==='HATCH' && !e.solidFill && e.patternName==='橡胶');
const areas = fills.flatMap(e=>e.boundaryPaths.map(p=>{
  const xy = p.edges.map(({type,start,end},i)=>{
    const next = p.edges[(i+1)%p.edges.length].start;
    assert(type===1 && Math.hypot(end.x-next.x,end.y-next.y)<.01);
    return [start.x,start.y];
  });
  assert.equal(xy.length,4);
  return Math.abs(xy.reduce((sum,[x,y],i)=>{
    const [a,b] = xy[(i+1)%xy.length];
    return sum+x*b-y*a;
  },0))/2e6;
}));
assert.deepEqual(fills.map(e=>e.boundaryPaths.length).sort((a,b)=>a-b),[1,1,12]);
const gross = areas.reduce((s,a)=>s+a,0);
assert.equal(gross.toFixed(2),'913.25');
console.log(JSON.stringify({zones:areas.length,hatch_m2:+gross.toFixed(3),
  notice_approx_m2:887,bill_m2:848.33,net_installed_m2:null},null,2));
