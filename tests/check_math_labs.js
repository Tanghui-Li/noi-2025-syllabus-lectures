'use strict';
const assert=require('node:assert/strict');
const {quadratic,triangle,bisect,projection}=require('../site/assets/math-labs.js');
for(let a=-3;a<=3;a++)if(a)for(let b=-12;b<=12;b++)for(let c=-15;c<=15;c++){
    const q=quadratic(a,b,c),v=Array.from({length:11},(_,i)=>{let x=i-5;return a*x*x+b*x+c});
    const best=(a>0?Math.min:Math.max)(...v);
    assert.equal(q.best,best);
    assert.deepEqual(q.points,v.map((z,i)=>z===best?i-5:null).filter(x=>x!==null));
}
assert.equal(triangle([0,0],[4,0],[0,3]).area,6);
assert.equal(triangle([0,0],[4,0],[0,3]).kind,'直角三角形');
assert.equal(triangle([0,0],[4,0],[2,0]).signed,0);
for(let c=2;c<=12;c++)for(let n=1;n<=12;n++){
    const q=bisect(c,n),f=x=>x*x*x+x-c;
    assert.ok(f(q.l)<=1e-12&&f(q.r)>=-1e-12&&q.r-q.l<=3/2**n+1e-12);
}
assert.deepEqual(projection([2,3],[0,0],[4,0]).nearest,[2,0]);
assert.deepEqual(projection([5,3],[0,0],[4,0]).nearest,[4,0]);
assert.equal(projection([5,3],[0,0],[4,0]).segment,Math.sqrt(10));
console.log('数学实验：4650 组二次函数系数、132 组二分区间及三角形、投影测试通过。');
