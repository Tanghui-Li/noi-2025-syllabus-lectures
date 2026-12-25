#include <bits/stdc++.h>
using namespace std;
struct BIT{
    int n;vector<long long>t;
    BIT(int n):n(n),t(n+1){}
    void add(int i,long long x){for(;i<=n;i+=i&-i)t[i]+=x;}
    long long sum(int i){long long r=0;for(;i;i-=i&-i)r+=t[i];return r;}
};
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    int n,q;cin>>n>>q;BIT a(n),b(n);
    auto point=[&](int i,long long x){if(i<=n){a.add(i,x);b.add(i,x*i);}};
    auto prefix=[&](int i){return (i+1LL)*a.sum(i)-b.sum(i);};
    while(q--){
        int op,l,r;cin>>op>>l>>r;
        if(op==1){long long x;cin>>x;point(l,x);point(r+1,-x);}
        else cout<<prefix(r)-prefix(l-1)<<'\n';
    }
}
