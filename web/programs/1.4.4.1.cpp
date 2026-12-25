#include <bits/stdc++.h>
using namespace std;
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    int H,W,Q;cin>>H>>W>>Q;
    vector<vector<long long>> s(H+1,vector<long long>(W+1));
    for(int i=1;i<=H;i++) for(int j=1;j<=W;j++){
        long long x;cin>>x;
        s[i][j]=x+s[i-1][j]+s[i][j-1]-s[i-1][j-1];
    }
    while(Q--){
        int a,b,c,d;cin>>a>>b>>c>>d;
        cout<<s[c][d]-s[a-1][d]-s[c][b-1]+s[a-1][b-1]<<'\n';
    }
}
