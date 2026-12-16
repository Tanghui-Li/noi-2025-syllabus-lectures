"""Deterministic small-input differential tests for the teaching programs.

The reference answers use enumeration, direct simulation, or simpler algorithms
rather than the optimized implementations used by the lessons.
"""
from itertools import combinations, permutations, product
from collections import deque
import random

ROUNDS = 20

def line(values):
    return ' '.join(map(str, values))+'\n'

def lines(rows):
    return ''.join(line(row) for row in rows)

def subset(a):
    for mask in range(1<<len(a)):
        yield [v for i,v in enumerate(a) if mask>>i&1]

def interval(r,n):
    l=r.randrange(n)
    return l,r.randrange(l,n)

def make_case(ident,r):
    n=r.randint(1,8)
    a=[r.randint(-7,7) for _ in range(n)]
    if ident=='1.2.3.1':
        return line([n])+line(a),line([min(a),max(a),sum(a)])
    if ident=='1.4.3.4':
        a=[r.randint(1,9) for _ in a]
        d=r.randint(1,n)
        # Enumerate every choice of d-1 cuts; splitting positive groups
        # never increases the maximum, so exactly d days is sufficient.
        best=min(max(sum(a[l:h]) for l,h in zip((0,)+cuts,cuts+(n,)))
                 for cuts in combinations(range(1,n),d-1))
        return line([n,d])+line(a),line([best])
    if ident=='1.4.4.1':
        w=r.randint(1,5)
        grid=[[r.randint(-9,9) for _ in range(w)] for _ in a]
        q=15
        queries=[];ans=[]
        for _ in range(q):
            l,h=interval(r,n);c,d=interval(r,w)
            queries.append([l+1,c+1,h+1,d+1])
            ans.append([sum(grid[i][j] for i in range(l,h+1) for j in range(c,d+1))])
        return line([n,w,q])+lines(grid)+lines(queries),lines(ans)
    if ident=='1.4.4.2':
        a=[0]*n;ops=[]
        for _ in range(15):
            l,h=interval(r,n);x=r.randint(-9,9)
            ops.append([l+1,h+1,x])
            for i in range(l,h+1): a[i]+=x
        return line([n,len(ops)])+lines(ops),line(a)
    if ident=='1.4.9.1':
        a=[r.randint(1,9) for _ in a];s=r.randrange(24)
        dist={0:0};q=deque([0])
        while q:
            x=q.popleft()
            for c in a:
                y=x+c
                if y<=s and y not in dist:
                    dist[y]=dist[x]+1;q.append(y)
        return line([n,s])+line(a),line([dist.get(s,-1)])
    if ident=='1.4.9.2':
        best=max(len(b) for b in subset(a) if all(x<y for x,y in zip(b,b[1:])))
        return line([n])+line(a),('lis',a,best)
    if ident=='1.4.9.3':
        items=[(r.randint(1,7),r.randint(0,10)) for _ in a]
        cap=r.randrange(20)
        best=max((sum(v for w,v in b) for b in subset(items)
                  if sum(w for w,v in b)==cap),default=-1)
        return line([n,cap])+lines(items),line([best])
    if ident=='2.3.1.3':
        k=r.randint(1,n)
        return line([n,k])+line(a),line(min(a[i:i+k]) for i in range(n-k+1))
    if ident in ('2.3.3.2','2.3.3.3'):
        segment=ident=='2.3.3.3'
        if not segment: a=[0]*n
        initial=a[:];ops=[];ans=[]
        for step in range(24):
            l,h=interval(r,n)
            op=r.choice([1,2,3] if segment else [1,2])
            if step%5==4: op=3 if segment else 2
            if op==1 or segment and op==2:
                x=r.randint(-9,9);ops.append([op,l+1,h+1,x])
                for i in range(l,h+1):
                    a[i]=x if op==2 else a[i]+x
            else:
                ops.append([op,l+1,h+1]);ans.append([sum(a[l:h+1])])
        return line([n,len(ops)])+(line(initial) if segment else '')+lines(ops),lines(ans)
    if ident=='2.4.4.1':
        return line([n])+line(a),line([sum(a[i]>a[j] for i in range(n) for j in range(i+1,n))])
    if ident=='2.4.5.1':
        s=''.join(r.choice('ab') for _ in range(r.randint(1,25)))
        p=''.join(r.choice('ab') for _ in range(r.randint(1,10)))
        ans=[i for i in range(len(s)) if s.startswith(p,i)]
        return s+' '+p+'\n',line([len(ans)])+line(ans)
    if ident=='2.4.7.2':
        s=r.randrange(n);m=r.randint(0,3*n)
        edges=[(r.randrange(n),r.randrange(n),r.randrange(12)) for _ in range(m)]
        inf=10**12
        d=[[inf]*n for _ in range(n)]
        for i in range(n): d[i][i]=0
        for u,v,w in edges: d[u][v]=min(d[u][v],w)
        for k in range(n):
            for i in range(n):
                for j in range(n): d[i][j]=min(d[i][j],d[i][k]+d[k][j])
        return line([n,m,s+1])+lines((u+1,v+1,w) for u,v,w in edges),line(x if x<inf else -1 for x in d[s])
    if ident=='2.4.7.5':
        n=min(n,6)
        edges=[(u,v) for u in range(n) for v in range(n) if r.randrange(7)==0]
        # Lexicographic enumeration independent of the heap-based algorithm.
        best=None
        for p in permutations(range(n)):
            pos={v:i for i,v in enumerate(p)}
            if all(pos[u]<pos[v] for u,v in edges):
                best=p;break
        return line([n,len(edges)])+lines((u+1,v+1) for u,v in edges),('CYCLE\n' if best is None else line(v+1 for v in best))
    if ident in ('2.4.7.12','2.4.8.2'):
        parent=[-1]+[r.randrange(i) for i in range(1,n)]
        edges=[(parent[i]+1,i+1) for i in range(1,n)]
        if ident=='2.4.8.2':
            best=max(sum(a[i] for i in range(n) if mask>>i&1)
                     for mask in range(1<<n)
                     if all(not(mask>>(u-1)&1 and mask>>(v-1)&1) for u,v in edges))
            return line([n])+line(a)+lines(edges),line([best])
        def ancestors(u):
            p=[]
            while u!=-1:
                p.append(u);u=parent[u]
            return p
        qs=[];ans=[]
        for _ in range(15):
            u,v=r.randrange(n),r.randrange(n)
            x,y=ancestors(u),ancestors(v)
            w=next(k for k in x if k in y)
            qs.append([u+1,v+1]);ans.append([w+1,x.index(w)+y.index(w)])
        return line([n,len(qs)])+lines(edges)+lines(qs),lines(ans)
    if ident=='3.2.4.1':
        qs=[];ans=[]
        for _ in range(15):
            l,h=interval(r,n);k=r.randint(1,h-l+1)
            qs.append([l+1,h+1,k]);ans.append([sorted(a[l:h+1])[k-1]])
        return line([n,len(qs)])+line(a)+lines(qs),lines(ans)
    if ident=='3.3.2.3':
        word=lambda m: ''.join(r.choice('abc') for _ in range(m))
        p=[word(r.randint(1,5)) for _ in range(n)]
        if n>1 and r.randrange(2)==0: p[-1]=p[0]
        s=word(r.randint(1,25))
        return line([n])+'\n'.join(p+[s])+'\n',lines([sum(s.startswith(w,i) for i in range(len(s)))] for w in p)
    if ident=='3.3.3.3':
        literals=list(range(1,n+1))+list(range(-n,0))
        clauses=[(r.choice(literals),r.choice(literals)) for _ in range(r.randrange(18))]
        def value(x,b): return b[abs(x)-1]==(x>0)
        sat=any(all(value(x,b) or value(y,b) for x,y in clauses) for b in product((False,True),repeat=n))
        return line([n,len(clauses)])+lines(clauses),('SAT\n' if sat else 'UNSAT\n')
    if ident=='3.3.3.4':
        n=max(n,2);s=0;t=n-1
        edges=[(r.randrange(n),r.randrange(n),r.randrange(10)) for _ in range(r.randrange(25))]
        # Enumerate every s-t cut; max-flow/min-cut gives the answer.
        best=min(sum(c for u,v,c in edges if mask>>u&1 and not(mask>>v&1))
                 for mask in range(1<<n) if mask>>s&1 and not(mask>>t&1))
        return line([n,len(edges),1,n])+lines((u+1,v+1,c) for u,v,c in edges),line([best])
    if ident=='3.4.3.4':
        a=[r.randrange(256) for _ in a]
        values={0}
        for x in a: values|={v^x for v in values}
        return line([n])+line(a),line([len(values).bit_length()-1,max(values)])
    raise ValueError('No differential oracle for '+ident)

def cases(ident):
    r=random.Random('NOI-web-audit-v1:'+ident)
    for _ in range(ROUNDS):
        yield make_case(ident,r)

def matches(expected,actual):
    if isinstance(expected,str):
        return actual==expected
    kind,a,best=expected
    assert kind=='lis'
    try:
        out=list(map(int,actual.split()))
    except ValueError:
        return False
    if not out or out[0]!=best or len(out)!=best+1:
        return False
    b=out[1:]
    if any(x>=y for x,y in zip(b,b[1:])):
        return False
    it=iter(a)
    return all(any(x==y for x in it) for y in b)
