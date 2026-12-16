/* Numerical experiments for the four school mathematics lessons.
 * Pure calculation functions are also exercised by the Node regression tests.
 */
(function(){
"use strict";
const f=(x,a,b,c)=>a*x*x+b*x+c;
function quadratic(a,b,c,lo=-5,hi=5){
    if(a===0) throw Error('二次项系数不能为零');
    const axis=-b/(2*a), candidates=[lo,hi,...[Math.floor(axis),Math.ceil(axis)].filter(x=>x>=lo&&x<=hi)];
    const values=candidates.map(x=>[x,f(x,a,b,c)]);
    const best=(a>0?Math.min:Math.max)(...values.map(v=>v[1]));
    return {axis,vertex:f(axis,a,b,c),best,points:[...new Set(values.filter(v=>v[1]===best).map(v=>v[0]))].sort((a,b)=>a-b)};
}
function triangle(a,b,c){
    const sq=(p,q)=>(p[0]-q[0])**2+(p[1]-q[1])**2;
    const signed=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
    const d=[sq(a,b),sq(b,c),sq(c,a)],sorted=d.slice().sort((a,b)=>a-b);
    return {d,signed,area:Math.abs(signed)/2,kind:signed===0?'退化（共线或重合）':sorted[0]+sorted[1]===sorted[2]?'直角三角形':sorted[0]+sorted[1]>sorted[2]?'锐角三角形':'钝角三角形'};
}
function bisect(c,steps){
    const f=x=>x*x*x+x-c;
    let l=0,r=3;
    const rows=[];
    for(let k=0;k<steps;k++){
        let m=l+(r-l)/2,y=f(m);
        if(y===0){l=r=m;}
        else if(y<0)l=m;
        else r=m;
        rows.push({m,y,l,r});
        if(l===r)break;
    }
    return {l,r,rows};
}
function projection(p,a,b){
    const v=b.map((x,i)=>x-a[i]),w=p.map((x,i)=>x-a[i]),den=v.reduce((s,x)=>s+x*x,0);
    const t=den?w.reduce((s,x,i)=>s+x*v[i],0)/den:0;
    const at=t=>a.map((x,i)=>x+t*v[i]);
    const foot=at(t),nearest=at(Math.max(0,Math.min(1,t)));
    const dist=q=>Math.hypot(...p.map((x,i)=>x-q[i]));
    return {t,foot,nearest,line:dist(foot),segment:dist(nearest)};
}
if(typeof module!=='undefined'&&module.exports){module.exports={quadratic,triangle,bisect,projection};return;}
const root=document.querySelector('[data-demo]');
if(!root||!['1.5.2.1','1.5.2.2','2.5.1.1','2.5.1.2'].includes(root.dataset.demo))return;
const h=(tag,text,cls)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e};
const ns='http://www.w3.org/2000/svg';
function svg(tag,attrs){const e=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);return e;}
function panel(title,desc){
    root.replaceChildren();root.className='demo math-lab';
    const controls=h('div',undefined,'controls'),visual=h('div'),out=h('p','','result');
    out.setAttribute('aria-live','polite');
    root.append(h('h3',title),h('p',desc,'demo-help'),controls,visual,out);
    return {controls,visual,out};
}
function range(p,name,value,min,max,step=1){
    const label=h('label',name+' '),input=h('input'),num=h('output',String(value));
    input.type='range';input.min=min;input.max=max;input.step=step;input.value=value;
    input.setAttribute('aria-label',name);label.append(input,num);p.controls.append(label);
    input.addEventListener('input',()=>num.value=input.value);
    return input;
}
function update(inputs,draw){inputs.forEach(x=>x.addEventListener('input',draw));draw();}
const fmt=x=>Number(x.toFixed(4)).toString();
function plot(p,rangeX,rangeY,draw,equalScale=false){
    const W=440,H=260,pad=28;
    if(equalScale){
        const sx=rangeX[1]-rangeX[0],sy=rangeY[1]-rangeY[0],scale=Math.min((W-2*pad)/sx,(H-2*pad)/sy);
        const cx=(rangeX[0]+rangeX[1])/2,cy=(rangeY[0]+rangeY[1])/2;
        rangeX=[cx-(W-2*pad)/(2*scale),cx+(W-2*pad)/(2*scale)];
        rangeY=[cy-(H-2*pad)/(2*scale),cy+(H-2*pad)/(2*scale)];
    }
    const s=svg('svg',{viewBox:'0 0 '+W+' '+H,role:'img','aria-label':'坐标系中的计算结果'});
    const X=x=>pad+(W-2*pad)*(x-rangeX[0])/(rangeX[1]-rangeX[0]);
    const Y=y=>H-pad-(H-2*pad)*(y-rangeY[0])/(rangeY[1]-rangeY[0]);
    function line(a,b,attrs={}){s.append(svg('line',{x1:X(a[0]),y1:Y(a[1]),x2:X(b[0]),y2:Y(b[1]),stroke:'var(--muted)','stroke-width':1.4,...attrs}));}
    function dot(a,label){s.append(svg('circle',{cx:X(a[0]),cy:Y(a[1]),r:4.5,fill:'var(--accent)'}));if(label){let t=svg('text',{x:X(a[0])+7,y:Y(a[1])-7,fill:'var(--ink)','font-size':12});t.textContent=label;s.append(t)}}
    function poly(points,attrs={}){s.append(svg('polyline',{points:points.map(a=>X(a[0])+','+Y(a[1])).join(' '),fill:'none',stroke:'var(--accent)','stroke-width':2.6,...attrs}));}
    for(let i=0;i<=8;i++){let x=rangeX[0]+(rangeX[1]-rangeX[0])*i/8,y=rangeY[0]+(rangeY[1]-rangeY[0])*i/8;line([x,rangeY[0]],[x,rangeY[1]],{stroke:'var(--line)'});line([rangeX[0],y],[rangeX[1],y],{stroke:'var(--line)'});}
    if(rangeY[0]<=0&&rangeY[1]>=0)line([rangeX[0],0],[rangeX[1],0]);
    if(rangeX[0]<=0&&rangeX[1]>=0)line([0,rangeY[0]],[0,rangeY[1]]);
    draw({s,X,Y,line,dot,poly});
    p.visual.replaceChildren(s);
}
if(root.dataset.demo==='1.5.2.1'){
    const p=panel('试一试：整数区间里的二次函数','改变系数，先猜对称轴在哪，再比较区间 [−5,5] 内的整数极值。二次项为正时找最小值，为负时找最大值。');
    const a=range(p,'二次项 a',1,-3,3),b=range(p,'一次项 b',-7,-12,12),c=range(p,'常数项 c',13,-15,15);
    update([a,b,c],()=>{
        const A=+a.value,B=+b.value,C=+c.value;
        if(!A){p.visual.replaceChildren();p.out.textContent='a=0 时函数退化为一次或常函数；请改变 a。';return;}
        const q=quadratic(A,B,C),pts=Array.from({length:161},(_,i)=>{let x=-5+i/16;return [x,f(x,A,B,C)]});
        const ys=pts.map(x=>x[1]),lo=Math.min(...ys,0),hi=Math.max(...ys,0),margin=Math.max(2,(hi-lo)*.12);
        plot(p,[-5.7,5.7],[lo-margin,hi+margin],({line,dot,poly})=>{poly(pts);if(q.axis>=-5&&q.axis<=5)line([q.axis,lo-margin],[q.axis,hi+margin],{'stroke-dasharray':'5 5'});q.points.forEach(x=>dot([x,q.best],'('+x+','+fmt(q.best)+')'));});
        p.out.textContent='对称轴 x='+fmt(q.axis)+'；实数顶点值 '+fmt(q.vertex)+'；区间内整数'+(A>0?'最小':'最大')+'值 '+fmt(q.best)+'，取得于 x='+q.points.join('、')+'。';
    });
}
if(root.dataset.demo==='1.5.2.2'){
    const p=panel('试一试：移动三角形的第三个顶点','固定 A=(0,0)、B=(4,0)，改变 C 的坐标。观察三边平方、面积和角度类型如何变化。');
    const x=range(p,'C 的横坐标',0,-4,6),y=range(p,'C 的纵坐标',3,-5,5);
    update([x,y],()=>{
        const A=[0,0],B=[4,0],C=[+x.value,+y.value],t=triangle(A,B,C);
        plot(p,[-5,7],[-6,6],({dot,poly,line})=>{poly([A,B,C,A]);line(C,[C[0],0],{'stroke-dasharray':'5 5'});dot(A,'A');dot(B,'B');dot(C,'C('+C.join(',')+')');},true);
        p.out.textContent='AB²、BC²、CA² = '+t.d.join('、')+'；面积 '+t.area+'；'+t.kind+'。有向双倍面积为 '+t.signed+'。';
    });
}
if(root.dataset.demo==='2.5.1.1'){
    const p=panel('试一试：二分每一步保留哪一半','在 [0,3] 内求 x³+x−c=0。调整 c 和迭代次数，查看每一步的中点、符号及剩余区间。');
    const c=range(p,'常数 c',5,2,12),steps=range(p,'迭代次数',4,1,12);
    update([c,steps],()=>{
        const C=+c.value,q=bisect(C,+steps.value),pts=Array.from({length:121},(_,i)=>{let x=i/40;return [x,x*x*x+x-C]});
        plot(p,[0,3],[-14,32],({s,X,Y,line,poly,dot})=>{s.append(svg('rect',{x:X(q.l),y:Y(32),width:Math.max(1,X(q.r)-X(q.l)),height:Y(-14)-Y(32),fill:'var(--accent)',opacity:.12}));poly(pts);dot([q.l,0]);dot([q.r,0]);});
        const table=h('table'),head=h('tr');['轮次','中点','函数值','保留区间'].forEach(t=>head.append(h('th',t)));table.append(head);
        q.rows.forEach((z,i)=>{const tr=h('tr');[i+1,fmt(z.m),fmt(z.y),'['+fmt(z.l)+', '+fmt(z.r)+']'].forEach(t=>tr.append(h('td',t)));table.append(tr);});
        const wrap=h('div',undefined,'table-scroll');wrap.append(table);p.visual.append(wrap);
        p.out.textContent='当前包围区间宽度 '+fmt(q.r-q.l)+'；中点近似根 '+fmt((q.l+q.r)/2)+'。';
    });
}
if(root.dataset.demo==='2.5.1.2'){
    const p=panel('试一试：垂足与线段最近点','固定线段 AB，拖动点 P 的两个坐标。垂足可能落在线段外，此时最近点会变成端点。');
    const x=range(p,'P 的横坐标',1,-5,6),y=range(p,'P 的纵坐标',4,-5,6);
    update([x,y],()=>{
        const A=[-2,-1],B=[3,2],P=[+x.value,+y.value],q=projection(P,A,B);
        const xs=[-6,7,q.foot[0]],ys=[-6,7,q.foot[1]];
        plot(p,[Math.min(...xs)-.5,Math.max(...xs)+.5],[Math.min(...ys)-.5,Math.max(...ys)+.5],({dot,line})=>{
            line([-6,-3.4],[7,4.4],{'stroke-dasharray':'5 5'});line(A,B,{stroke:'var(--accent)','stroke-width':3});
            line(P,q.foot,{'stroke-dasharray':'4 4'});line(P,q.nearest,{stroke:'var(--accent)','stroke-width':2});
            dot(A,'A');dot(B,'B');dot(P,'P');dot(q.foot,'垂足');if(q.t<0||q.t>1)dot(q.nearest,'最近点');
        },true);
        p.out.textContent='投影参数 t='+fmt(q.t)+'；到直线距离 '+fmt(q.line)+'；到线段距离 '+fmt(q.segment)+'。'+(q.t<0||q.t>1?'垂足在线段外，最近点是端点。':'垂足在线段上，两个距离相等。');
    });
}
})();
