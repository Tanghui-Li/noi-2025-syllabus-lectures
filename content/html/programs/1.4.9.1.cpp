#include <bits/stdc++.h>
using namespace std;
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    int n,S;cin>>n>>S;vector<int>a(n);for(int&x:a)cin>>x;
    const int INF=1000000000;
    vector<int> f(S+1,INF);f[0]=0;
    for(int i=1;i<=S;++i)
        for(int c:a)if(c<=i&&f[i-c]!=INF)f[i]=min(f[i],f[i-c]+1);
    cout<<(f[S]==INF?-1:f[S])<<'\n';
}
