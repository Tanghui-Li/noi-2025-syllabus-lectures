#include <bits/stdc++.h>
using namespace std;
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    int n,W;cin>>n>>W;
    vector<long long>f(W+1,-1);f[0]=0;
    for(int i=0;i<n;++i){
        int w;long long v;cin>>w>>v;
        for(int j=W;j>=w;j--)if(f[j-w]>=0)f[j]=max(f[j],f[j-w]+v);
    }
    cout<<f[W]<<'\n';
}
