import {createServer} from 'node:http';
import {pathToFileURL} from 'node:url';

const tone = Buffer.alloc(12000);
for (let i=0; i<6000; i++) {
  const envelope = Math.min(1,i/240,(5999-i)/240);
  tone.writeInt16LE(Math.round(3500*envelope*Math.sin(2*Math.PI*600*i/24000)),2*i);
}
function card(direction) {
  const data = Buffer.alloc(48000,255);
  for (let y=0; y<480; y++) {
    const row = direction === 'down' ? 479-y : y;
    for (let x=0; x<800; x++) {
      const w = Math.abs(x-400);
      if (row >= 80 && row <= 240 && w <= row-80 || row > 240 && row < 400 && w < 48)
        data[y*100+(x>>3)] &= ~(128>>(x%8));
    }
  }
  return data;
}
const cards = {up:card('up'),down:card('down')};
const validId = s=>typeof s === 'string' && /^[a-zA-Z0-9_-]{1,48}$/.test(s);
const maxClipBytes = 24000*2*15;
export function mock({gallery, dashboard, currentImage} = {}) {
  const events = new Map();
  const screens = new Map();
  const devices = new Map();
  const history = [];
  const images = gallery ?? new Map(Object.entries(cards));
  const names = [...images.keys()];
  function remember(key,headers,d,e,id,details={}) {
    events.set(key,headers);
    if (events.size > 1024) events.delete(events.keys().next().value);
    if (!dashboard) return;
    const at = Date.now();
    const device = devices.get(d) ?? {device:d};
    if (details.version) device.version = details.version;
    if (details.rssi !== undefined) device.rssi = details.rssi;
    if (e === 'voice') device.voice = {at,...details};
    Object.assign(device,{at,image:screens.get(d) ?? names[0],event:e});
    devices.delete(d);
    devices.set(d,device);
    if (devices.size > 64) {
      const oldest = devices.keys().next().value;
      devices.delete(oldest);
      screens.delete(oldest);
    }
    history.unshift({at,device:d,event:e,id,...details,image:headers['X-InkMate-Image'],audio:headers['X-InkMate-Audio']});
    if (history.length > 100) history.pop();
  }
  return createServer(async (req,res)=>{
    res.setHeader('Cache-Control','no-store');
    res.setHeader('X-Content-Type-Options','nosniff');
    function send(status,body=Buffer.alloc(0),headers={}) {
      res.writeHead(status,{'Content-Length':body.length,...headers});
      res.end(body);
    }
    const path = req.url;
    if (req.method === 'GET') {
      if (dashboard && path === '/') return send(200,dashboard,{'Content-Type':'text/html; charset=utf-8'});
      if (dashboard && path === '/status') return send(200,Buffer.from(JSON.stringify({
        devices:[...devices.values()].reverse(),history,images:names,currentImage:currentImage?.()
      })),{'Content-Type':'application/json'});
      if (path.startsWith('/image/') && images.has(path.slice(7)))
        return send(200,images.get(path.slice(7)),{'Content-Type':'application/octet-stream'});
      if (/^\/audio\/[a-zA-Z0-9_-]{1,48}$/.test(path)) return send(200,tone);
    }
    if (req.method !== 'POST') return send(404);
    try {
      if (path === '/voice') {
        const d = req.headers['x-device-id'], id = req.headers['x-event-id'];
        if (![d,id].every(validId)) return send(400);
        if (req.headers['content-type'] !== 'application/octet-stream') return send(415);
        const length = Number(req.headers['content-length']);
        if (length > maxClipBytes) return send(413);
        if (!length || length%2) return send(400);
        const chunks = [];
        for await (const chunk of req) chunks.push(chunk);
        const pcm = Buffer.concat(chunks);
        if (pcm.length !== length) return send(400);
        const key = 'voice:'+d+':'+id;
        if (!events.has(key)) {
          let peak = 0;
          for (let i=0; i<length; i+=2)
            peak = Math.max(peak,Math.abs(pcm.readInt16LE(i)));
          console.log(d,'voice',id,Math.round(length/48)+'ms','peak',peak);
          remember(key,{'X-InkMate-Audio':id,'X-PCM-Peak':String(peak)},d,'voice',id,
            {peak,ms:Math.round(length/48),bytes:length});
        }
        return send(200,undefined,events.get(key));
      }
      if (path !== '/events' && !(dashboard && path === '/selection')) return send(404);
      let text = '';
      for await (const chunk of req) {
        text += chunk;
        if (text.length > 2048) return send(413);
      }
      const {device_id:d,event:e,event_id:id,firmware_version,wifi_rssi,image} = JSON.parse(text);
      if (path === '/selection') {
        if (req.headers['content-type'] !== 'application/json') return send(415);
        if (!devices.has(d) || !images.has(image)) return send(400);
        devices.get(d).pending = image;
        return send(204);
      }
      if (![d,id].every(validId) ||
          !['timer','lever_up','lever_down','lever_press','lever_short'].includes(e)) return send(400);
      const key = d+':'+id;
      if (!events.has(key)) {
        console.log(d,e,id);
        const device = devices.get(d);
        if (device?.pending) {
          screens.set(d,device.pending);
          delete device.pending;
        } else if (currentImage && e === 'timer') {
          screens.set(d,currentImage());
        } else if (gallery) {
          const current = screens.get(d) ?? currentImage?.();
          const step = e === 'lever_up' ? -1 : e === 'lever_down' || (e === 'timer' && current) ? 1 : 0;
          screens.set(d,names[(names.indexOf(current ?? names[0])+step+names.length)%names.length]);
        } else if (e === 'lever_up' || e === 'lever_down') screens.set(d,e.slice(6));
        const headers = {'X-InkMate-Image':screens.get(d) ?? names[0]};
        if (e === 'lever_short') headers['X-InkMate-Audio'] = id;
        remember(key,headers,d,e,id,{
          version: typeof firmware_version === 'string' ? firmware_version.slice(0,32) : undefined,
          rssi: Number.isInteger(wifi_rssi) ? wifi_rssi : undefined
        });
      }
      send(200,undefined,events.get(key));
    } catch { send(400); }
  });
}
if (import.meta.url === pathToFileURL(process.argv[1]).href)
  mock().listen(8080,'0.0.0.0',()=>console.log('InkMate test API on port 8080'));
