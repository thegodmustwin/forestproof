import {chromium} from 'playwright-core';
import assert from 'node:assert/strict';

// Use the native ANGLE backend on Windows. Keep SwiftShader for headless CI
// and explicit reproduction of the software path.
export function launchAtlasBrowser(){
  const renderer=process.env.FORESTPROOF_ATLAS_RENDERER||(process.platform==='win32'?'d3d11':'swiftshader');
  assert.ok(['d3d11','swiftshader'].includes(renderer),'Unknown Atlas renderer');
  const args=['--use-gl=angle','--use-angle='+renderer];
  if(renderer==='swiftshader')args.push('--enable-unsafe-swiftshader');
  console.log('Atlas requested renderer',renderer);
  return chromium.launch({
    executablePath:process.env.FORESTPROOF_CHROME_EXECUTABLE||undefined,
    headless:true,timeout:60000,args,
  });
}
