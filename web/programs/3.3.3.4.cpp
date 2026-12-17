#include <bits/stdc++.h>
using namespace std;
using ll=long long;
struct Dinic{
    struct E{int to,rev;ll cap;};
    vector<vector<E>>g;vector<int>level,cur;
    Dinic(int n):g(n+1),level(n+1),cur(n+1){}
    void add(int u,int v,ll c){
        if(u==v)return;
        E a{v,(int)g[v].size(),c},b{u,(int)g[u].size(),0};
        g[u].push_back(a);g[v].push_back(b);
    }
    bool bfs(int s,int t){
        fill(level.begin(),level.end(),-1);
        queue<int>q;q.push(s);level[s]=0;
        while(!q.empty()){
            int u=q.front();q.pop();
            for(auto&e:g[u])if(e.cap>0&&level[e.to]<0){level[e.to]=level[u]+1;q.push(e.to);}
        }
        return level[t]>=0;
    }
    ll dfs(int u,int t,ll lim){
        if(u==t)return lim;
        for(int&i=cur[u];i<(int)g[u].size();++i){
            E&e=g[u][i];
            if(e.cap>0&&level[e.to]==level[u]+1){
                ll f=dfs(e.to,t,min(lim,e.cap));
                if(f){e.cap-=f;g[e.to][e.rev].cap+=f;return f;}
            }
        }
        return 0;
    }
    ll flow(int s,int t){
        ll ans=0;
        while(bfs(s,t)){
            fill(cur.begin(),cur.end(),0);
            while(ll f=dfs(s,t,LLONG_MAX/4))ans+=f;
        }
        return ans;
    }
};
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    int n,m,s,t;cin>>n>>m>>s>>t;Dinic d(n);
    while(m--){int u,v;ll c;cin>>u>>v>>c;d.add(u,v,c);}
    cout<<d.flow(s,t)<<'\n';
}
