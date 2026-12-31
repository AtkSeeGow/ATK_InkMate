import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {mock} from '../firmware/mock.mjs';
import {gallery} from './gallery.mjs';

const taipei = new Intl.DateTimeFormat('en-GB',{
  timeZone:'Asia/Taipei',hour:'2-digit',minute:'2-digit',hourCycle:'h23'
});
export function clockImage(date = new Date()) {
  const [hour,minute] = taipei.format(date).split(':');
  if (hour==='00' && Number(minute)<30) return 'ui-0000';
  if (Number(hour)<16) return 'clock-'+hour+(Number(minute)<30?'00':'30');
  return 'ui-'+hour+['00','15','30','45'][Math.floor(Number(minute)/15)];
}

export function createStation(clock = false) {
  const images = gallery(clock);
  if (clock && images.size !== 64) throw Error('Expected 33 evening and 31 daytime images');
  return mock({gallery:images,currentImage:clock ? clockImage : undefined,
    dashboard:readFileSync(new URL('index.html',import.meta.url))});
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const host = process.env.INKMATE_HOST || '127.0.0.1';
  const port = Number(process.env.INKMATE_PORT || 8080);
  createStation(process.env.INKMATE_CLOCK === '1').listen(port,host,()=>console.log('InkMate http://'+host+':'+port));
}
