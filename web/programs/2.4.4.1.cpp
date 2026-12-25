#include <bits/stdc++.h>
using namespace std;
vector<int>a,b;
long long solve(int l,int r){
    if(r-l<=1)return 0;
    int m=(l+r)/2;
    long long ans=solve(l,m)+solve(m,r);
    int i=l,j=m,k=l;
    while(i<m&&j<r){
        if(a[i]<=a[j])b[k++]=a[i++];
        else{b[k++]=a[j++];ans+=m-i;}
    }
    while(i<m)b[k++]=a[i++];
    while(j<r)b[k++]=a[j++];
    copy(b.begin()+l,b.begin()+r,a.begin()+l);
    return ans;
}
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    int n;cin>>n;a.resize(n);b.resize(n);
    for(auto&x:a)cin>>x;
    cout<<solve(0,n)<<'\n';
}
