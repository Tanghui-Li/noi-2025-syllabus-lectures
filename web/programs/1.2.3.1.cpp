#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    long long x; cin >> x;
    long long lo=x, hi=x, sum=x;
    for(int i=1;i<n;++i) {
        cin >> x;
        lo=min(lo,x); hi=max(hi,x); sum+=x;
    }
    cout << lo << ' ' << hi << ' ' << sum << '\n';
}
