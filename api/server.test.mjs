import {test} from 'node:test';
import assert from 'node:assert/strict';
import {clockImage,createStation} from './server.mjs';
import {gallery} from './gallery.mjs';

test('Taipei evening demo has a distinct panel every 15 minutes through midnight',()=>{
  const all=gallery(true);
  const images=new Map([...all].filter(([id])=>id.startsWith('ui-')));
  assert.equal(images.size,33);
  assert.equal(new Set([...images.values()].map(b=>b.toString('base64'))).size,33);
  const start=Date.parse('2026-12-31T16:00:00+08:00');
  for(let i=0;i<33;i++){
    const expected='ui-'+new Date((16*60+i*15)*60000).toISOString().slice(11,16).replace(':','');
    assert.equal([...all.keys()][(32+i)%64],expected);
    assert.equal(images.get(expected).length,48000);
    for(const offset of [0,899999])
      assert.equal(clockImage(new Date(start+i*900000+offset)),expected);
  }
  assert.equal(clockImage(new Date(start-1)),'clock-1530');
  assert.equal(clockImage(new Date(start+8.5*3600000)),'clock-0030');
  assert.equal(clockImage(new Date(start+86400000)),'ui-1600');
});

test('clock timer returns to the current slot after manual navigation',async t=>{
  const server=createStation(true).listen(0,'127.0.0.1');
  await new Promise(resolve=>server.once('listening',resolve));
  t.after(()=>server.close());
  const base='http://127.0.0.1:'+server.address().port;
  const send=async(event,event_id)=>(await fetch(base+'/events',{method:'POST',
    body:JSON.stringify({device_id:'demo',event,event_id})})).headers.get('x-inkmate-image');
  const current=await send('timer','1');
  assert.equal(current,clockImage());
  assert.notEqual(await send('lever_down','2'),current);
  assert.equal(await send('timer','3'),clockImage());
});

test('dashboard, simulator, per-device rotation, retry, selection and voice',async t=>{
  const server=createStation().listen(0,'127.0.0.1');
  await new Promise(resolve=>server.once('listening',resolve));
  t.after(()=>server.close());
  const base='http://127.0.0.1:'+server.address().port;
  const status=async()=> (await fetch(base+'/status')).json();
  const post=(path,data)=>fetch(base+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
  const event=async(device_id,event,event_id)=>(await post('/events',{
    device_id,event,event_id,firmware_version:'0.2.0',wifi_rssi:-51
  })).headers.get('x-inkmate-image');
  const html=await (await fetch(base)).text();
  assert.match(html,/裝置監看/);
  new Function(html.match(/<script type="module">([\s\S]+?)<\/script>/)[1]);
  const {images}=await status();
  assert.equal(images.length,5);
  for(const image of images){
    const res=await fetch(base+'/image/'+image);
    assert.equal(res.headers.get('content-length'),'48000');
    const pixels=Buffer.from(await res.arrayBuffer());
    assert.ok(pixels.includes(0) && pixels.includes(255));
  }
  assert.equal((await fetch(base+'/image/nope')).status,404);
  assert.equal(await event('a','timer','1'),images[0]);
  assert.equal(await event('a','lever_up','2'),images.at(-1));
  assert.equal(await event('a','lever_up','2'),images.at(-1));
  assert.equal(await event('b','timer','1'),images[0]);
  assert.equal((await status()).history.length,3);
  assert.equal(await event('a','lever_down','3'),images[0]);
  assert.equal(await event('a','timer','4'),images[1]);
  assert.equal((await post('/selection',{device_id:'a',image:'missing'})).status,400);
  assert.equal((await post('/selection',{device_id:'a',image:images[3]})).status,204);
  assert.equal(await event('a','timer','4'),images[1]);
  assert.equal(await event('a','lever_press','5'),images[3]);
  assert.equal(await event('b','lever_press','5'),images[0]);
  assert.equal(await event('a','timer','6'),images[4]);
  const res=await fetch(base+'/voice',{method:'POST',body:Buffer.from([0,128,0,0]),
    headers:{'Content-Type':'application/octet-stream','X-Device-Id':'a','X-Event-Id':'mic-1'}});
  assert.equal(res.headers.get('x-inkmate-audio'),'mic-1');
  const a=(await status()).devices[0];
  assert.equal(a.voice.peak,32768);
  assert.equal(a.rssi,-51);
  assert.equal(a.version,'0.2.0');
  assert.equal(a.pending,undefined);
});
