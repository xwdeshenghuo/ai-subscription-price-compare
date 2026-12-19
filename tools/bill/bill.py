import json,datetime
subs=json.load(open('subs.json'))
total=sum(s['monthly'] for s in subs)
print(f"月费合计 {total} 年费 {total*12}")
for s in sorted(subs,key=lambda x:x['expiry']):
    d=(datetime.date.fromisoformat(s['expiry'])-datetime.date.today()).days
    print(s['name'],s['monthly'],'到期',s['expiry'],f'剩{d}天')
