"""Station mapping table + sequential NOAA ISD downloader. Usage: stations.py map | dl primary|fallback"""
import sys, os, time, urllib.request, urllib.error
import pandas as pd, numpy as np, json
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # repo root
# stadium_id -> (primary "USAF-WBAN", fallback "USAF-WBAN", lat, lon override or None)
ST={
"ATL97":("722190-13874","722195-03888"),"BAL00":("724060-93721","745944-93784"),
"BOS00":("725098-54704","725090-14739"),"BUF00":("725280-14733","725287-04724"),
"CAR00":("723140-13881","722132-63801"),"CHI98":("725340-14819","725300-94846"),
"CIN00":("724210-93814","724297-93812"),"CLE00":("725240-14820","725245-04853"),
"DAL00":("722590-03927","722094-53984"),"DEN00":("725650-03017","724695-23036"),
"FRA00":("106370-99999","106330-99999"),"GER00":("108660-99999","108644-99999"),
"GNB00":("726450-14898","726457-04825"),"HOU00":("722440-12918","722436-12906"),
"IND00":("724380-93819","724384-53842"),"JAX00":("722060-13889","722065-93837"),
"KAN00":("724463-13988","724460-03947"),"LAX97":("722970-23129","722950-23174"),
"LAX99":("722874-93134","722950-23174"),"LON00":("036720-99999","037720-99999"),
"LON01":("037720-99999","036720-99999"),"LON02":("037683-99999","036720-99999"),
"MEX00":("766793-99999","766800-99999"),"MIA00":("722020-12839","747830-12849"),
"MIN98":("726580-14922","726584-14927"),"NAS00":("723270-13897","723273-13827"),
"NYC01":("725020-14734","725025-94741"),"OAK00":("724930-23230","725850-93228"),
"PHI00":("724080-13739","724085-94732"),"PHO00":("722780-23183","722785-23111"),
"PIT00":("725200-94823","725205-14762"),"SAO00":("830750-99999","837800-99999"),
"SDG00":("722900-23188","722903-03131"),"SEA00":("727930-24233","727935-24234"),
"SFO01":("724946-93232" if False else "724945-23293","745090-23244"),"TAM00":("722110-12842","747880-92825" if False else "747880-12810"),
"WAS00":("724050-13743","745940-13705"),
}
EXTRA={"SDG00":(32.7831,-117.1196),"SAO00":(-23.5453,-46.4742),"MIN98":(44.9765,-93.2245),"LAX99":(34.0141,-118.2879),
"LAX97":(33.8644,-118.2611),"GER00":(48.2188,11.6247),"LON01":(51.4559,-0.3415),"OAK00":(37.7516,-122.2005),"FRA00":(50.0686,8.6455)}
def hav(la,lo,la2,lo2):
    la,lo,la2,lo2=map(np.radians,(la,lo,la2,lo2)); d=np.sin((la2-la)/2)**2+np.cos(la)*np.cos(la2)*np.sin((lo2-lo)/2)**2
    return 6371*2*np.arcsin(np.sqrt(d))
def build_map():
    s=json.load(open(B+"/inputs/stadiums.json"))
    g=pd.read_csv(B+r"/data/nfl/games.csv"); g=g[(g.game_type=="REG")&g.season.between(2014,2025)&g.roof.isin(["outdoors","open"])]
    h=pd.read_csv(B+r"/data/isd/isd-history.csv",dtype=str)
    h["id"]=h.USAF+"-"+h.WBAN
    h["LAT"]=pd.to_numeric(h.LAT,errors="coerce"); h["LON"]=pd.to_numeric(h.LON,errors="coerce")
    h=h.drop_duplicates("id").set_index("id")
    rows=[]
    for sid,grp in g.groupby("stadium_id"):
        lat,lon=(s[sid]["lat"],s[sid]["lon"]) if sid in s else EXTRA[sid]
        nm=grp.stadium.iloc[-1]
        p,f=ST[sid]
        r=dict(stadium_id=sid,stadium=nm,games=len(grp),lat=lat,lon=lon)
        for tag,x in (("primary",p),("fallback",f)):
            st=h.loc[x]; r[tag+"_id"]=x; r[tag+"_name"]=st["STATION NAME"]; r[tag+"_icao"]=st.ICAO
            r[tag+"_km"]=round(hav(lat,lon,st.LAT,st.LON),1)
        rows.append(r)
    m=pd.DataFrame(rows); m.to_csv(B+r"/results/isd/station-map.csv",index=False); return m
DT="AA1,AA2,AA3,AA4,AW1,AW2,AW3,AW4,AW5,AW6,AW7,MW1,MW2,MW3,MW4,MW5,MW6,MW7,AU1,AU2,AU3,AU4,AU5,AU6,AU7,AU8,AU9,TMP,WND"
def dl(which):
    # NOTE: the static /data/global-hourly/access/{YEAR}/ files now return an S3 explorer page; the same dataset is
    # served by the NCEI Data Service API, so we pull one request per station-season (Sep 1 - Jan 31).
    m=build_map()
    ids=sorted(set(m[which+"_id"]),reverse=(len(sys.argv)>3 and sys.argv[3]=='rev'))
    hdr={"User-Agent":"Mozilla/5.0 (research script)"}
    for sid in ids:
        u,w=sid.split("-")
        for y in range(2014,2026):
            fn=os.path.join(B,"data","isd",f"{u}{w}_{y}.csv")
            if os.path.exists(fn) and os.path.getsize(fn)>3: continue
            url=(f"https://www.ncei.noaa.gov/access/services/data/v1?dataset=global-hourly&stations={u}{w}"
                 f"&startDate={y}-09-01T00:00:00Z&endDate={y+1}-01-31T23:59:59Z&dataTypes={DT}&format=csv")
            ok=False
            for att in range(4):
                try:
                    data=urllib.request.urlopen(urllib.request.Request(url,headers=hdr),timeout=300).read()
                    open(fn,"wb").write(data); ok=True; break
                except Exception as e:
                    print("retry",sid,y,e,flush=True); time.sleep(8)
            print(sid,y,os.path.getsize(fn) if ok else "FAIL",flush=True)
            time.sleep(0.5)
if __name__=="__main__":
    if sys.argv[1]=="map": print(build_map().drop(columns=["lat","lon"]).to_string())
    else: dl(sys.argv[2])


