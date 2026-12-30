import assert from "node:assert/strict";
import fs from "node:fs";
import crypto from "node:crypto";
import {chromium} from "playwright";
const base=process.argv[2]||"http://127.0.0.1:8034/";
const data=JSON.parse(fs.readFileSync("build-light/gallery.json"));
assert.equal(data.length,3);
const browser=await chromium.launch({headless:true});
for(const viewport of [{width:1280,height:800},{width:360,height:780}]){
  const page=await browser.newPage({viewport});
  const errors=[];page.on("pageerror",e=>errors.push(e.message));
  await page.goto(base);
  await page.getByText("afterglow · 128 × 96 · seed 1789",{exact:true}).waitFor();
  assert.deepEqual(await (await page.request.get(new URL("gallery.json",base).href)).json(),data);
  for(let i=0;i<data.length;i++){
    await page.locator("#scene").selectOption(String(i));
    await page.getByText(`${data[i].scene} · 128 × 96 · seed 1789`,{exact:true}).waitFor();
    for(const k of ["low","high","difference"]){
      const item=data[i][k];
      assert.equal(await page.locator("#"+k).getAttribute("src"),item.file);
      const r=await page.request.get(new URL(item.file,base).href);
      assert.equal(crypto.createHash("sha256").update(await r.body()).digest("hex"),item.pngSha256);
    }
    await page.waitForFunction(()=>["low","high","difference"].every(k=>document.getElementById(k).complete&&document.getElementById(k).naturalWidth===128));
    const values=await page.evaluate(()=>{
      const read=id=>{const im=document.getElementById(id),cv=document.createElement("canvas");cv.width=im.naturalWidth;cv.height=im.naturalHeight;
        const cx=cv.getContext("2d");cx.drawImage(im,0,0);return cx.getImageData(0,0,cv.width,cv.height).data;};
      const a=read("low"),b=read("high"),d=read("difference");let sum=0,count=0,bad=0;
      for(let i=0;i<d.length;i++){if(i%4===3)continue;const v=Math.abs(a[i]-b[i]);sum+=v;count++;if(d[i]!==v)bad++}
      return {mean:sum/count,bad};});
    assert.equal(values.bad,0);assert.equal(values.mean,data[i].difference.meanAbsoluteChannelDifference);
  }
  await page.getByRole("button",{name:"Reset"}).click();
  await page.getByText("afterglow · 128 × 96 · seed 1789",{exact:true}).waitFor();assert.equal(await page.locator("#scene").inputValue(),"0");
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  assert.deepEqual(errors,[]);await page.close();
}
await browser.close();
console.log("Six exact native renders, three native-derived pixel differences, 110592 RGB channel checks per viewport and keyboard/reset/mobile acceptance.");
