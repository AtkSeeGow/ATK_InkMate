import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mock} from './mock.mjs';

test('timer, two directions, press, retries and media',async t=>{
  const server = mock().listen(0,'127.0.0.1');
  await new Promise(resolve=>server.once('listening',resolve));
  t.after(()=>server.close());
  const base = 'http://127.0.0.1:'+server.address().port;
  const post = (event,event_id)=>fetch(base+'/events',{method:'POST',
    body:JSON.stringify({device_id:'test',event,event_id})});
  const image = async (e,id)=>(await post(e,id)).headers.get('x-inkmate-image');
  assert.equal(await image('timer','1'),'up');
  assert.equal(await image('lever_down','2'),'down');
  assert.equal(await image('timer','3'),'down');
  assert.equal(await image('lever_up','4'),'up');
  assert.equal((await post('lever_press','press')).headers.get('x-inkmate-audio'),null);
  for (const id of ['5','5','6'])
    assert.equal((await post('lever_short',id)).headers.get('x-inkmate-audio'),id);
  assert.equal((await post('invalid','7')).status,400);
  const get = async path=>Buffer.from(await (await fetch(base+path)).arrayBuffer());
  const up = await get('/image/up'), down = await get('/image/down');
  assert.equal(up.length,48000);
  assert.equal(down.length,48000);
  assert.ok(!up.equals(down));
  assert.equal((await get('/audio/5')).length,12000);
});

test('voice length, PCM peak, retry and invalid requests',async t=>{
  const server = mock().listen(0,'127.0.0.1');
  await new Promise(resolve=>server.once('listening',resolve));
  t.after(()=>server.close());
  const url = 'http://127.0.0.1:'+server.address().port+'/voice';
  const post = (body,id='mic-1',type='application/octet-stream')=>fetch(url,{
    method:'POST',body,headers:{'X-Device-Id':'test','X-Event-Id':id,'Content-Type':type}});
  const clip = Buffer.alloc(720000);
  clip.writeInt16LE(-12345,clip.length-2);
  const res = await post(clip);
  assert.equal(res.status,200);
  assert.equal(res.headers.get('x-pcm-peak'),'12345');
  assert.equal(res.headers.get('x-inkmate-audio'),'mic-1');
  assert.equal((await post(Buffer.alloc(2))).headers.get('x-pcm-peak'),'12345');
  assert.equal((await post(Buffer.alloc(2),'mic-2')).headers.get('x-pcm-peak'),'0');
  assert.equal((await post(Buffer.alloc(0))).status,400);
  assert.equal((await post(Buffer.alloc(3))).status,400);
  assert.equal((await post(Buffer.alloc(720002))).status,413);
  assert.equal((await post(Buffer.alloc(2),'')).status,400);
  assert.equal((await post(Buffer.alloc(2),'mic-3','text/plain')).status,415);
});
