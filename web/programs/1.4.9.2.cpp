#include <bits/stdc++.h>
using namespace std;
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    int n;cin>>n;vector<long long>a(n);for(auto&x:a)cin>>x;
    vector<int>f(n,1),pre(n,-1);
    int best=0;
    for(int i=0;i<n;i++){
        for(int j=0;j<i;j++)if(a[j]<a[i]&&f[j]+1>f[i]){
            f[i]=f[j]+1;pre[i]=j;
        }
        if(f[i]>f[best])best=i;
    }
    cout<<f[best]<<'\n';
    vector<long long> ans;
    for(int i=best;i!=-1;i=pre[i])ans.push_back(a[i]);
    reverse(ans.begin(),ans.end());
    for(int i=0;i<(int)ans.size();i++)cout<<ans[i]<<(i+1==(int)ans.size()?'\n':' ');
}
