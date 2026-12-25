#include <bits/stdc++.h>
using namespace std;
struct Seg{
    struct Node{long long sum=0,set=0,add=0;bool has=false;};
    vector<Node> t;vector<long long>a;int n;
    Seg(vector<long long> a):t(4*a.size()),a(move(a)),n((int)this->a.size()-1){build(1,1,n);}
    void pull(int p){t[p].sum=t[p*2].sum+t[p*2+1].sum;}
    void build(int p,int l,int r){
        if(l==r){t[p].sum=a[l];return;}
        int m=(l+r)/2;build(p*2,l,m);build(p*2+1,m+1,r);pull(p);
    }
    void assign(int p,int len,long long x){t[p]={x*len,x,0,true};}
    void plus(int p,int len,long long x){
        t[p].sum+=x*len;
        if(t[p].has)t[p].set+=x;else t[p].add+=x;
    }
    void push(int p,int l,int r){
        int m=(l+r)/2,L=m-l+1,R=r-m;
        if(t[p].has){assign(p*2,L,t[p].set);assign(p*2+1,R,t[p].set);t[p].has=false;}
        if(t[p].add){plus(p*2,L,t[p].add);plus(p*2+1,R,t[p].add);t[p].add=0;}
    }
    void update(int p,int l,int r,int L,int R,long long x,bool set){
        if(L<=l&&r<=R){if(set)assign(p,r-l+1,x);else plus(p,r-l+1,x);return;}
        push(p,l,r);int m=(l+r)/2;
        if(L<=m)update(p*2,l,m,L,R,x,set);
        if(R>m)update(p*2+1,m+1,r,L,R,x,set);
        pull(p);
    }
    long long query(int p,int l,int r,int L,int R){
        if(L<=l&&r<=R)return t[p].sum;
        push(p,l,r);int m=(l+r)/2;long long res=0;
        if(L<=m)res+=query(p*2,l,m,L,R);
        if(R>m)res+=query(p*2+1,m+1,r,L,R);
        return res;
    }
};
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    int n,q;cin>>n>>q;vector<long long>a(n+1);
    for(int i=1;i<=n;i++)cin>>a[i];
    Seg s(a);
    while(q--){
        int op,l,r;cin>>op>>l>>r;
        if(op==3)cout<<s.query(1,1,n,l,r)<<'\n';
        else{long long x;cin>>x;s.update(1,1,n,l,r,x,op==2);}
    }
}
