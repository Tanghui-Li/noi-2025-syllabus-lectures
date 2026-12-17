#include <bits/stdc++.h>
using namespace std;
struct Node{int l=0,r=0,sum=0;};
vector<Node>t(1);
int insert(int old,int l,int r,int x){
    int p=t.size();t.push_back(t[old]);++t[p].sum;
    if(l==r)return p;
    int m=(l+r)/2;
    if(x<=m){int child=insert(t[old].l,l,m,x);t[p].l=child;}
    else{int child=insert(t[old].r,m+1,r,x);t[p].r=child;}
    return p;
}
int kth(int a,int b,int l,int r,int k){
    if(l==r)return l;
    int m=(l+r)/2,c=t[t[b].l].sum-t[t[a].l].sum;
    if(k<=c)return kth(t[a].l,t[b].l,l,m,k);
    return kth(t[a].r,t[b].r,m+1,r,k-c);
}
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    int n,q;cin>>n>>q;vector<int>a(n),xs,root(n+1);
    for(int&x:a)cin>>x;xs=a;sort(xs.begin(),xs.end());xs.erase(unique(xs.begin(),xs.end()),xs.end());
    int M=xs.size();t.reserve(1+(size_t)n*24);
    for(int i=0;i<n;i++)root[i+1]=insert(root[i],0,M-1,lower_bound(xs.begin(),xs.end(),a[i])-xs.begin());
    while(q--){int l,r,k;cin>>l>>r>>k;cout<<xs[kth(root[l-1],root[r],0,M-1,k)]<<'\n';}
}
