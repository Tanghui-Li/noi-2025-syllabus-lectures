#include <bits/stdc++.h>
using namespace std;
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    int n;cin>>n;
    vector<long long>w(n+1),f0(n+1),f1(n+1);
    for(int i=1;i<=n;i++)cin>>w[i];
    vector<vector<int>>g(n+1);vector<int>p(n+1),ord={1};
    for(int i=1;i<n;i++){int u,v;cin>>u>>v;g[u].push_back(v);g[v].push_back(u);}
    for(size_t i=0;i<ord.size();i++){
        int u=ord[i];for(int v:g[u])if(v!=p[u]){p[v]=u;ord.push_back(v);}
    }
    reverse(ord.begin(),ord.end());
    for(int u:ord){
        f1[u]=w[u];
        for(int v:g[u])if(p[v]==u){f0[u]+=max(f0[v],f1[v]);f1[u]+=f0[v];}
    }
    cout<<max(f0[1],f1[1])<<'\n';
}
