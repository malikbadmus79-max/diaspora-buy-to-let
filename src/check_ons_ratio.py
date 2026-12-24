"""Compare our category A medians and price-to-earnings ratios with ONS Tables 5a-5c, by authority.

Prints: year, authorities, with earnings, then % differences: price (median, 95th pct),
ratio (median, 95th pct, max), and price if category B were included (median). Years end September.
"""
import openpyxl,duckdb,pandas as pd
wb=openpyxl.load_workbook('data/raw/ons/ratio_residence.xlsx',read_only=True)
def t(s,name):
    rows=list(wb[s].iter_rows(values_only=True)); h=next(i for i,r in enumerate(rows) if 'Local authority code' in r)
    d=pd.DataFrame(rows[h+1:],columns=[str(x) for x in rows[h]]); cols=[x for x in d.columns if x[-4:].isdigit()]
    d=d.melt(id_vars=['Local authority code'],value_vars=cols,var_name='y',value_name=name).rename(columns={'Local authority code':'la'})
    d['y']=d.y.str[-4:].astype(int); d[name]=pd.to_numeric(d[name],errors='coerce'); return d.dropna(subset=['la'])
o=t('5a','p').merge(t('5b','e'),on=['la','y']).merge(t('5c','r'),on=['la','y'])
c=duckdb.connect(); c.execute("SET memory_limit='800MB'; SET threads=2; SET preserve_insertion_order=false"); c.register('o',o)
c.execute("create table n as select postcode,la_code from 'data/interim/nspl.parquet' where left(la_code,1) in ('E','W')")
for y in range(2015,2026):
    print(c.execute(f"""with m as (select la_code la, median(price) filter(ppd_category='A') pa, median(price) pall from 'data/interim/ppd_2015_2026.parquet' join n using(postcode)
      where property_type<>'O' and transfer_date>='{y-1}-10-01' and transfer_date<'{y}-10-01' group by 1)
     select {y},count(*) n,count(e) earn,round(100*median(abs(pa/p-1)),2) price_medabs,round(100*quantile_cont(abs(pa/p-1),.95),2) p95,round(100*median(abs((pa/e)/r-1)),2) ratio_medabs,round(100*quantile_cont(abs((pa/e)/r-1),.95),2) ratio95,round(100*max(abs((pa/e)/r-1)),1) mx,round(100*median(abs(pall/p-1)),2) allcats from m join o using(la) where y={y}""").fetchone(),flush=True)
