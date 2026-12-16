#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n,D; cin>>n>>D;
    vector<long long> a(n);
    long long l=0,r=0;
    for(auto &x:a){cin>>x; l=max(l,x); r+=x;}
    auto feasible=[&](long long c){
        int days=1; long long load=0;
        for(long long x:a){
            if(load+x>c){++days; load=0;}
            load+=x;
        }
        return days<=D;
    };
    while(l<r){
        long long m=l+(r-l)/2;
        if(feasible(m)) r=m; else l=m+1;
    }
    cout<<l<<'\n';
}
