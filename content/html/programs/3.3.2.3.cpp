#include <bits/stdc++.h>
using namespace std;
struct Node{array<int,26>go{};int fail=0;long long cnt=0;};
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    int n;cin>>n;vector<Node>t(1);vector<int>end(n),ord;
    for(int i=0;i<n;i++){
        string p;cin>>p;int u=0;
        for(char c:p){int x=c-'a';if(!t[u].go[x]){t[u].go[x]=t.size();t.emplace_back();}u=t[u].go[x];}
        end[i]=u;
    }
    queue<int>q;
    for(int x=0;x<26;x++)if(t[0].go[x])q.push(t[0].go[x]);
    while(!q.empty()){
        int u=q.front();q.pop();ord.push_back(u);
        for(int x=0;x<26;x++){
            int v=t[u].go[x];
            if(v){t[v].fail=t[t[u].fail].go[x];q.push(v);}
            else t[u].go[x]=t[t[u].fail].go[x];
        }
    }
    string s;cin>>s;int u=0;
    for(char c:s){u=t[u].go[c-'a'];++t[u].cnt;}
    reverse(ord.begin(),ord.end());
    for(int v:ord)t[t[v].fail].cnt+=t[v].cnt;
    for(int v:end)cout<<t[v].cnt<<'\n';
}
