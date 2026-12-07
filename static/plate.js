// Architectural study of an Ionic capital, drawn in fine engraving strokes.
const ctx = document.querySelector("canvas").getContext("2d");
ctx.strokeStyle = "#655744";
function stroke(points, width = 1) {
  ctx.lineWidth = width;
  ctx.beginPath();
  points.forEach(([x,y], i) => i ? ctx.lineTo(x,y) : ctx.moveTo(x,y));
  ctx.stroke();
}
for (let k=0;k<15;k++) {
  const x=208+k*18;
  stroke([[x,430],[x-5,205],[x+2,199],[x+9,205],[x+7,430]],1.5);
  for(let h=1;h<5;h++) stroke([[x+h,428],[x+h-2,206]],.5);
}
for(let k=0;k<7;k++) stroke([[169+k*2,162+k*5],[512-k*2,162+k*5]],k%2?1:2);
for(let k=0;k<36;k++) stroke([[176+k*9,154],[181+k*9,142],[184+k*9,153]]);
for(let k=0;k<8;k++) stroke([[110+k,106+k*3],[565-k,106+k*3]],k%3?1:2);
for(const [x,sign] of [[165,1],[511,-1]]) {
  for(let h=0;h<7;h++){
    const points=[];
    for(let i=0;i<450;i++){const t=i/40, r=(53-h*.95)*(1-i/462);points.push([x+sign*Math.sin(t)*r,168-Math.cos(t)*r]);}
    stroke(points,h===0?2:0.7);
  }
}
stroke([[80,432],[596,432]],.6);
