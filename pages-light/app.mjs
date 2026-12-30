const by=id=>document.getElementById(id);
let entries=[];
function show(i){
  const row=entries[i];if(!row)return;
  by("scene").value=String(i);
  for(const k of ["low","high","difference"])by(k).src=row[k].file;
  by("status").textContent=`${row.scene} · ${row.width} × ${row.height} · seed ${row.low.seed}`;
  by("metric").textContent=`Mean absolute display-channel difference: ${row.difference.meanAbsoluteChannelDifference.toFixed(3)} / 255`;
  by("source").href=`https://github.com/Aneesh495/vesper/blob/main/${row.low.source}`;
  by("receipt").textContent=JSON.stringify(row,null,2);
}
try{
  const r=await fetch("gallery.json");if(!r.ok)throw new Error("Missing native receipts");
  entries=await r.json();if(!Array.isArray(entries)||!entries.length)throw Error("No native receipts");
  by("scene").replaceChildren(...entries.map((row,i)=>{const o=document.createElement("option");o.value=String(i);o.textContent=row.scene;return o;}));
  by("scene").addEventListener("change",e=>show(Number(e.target.value)));
  by("reset").addEventListener("click",()=>show(0));show(0);
}catch(e){
  by("status").textContent="Native render receipts unavailable. Reload to retry.";
  by("scene").disabled=by("reset").disabled=true;
  throw e;
}
