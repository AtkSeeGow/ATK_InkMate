import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, copyFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

process.chdir(fileURLToPath(new URL('..', import.meta.url)));
const revision = 'b7275c245e490c8534782af95d8943ebc240c7c2';
const repo = '.build/vendor';
const dest = 'firmware/InkMate/src/waveshare';
if (!existsSync(repo)) {
  mkdirSync(repo, {recursive:true});
  execFileSync('git', ['init', repo]);
  execFileSync('git', ['-C',repo,'fetch','--depth=1',
    'https://github.com/waveshareteam/ESP32-S3-ePaper-3.97.git',revision]);
  execFileSync('git', ['-C',repo,'checkout','--detach',revision]);
}
if (execFileSync('git',['-C',repo,'rev-parse','HEAD']).toString().trim() !== revision)
  throw Error('Unexpected Waveshare revision');
mkdirSync(dest, {recursive:true});
for (const [dir, files] of Object.entries({
  '01_Audio_Test':['es8311.cpp','es8311.h','es8311_reg.h'],
  '02_E-Paper_Example':['Debug.h','DEV_Config.cpp','DEV_Config.h','EPD_3in97.cpp','EPD_3in97.h']
})) for (const f of files)
  copyFileSync(repo+'/examples/arduino/examples/'+dir+'/'+f, dest+'/'+f);
