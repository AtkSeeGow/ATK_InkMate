import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {mock} from '../firmware/mock.mjs';
import {gallery} from './gallery.mjs';

export function createStation() {
  return mock({gallery:gallery(),dashboard:readFileSync(new URL('index.html',import.meta.url))});
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const host = process.env.INKMATE_HOST || '127.0.0.1';
  const port = Number(process.env.INKMATE_PORT || 8080);
  createStation().listen(port,host,()=>console.log('InkMate http://'+host+':'+port));
}
