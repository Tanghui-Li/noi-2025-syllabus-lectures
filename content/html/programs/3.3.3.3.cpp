#include <bits/stdc++.h>
using namespace std;
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    int n,m;cin>>n>>m;int N=2*n;
    vector<vector<int>>g(N),rg(N);
    auto lit=[](int x){return 2*(abs(x)-1)+(x<0);};
    auto edge=[&](int u,int v){g[u].push_back(v);rg[v].push_back(u);};
    while(m--){int a,b;cin>>a>>b;a=lit(a);b=lit(b);edge(a^1,b);edge(b^1,a);}
    vector<char>vis(N);vector<int>ord;
    for(int s=0;s<N;s++)if(!vis[s]){
        vector<pair<int,size_t>>st={{s,0}};vis[s]=1;
        while(!st.empty()){
            int u=st.back().first;size_t& i=st.back().second;
            if(i==g[u].size()){ord.push_back(u);st.pop_back();continue;}
            int v=g[u][i++];if(!vis[v]){vis[v]=1;st.push_back({v,0});}
        }
    }
    vector<int>comp(N,-1);int k=0;
    reverse(ord.begin(),ord.end());
    for(int s:ord)if(comp[s]<0){
        vector<int>st={s};comp[s]=k;
        while(!st.empty()){int u=st.back();st.pop_back();for(int v:rg[u])if(comp[v]<0){comp[v]=k;st.push_back(v);}}
        ++k;
    }
    for(int i=0;i<n;i++)if(comp[2*i]==comp[2*i+1]){cout<<"UNSAT\n";return 0;}
    cout<<"SAT\n";
}
