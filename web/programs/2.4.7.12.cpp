#include <bits/stdc++.h>
using namespace std;
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    int n,q;cin>>n>>q;int K=1;while((1LL<<K)<=n)++K;
    vector<vector<int>>g(n+1),up(K,vector<int>(n+1));
    vector<int>dep(n+1,-1);
    for(int i=1;i<n;i++){int u,v;cin>>u>>v;g[u].push_back(v);g[v].push_back(u);}
    queue<int>b;b.push(1);dep[1]=0;up[0][1]=1;
    while(!b.empty()){
        int u=b.front();b.pop();
        for(int v:g[u])if(dep[v]<0){dep[v]=dep[u]+1;up[0][v]=u;b.push(v);}
    }
    for(int k=1;k<K;k++)for(int v=1;v<=n;v++)up[k][v]=up[k-1][up[k-1][v]];
    auto lca=[&](int u,int v){
        if(dep[u]<dep[v])swap(u,v);
        int d=dep[u]-dep[v];
        for(int k=0;k<K;k++)if((d>>k)&1)u=up[k][u];
        if(u==v)return u;
        for(int k=K-1;k>=0;k--)if(up[k][u]!=up[k][v]){u=up[k][u];v=up[k][v];}
        return up[0][u];
    };
    while(q--){int u,v;cin>>u>>v;int w=lca(u,v);cout<<w<<' '<<dep[u]+dep[v]-2*dep[w]<<'\n';}
}
