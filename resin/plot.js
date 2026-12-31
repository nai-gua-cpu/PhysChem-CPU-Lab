function drawLabPlot(lines,axes,nonlinear=false,heat=null){
 const sum=a=>a.reduce((x,y)=>x+y,0),avg=a=>sum(a)/a.length,F=x=>Number(x.toPrecision(6))
 const canvas=document.createElement('canvas');canvas.width=2144;canvas.height=1494
 const c=canvas.getContext('2d')
 c.scale(2,2);c.fillStyle='white';c.fillRect(0,0,1072,747)
 const left=140,top=40,w=876,h=614,bottom=top+h
 const allX=heat?heat.x:lines.flatMap(l=>l.x),allY=heat?heat.y:lines.flatMap(l=>[...l.y,...l.x.map(l.fn)])
 const span=Math.max(...allX)-Math.min(...allX),x0=Math.min(...allX)-span*.08,dx=span*1.16
 const range=Math.max(...allY)-Math.min(...allY),y0=Math.min(...allY)-range*.1,dy=(range||1)*(lines.length===1&&lines[0].b<0?1.34:1.78)
 const X=x=>left+w*(x-x0)/dx,Y=y=>bottom-h*(y-y0)/dy
 function label(s,x,y,align='center',width=1000,size=24){
  c.fillStyle='#161616';c.textAlign=align;c.textBaseline='middle'
  c.font=size+'px "Times New Roman",serif';c.fillText(s,x,y,width)
 }
 c.strokeStyle='black';c.lineWidth=1.4;c.strokeRect(left,top,w,h)
 for(let i=0;i<=5;i++){
  label(+(x0+dx*i/5).toPrecision(5),left+w*i/5,680,'center',158)
  label(+(y0+dy*i/5).toPrecision(5),127,bottom-h*i/5,'right',76)
 }
 label(axes[0],578,730)
 c.save();c.translate(28,347);c.rotate(-Math.PI/2)
 label(axes[1],0,0);c.restore()
 const rows=[['Parameter'],['Model'],['n'],[nonlinear?'qₑ (mg/g)':'Pearson r'],['R²']]
 if(heat){
  c.fillStyle='#1d384f'
  heat.x.forEach((v,j)=>c.fillRect(X(v)-2,Y(heat.y[j])-2,4,4))
 }
 lines.forEach(({a,b,r,fn,x,y,eqText,segment,low:from,high:to},i)=>{
  c.fillStyle=i?'#386d61':'#1d384f'
  if(!heat)x.forEach((v,j)=>{c.beginPath();if(i)c.arc(X(v),Y(y[j]),6.5,0,7);else c.rect(X(v)-6.5,Y(y[j])-6.5,13,13);c.fill()})
  c.strokeStyle=!heat&&i?'#395da0':'#ed3900';c.lineWidth=2;c.beginPath()
  let low=from??Math.min(...x),high=to??Math.max(...x)
  for(let j=0;j<=300;j++){let v=low+(high-low)*j/300;c.lineTo(X(v),Y(fn(v)))}c.stroke()
  let eq=nonlinear?F(a*b)+'x/(1 + '+F(b)+'x)':F(b)+'x '+(a<0?'− ':'+ ')+F(Math.abs(a))
  let mx=avg(x),my=avg(y)
  const corr=sum(x.map((v,j)=>(v-mx)*(y[j]-my)))/Math.sqrt(sum(x.map(v=>(v-mx)**2))*sum(y.map(v=>(v-my)**2)))
  if(heat&&i<2){
   c.save();c.setLineDash([6,5]);c.beginPath();c.moveTo(X(high),Y(fn(high)));c.lineTo(X(high),Y(lines[i+1].fn(high)));c.stroke();c.restore()
  }
  const values=[segment|| (lines.length===1?'Value':(i?'●  C2':'■  C1')),'y = '+(eqText||eq),x.length,nonlinear?F(a):eqText?'—':corr.toFixed(7),r.toFixed(7)]
  rows.forEach((row,j)=>row.push(values[j]))
 })
 const widths=heat?[115,222,222,222]:lines.length===1?[115,320]:[115,310,310]
 const start=991-sum(widths)
 c.strokeStyle='#555';c.lineWidth=.85
 rows.forEach((row,j)=>{
  let pos=start
  row.forEach((v,k)=>{
   c.strokeRect(pos,58+32.3*j,widths[k],32.3)
   label(v,pos+6,75+32.3*j,'left',widths[k]-12)
   pos+=widths[k]
  })
 })
 return canvas
}
