#include <bits/stdc++.h>
using namespace std;
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    int n,q;cin>>n>>q;
    vector<long long>d(n+2);
    while(q--){int l,r;long long x;cin>>l>>r>>x;d[l]+=x;d[r+1]-=x;}
    long long cur=0;
    for(int i=1;i<=n;i++){cur+=d[i];cout<<cur<<(i==n?'\n':' ');}
}
