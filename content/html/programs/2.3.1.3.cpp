#include <bits/stdc++.h>
using namespace std;
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    int n,k;cin>>n>>k;vector<int>a(n);deque<int>q;
    for(int i=0;i<n;i++){
        cin>>a[i];
        while(!q.empty()&&q.front()<=i-k)q.pop_front();
        while(!q.empty()&&a[q.back()]>=a[i])q.pop_back();
        q.push_back(i);
        if(i+1>=k)cout<<a[q.front()]<<(i==n-1?'\n':' ');
    }
}
