#include <bits/stdc++.h>
using namespace std;
using U=unsigned long long;
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    int n;cin>>n;array<U,63>b{};int rank=0;
    while(n--){
        U x;cin>>x;
        for(int i=62;i>=0;i--)if((x>>i)&1){
            if(!b[i]){b[i]=x;++rank;break;}
            x^=b[i];
        }
    }
    U ans=0;
    for(int i=62;i>=0;i--)if((ans^b[i])>ans)ans^=b[i];
    cout<<rank<<' '<<ans<<'\n';
}
