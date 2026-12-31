import { readFileSync } from 'node:fs';
import { inflateSync } from 'node:zlib';

// Project artwork is non-interlaced, 8-bit grayscale PNG. Reject other layouts.
function panelBytes(png) {
  if (png.subarray(0,8).toString('hex') !== '89504e470d0a1a0a' ||
      png.subarray(16,29).toString('hex') !== '000001e0000003200800000000')
    throw Error('Expected 480x800 8-bit grayscale PNG');
  const parts = [];
  for (let p=8; p+12<=png.length;) {
    const n = png.readUInt32BE(p);
    if (png.toString('ascii',p+4,p+8)==='IDAT') parts.push(png.subarray(p+8,p+8+n));
    p+=n+12;
  }
  const raw = inflateSync(Buffer.concat(parts),{maxOutputLength:481*800});
  if (raw.length!==481*800) throw Error('Incomplete PNG');
  const data = Buffer.alloc(48000);
  const row = new Uint8Array(480);
  for (let y=0; y<800; y++) {
    const filter = raw[y*481];
    if (filter>4) throw Error('Invalid PNG filter');
    let diagonal = 0;
    for (let x=0; x<480; x++) {
      const left = row[x-1] ?? 0, top = row[x];
      const p = left+top-diagonal;
      const a = Math.abs(p-left), b = Math.abs(p-top), c = Math.abs(p-diagonal);
      const paeth = a<=b && a<=c ? left : b<=c ? top : diagonal;
      const predictor = [0,left,top,(left+top)>>1,paeth][filter];
      diagonal = top;
      row[x] = raw[y*481+x+1]+predictor;
      // Rotate clockwise into 800x480, MSB first.
      const i = x*800+799-y;
      if (row[x]>=128) data[i>>3] |= 128>>(i%8);
    }
  }
  return data;
}

function loadGallery(folder) {
  const root = new URL('../artwork/'+folder+'/',import.meta.url);
  const {images} = JSON.parse(readFileSync(new URL('playlist.json',root)));
  const result = new Map();
  for (const {file} of images) {
    if (!/^[a-zA-Z0-9_-]{1,48}\.png$/.test(file)) throw Error('Bad filename');
    result.set(file.slice(0,-4),panelBytes(readFileSync(new URL(file,root))));
  }
  if (!result.size) throw Error('Empty playlist');
  return result;
}

export function gallery(clock = false) {
  if (!clock) return loadGallery('rotation');
  const evening = loadGallery('evening');
  const daytime = [...loadGallery('clock')].filter(([id])=>{
    const time = id.slice(-4);
    return time > '0000' && time < '1600';
  });
  return new Map([...daytime,...evening].sort(([a],[b])=>a.slice(-4).localeCompare(b.slice(-4))));
}
