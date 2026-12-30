import sys,re,json
sys.path.insert(0,'.')
import turnering as t
ET="""44 /tournament/battle-by-the-bay-27-cedh-green-bay-wi-usa/decklist/YqgotJV1q6MDQ6XLIfpOaB53yxm2
45 /tournament/sea-regional-fest-2026-sat-cedh/decklist/hB6rS2HkJnZZRUghXmvl6oiLVwZ2
46 /tournament/take-the-crown-04/decklist/DBvRI4eUHQeKL5ckEDaf4crmsVr2
47 /tournament/little-paris-siege-iii/decklist/mNHSYYUhtdhu7Cb5wFnaL00KO483
48 /tournament/the-gamers-guide-on-how-to-qualify/decklist/dNihOpxuDLWbHcdXh8pVTDm6ARv1
49 /tournament/cedh-1k-tournament/decklist/8wbKNAQVoqebZhB7L6P15jjRany2
50 /tournament/steel-city-green-chile-slopper-tournament-series-i/decklist/E4O30tRPOtRrXMNwpLg3HJPenro1
51 /tournament/isg-presents-clash-for-the-cradle-cedh-3k-event-1/decklist/Q60J7SmRhPhvArT3Ai1A7dfrYdL2
52 /tournament/hellspawn-weekly-cedh-942/decklist/yoF2eraEsDhnATBxEIlhVuBYlsh1
53 /tournament/cedh-at-new-city-brewery-part-3/decklist/VMm6cEMXwsT9OQMJGd55cMT77g82
54 /tournament/wbac-october-qualifier-win-a-dual/decklist/zIYZr28vEEXueoW1gW1yy0mK6Mu1
55 /tournament/2do-clasificatorio-nacional-cedh-2026-sede-la-serena/decklist/l2kmSY06XWafd3mPEVn8P9ugZKp2
56 /tournament/isg-presents-clash-for-the-cradle-cedh-3k-event-1/decklist/wa42knkvRpRUUJMMdUK2S3G2TQl2
57 /tournament/wbac-october-qualifier-win-a-dual/decklist/RW04LzqRSsNhvVNR2yjhmC658Go2
58 /tournament/hellspawn-weekly-cedh-942/decklist/vi4mjOmINyMuao3ZTms4x8VtwM92"""
TT="23 897418 24 897383 25 897327 26 897288 27 897200 28 897162 29 897120 30 897087 31 897084 32 895171 33 895072 34 895057 35 894960 36 894648 37 894643 38 894623 39 894604 40 894592 41 891576 42 889344".split()
def ud(n,k):
    s=json.dumps(k,ensure_ascii=False,separators=(',',':'))
    print(f"SEED {n} {sum(k.values())} {s}",flush=True)
for l in ET.splitlines():
    n,u=l.split()
    try: k,ty,c=t.deckliste(u); ud(n,k)
    except Exception as e: print('FEJL',n,repr(e),flush=True)
for n,i in zip(TT[::2],TT[1::2]):
    try:
        s=t.hent(f'https://mtgtop8.com/mtgo?d={i}'); k={}
        for m in re.finditer(r'^\s*(\d+)\s+(.+?)\s*$',s,re.M): v=t.forside(m[2]); k[v]=k.get(v,0)+int(m[1])
        ud(n,k)
    except Exception as e: print('FEJL',n,repr(e),flush=True)
