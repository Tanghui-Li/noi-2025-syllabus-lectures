#include <bits/stdc++.h>
using namespace std;
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    int n,m;cin>>n>>m;
    vector<vector<int>>g(n+1);vector<int>deg(n+1),ans;
    while(m--){int u,v;cin>>u>>v;g[u].push_back(v);deg[v]++;}
    priority_queue<int,vector<int>,greater<int>>q;
    for(int i=1;i<=n;i++)if(!deg[i])q.push(i);
    while(!q.empty()){
        int u=q.top();q.pop();ans.push_back(u);
        for(int v:g[u])if(--deg[v]==0)q.push(v);
    }
    if((int)ans.size()!=n){cout<<"CYCLE\n";return 0;}
    for(int i=0;i<n;i++)cout<<ans[i]<<(i+1==n?'\n':' ');
}
