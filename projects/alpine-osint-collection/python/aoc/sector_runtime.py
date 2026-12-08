"""Executable OSINT sector runtime. Public-source requests are read-only and bounded;
restricted sectors expose local privacy/defensive processing only."""
from __future__ import annotations
import csv, datetime as dt, hashlib, json, math, mimetypes, os, re, shutil, urllib.error, urllib.parse, urllib.request
from collections import Counter
from email.utils import parseaddr
from pathlib import Path

UA="Alpine-OSINT-Collection/0.8.0 (+https://github.com/Hanzet22/hg-alpine-packages)"
LIMIT=50
MAX_BYTES=5*1024*1024
RESTRICTED={"passwords","ids","nicknames","phone-numbers","contact-and-leak-search","sock-puppets","device-identifiers"}
CAP={
"maps-geolocation-transport":"osm","social-media":"bluesky","messengers":"matrix","domain-ip-links":"dns",
"text-analysis":"text","audio":"musicbrainz","video":"youtube","image-search":"openverse","image-analysis":"image",
"cryptocurrency":"coingecko","code":"github","search-engines":"gdelt","iot":"kev","archives":"wayback-cdx",
"fact-checking":"factcheck","datasets":"ckan","science":"openalex","passwords":"password","emails":"email",
"ids":"redact","nicknames":"aliases","phone-numbers":"phone","contact-and-leak-search":"secrets",
"sock-puppets":"aggregate","language-translation":"translation","noosint":"privacy","visualization":"vega",
"web-capture":"wayback-cdx","automation":"workflow","browser-analysis":"web","files":"file","device-identifiers":"redact",
"nft":"coingecko","trends-news":"gdelt","apps-programs":"github","real-estate":"hud",
"company-intelligence":"sec","advertising-intelligence":"meta-ads","bank-intelligence":"fdic","brand-trademark":"wikidata",
"tender-shipment":"openc","commerce":"food","movies":"tmdb-movie","streaming":"tmdb-tv","tv-radio":"youtube",
"data-analysis":"csv","os-emulators":"github","virtual-machines":"github","toolkits":"osv","maintainer-projects":"github"
}
def _get(url, data=None, headers=None):
    h={"User-Agent":UA,"Accept":"application/json"}; h.update(headers or {})
    try:
        with urllib.request.urlopen(urllib.request.Request(url,data=data,headers=h),timeout=20) as r:
            raw=r.read(MAX_BYTES+1)
    except urllib.error.HTTPError as e:
        raise RuntimeError("upstream HTTP "+str(e.code)) from None
    except (urllib.error.URLError,TimeoutError):
        raise RuntimeError("upstream unreachable or timed out") from None
    if len(raw)>MAX_BYTES: raise RuntimeError("response exceeds 5 MiB limit")
    return raw
def _json(url,data=None,headers=None):
    try: return json.loads(_get(url,data,headers).decode("utf-8"))
    except (ValueError,UnicodeDecodeError): raise RuntimeError("upstream returned invalid JSON") from None
def _url(base,params): return base+"?"+urllib.parse.urlencode(params)
def _limit(n):
    if not 1<=n<=LIMIT: raise RuntimeError("limit must be 1-50")
    return n
def _remote(cap,q,n):
    if cap=="gdelt":
        u=_url("https://api.gdeltproject.org/api/v2/doc/doc",{"query":q,"mode":"ArtList","format":"json","maxrecords":_limit(n),"sort":"HybridRel"})
        return "GDELT DOC API",u,_json(u).get("articles",[])
    if cap=="musicbrainz":
        u=_url("https://musicbrainz.org/ws/2/recording/",{"query":q,"fmt":"json","limit":_limit(n)})
        return "MusicBrainz recording search API",u,_json(u).get("recordings",[])
    if cap=="youtube":
        key=os.getenv("YOUTUBE_API_KEY")
        if not key: raise RuntimeError("set YOUTUBE_API_KEY for public YouTube video search")
        u=_url("https://youtube.googleapis.com/youtube/v3/search",{"part":"snippet","type":"video","q":q,"maxResults":_limit(n),"key":key,"safeSearch":"strict"})
        return "YouTube Data API v3",u.split("&key=")[0],_json(u).get("items",[])
    if cap in {"tmdb-movie","tmdb-tv"}:
        token=os.getenv("TMDB_READ_TOKEN")
        if not token: raise RuntimeError("set TMDB_READ_TOKEN for optional TMDB metadata search")
        kind="movie" if cap=="tmdb-movie" else "tv"
        u=_url("https://api.themoviedb.org/3/search/"+kind,{"query":q,"include_adult":"false","page":1})
        return "TMDB "+kind+" metadata API",u,_json(u,headers={"Authorization":"Bearer "+token,"Accept":"application/json"}).get("results",[])[:n]
    if cap=="meta-ads":
        token=os.getenv("META_AD_LIBRARY_TOKEN")
        if not token: raise RuntimeError("set META_AD_LIBRARY_TOKEN for read-only public Meta Ad Library queries")
        country=os.getenv("AOC_META_AD_COUNTRY","US").upper()
        if not re.fullmatch(r"[A-Z]{2}",country): raise RuntimeError("AOC_META_AD_COUNTRY must be a two-letter country code")
        fields="id,page_name,ad_creation_time,ad_creative_bodies,ad_creative_link_titles,ad_delivery_start_time,ad_delivery_stop_time,publisher_platforms"
        u=_url("https://graph.facebook.com/v27.0/ads_archive",{"search_terms":q,"ad_reached_countries":country,"ad_type":"ALL","fields":fields,"limit":_limit(n),"access_token":token})
        return "Meta Ad Library Ads Archive API",u.split("&access_token=")[0],_json(u).get("data",[])
    if cap=="hud":
        token=os.getenv("HUD_USER_API_KEY")
        if not token: raise RuntimeError("set HUD_USER_API_KEY for HUD Fair Market Rent data")
        state=q.strip().upper()
        if not re.fullmatch(r"[A-Z]{2}",state): raise RuntimeError("HUD Fair Market Rent query requires a two-letter US state code")
        year=os.getenv("AOC_HUD_YEAR","2026")
        u="https://www.huduser.gov/hudapi/public/fmr/statedata/"+state+"?"+urllib.parse.urlencode({"year":year})
        return "HUD USER Fair Market Rent API",u,_json(u,headers={"Authorization":"Bearer "+token})
    if cap=="bluesky":
        u=_url("https://public.api.bsky.app/xrpc/app.bsky.feed.searchPosts",{"q":q,"limit":_limit(n)})
        return "Bluesky public API",u,_json(u).get("posts",[])
    if cap=="matrix":
        host=os.getenv("AOC_MATRIX_HOMESERVER","https://matrix.org").rstrip("/")
        u=_url(host+"/_matrix/client/v3/publicRooms",{"limit":_limit(n)})
        rows=_json(u).get("chunk",[])
        return "Matrix public room directory",u,[x for x in rows if q.casefold() in (str(x.get("name",""))+" "+str(x.get("topic",""))).casefold()]
    if cap=="github":
        u=_url("https://api.github.com/search/repositories",{"q":q,"per_page":_limit(n),"sort":"updated"})
        return "GitHub REST API",u,_json(u,headers={"Accept":"application/vnd.github+json"}).get("items",[])
    if cap=="openalex":
        u=_url("https://api.openalex.org/works",{"search":q,"per-page":_limit(n)})
        return "OpenAlex API",u,_json(u).get("results",[])
    if cap=="openverse":
        u=_url("https://api.openverse.org/v1/images/",{"q":q,"page_size":_limit(n)})
        return "Openverse image API",u,_json(u).get("results",[])
    if cap=="openverse-audio":
        u=_url("https://api.openverse.org/v1/audio/",{"q":q,"page_size":_limit(n)})
        return "Openverse audio API",u,_json(u).get("results",[])
    if cap=="archive-video":
        u=_url("https://archive.org/advancedsearch.php",{"q":q+" AND mediatype:movies","fl[]":["identifier","title","date","mediatype"],"rows":_limit(n),"output":"json"})
        return "Internet Archive moving-image metadata",u,_json(u).get("response",{}).get("docs",[])
    if cap=="ckan":
        u=_url("https://catalog.data.gov/api/3/action/package_search",{"q":q,"rows":_limit(n)})
        return "Data.gov CKAN catalog API",u,_json(u).get("result",{}).get("results",[])
    if cap=="archive":
        u=_url("https://archive.org/advancedsearch.php",{"q":q,"fl[]":["identifier","title","mediatype","date"],"rows":_limit(n),"output":"json"})
        return "Internet Archive Advanced Search",u,_json(u).get("response",{}).get("docs",[])
    if cap=="wayback-cdx":
        parsed=urllib.parse.urlparse(q if "://" in q else "https://"+q)
        if parsed.scheme not in {"http","https"} or not parsed.hostname: raise RuntimeError("provide one public website URL for Wayback snapshot metadata")
        target=urllib.parse.urlunparse(parsed)
        u=_url("https://web.archive.org/cdx/search/cdx",{"url":target,"output":"json","filter":"statuscode:200","collapse":"digest","fl": "timestamp,original,statuscode,mimetype,digest","limit":_limit(n)})
        rows=_json(u)
        return "Internet Archive Wayback CDX API",u,rows[1:] if isinstance(rows,list) and rows else []
    if cap=="kev":
        u="https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
        rows=_json(u).get("vulnerabilities",[])
        return "CISA KEV public catalog",u,[x for x in rows if q.casefold() in json.dumps(x).casefold()][:n]
    if cap=="osv":
        body=json.dumps({"package":{"name":q,"ecosystem":"PyPI"}}).encode()
        u="https://api.osv.dev/v1/query"
        return "OSV vulnerability API",u,_json(u,body,{"Content-Type":"application/json"}).get("vulns",[])[:n]
    if cap=="sec":
        u="https://www.sec.gov/files/company_tickers.json"
        rows=list(_json(u,headers={"User-Agent":os.getenv("AOC_SEC_USER_AGENT",UA)}).values())
        return "SEC EDGAR issuer metadata",u,[x for x in rows if q.casefold() in (str(x.get("title",""))+" "+str(x.get("ticker",""))).casefold()][:n]
    if cap=="fdic":
        u=_url("https://banks.data.fdic.gov/api/institutions",{"filters":"NAME:"+q,"limit":_limit(n),"format":"json"})
        return "FDIC BankFind API",u,_json(u).get("data",[])
    if cap=="food":
        u=_url("https://world.openfoodfacts.org/cgi/search.pl",{"search_terms":q,"search_simple":1,"action":"process","json":1,"page_size":_limit(n)})
        return "Open Food Facts API",u,_json(u).get("products",[])
    if cap=="coingecko":
        u=_url("https://api.coingecko.com/api/v3/search",{"query":q})
        d=_json(u); return "CoinGecko search API",u,(d.get("coins",[])+d.get("nfts",[]))[:n]
    if cap=="wikidata":
        sparql="SELECT ?item ?itemLabel ?itemDescription WHERE {?item rdfs:label ?l FILTER(LANG(?l)='en' && CONTAINS(LCASE(?l),LCASE("+json.dumps(q)+"))). SERVICE wikibase:label {bd:serviceParam wikibase:language 'en'.}} LIMIT "+str(_limit(n))
        u=_url("https://query.wikidata.org/sparql",{"query":sparql,"format":"json"})
        return "Wikidata Query Service",u,_json(u,headers={"Accept":"application/sparql-results+json"}).get("results",{}).get("bindings",[])
    if cap=="factcheck":
        key=os.getenv("GOOGLE_FACTCHECK_API_KEY")
        if not key: raise RuntimeError("set GOOGLE_FACTCHECK_API_KEY for the optional Fact Check API")
        u=_url("https://factchecktools.googleapis.com/v1alpha1/claims:search",{"query":q,"pageSize":_limit(n),"key":key})
        return "Google Fact Check Tools API",u.split("&key=")[0],_json(u).get("claims",[])
    if cap=="openc":
        u=_url("https://api.open-contracting.org/1.1/releases/",{"q":q,"limit":_limit(n)})
        return "Open Contracting API",u,_json(u)
    if cap=="osm":
        p=[x.strip() for x in q.split(",")]
        if len(p)!=4: raise RuntimeError("map query requires south,west,north,east WGS84 bounding box")
        s,w,no,e=map(float,p)
        if not(-90<=s<no<=90 and -180<=w<e<=180): raise RuntimeError("invalid WGS84 bounding box")
        ql=f'[out:json][timeout:20];(node["amenity"]({s},{w},{no},{e});way["amenity"]({s},{w},{no},{e}););out center tags {_limit(n)};'
        u="https://overpass-api.de/api/interpreter"; body=urllib.parse.urlencode({"data":ql}).encode()
        return "OpenStreetMap Overpass API",u,_json(u,body,{"Content-Type":"application/x-www-form-urlencoded"}).get("elements",[])
    raise RuntimeError("unknown remote adapter")
def _is_number(value):
    try: float(value); return True
    except (TypeError,ValueError): return False

def _local(cap,q,n):
    if cap=="vega":
        p=Path(q).expanduser()
        if not p.is_file() or p.stat().st_size>MAX_BYTES: raise RuntimeError("provide a local CSV file up to 5 MiB")
        with p.open(encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
        cols=list(rows[0]) if rows else []
        if len(cols)<2: raise RuntimeError("Vega-Lite requires at least two CSV columns")
        values=rows[:500]
        numeric=all((not x.get(cols[1])) or _is_number(x.get(cols[1])) for x in values)
        return [{"$schema":"https://vega.github.io/schema/vega-lite/v5.json","description":"AOC local CSV visualization; review source and licensing before sharing.","data":{"values":values},"mark":"bar" if numeric else "point","encoding":{"x":{"field":cols[0],"type":"nominal"},"y":{"field":cols[1],"type":"quantitative" if numeric else "nominal"}}}]
    if cap=="workflow":
        p=Path(q).expanduser()
        if not p.is_file() or p.stat().st_size>MAX_BYTES: raise RuntimeError("provide a local declarative workflow JSON up to 5 MiB")
        spec=json.loads(p.read_text(encoding="utf-8"))
        steps=spec.get("steps",[]) if isinstance(spec,dict) else []
        if not isinstance(steps,list) or not 1<=len(steps)<=10: raise RuntimeError("workflow must contain 1-10 declarative steps")
        results=[]
        for step in steps:
            op=step.get("op") if isinstance(step,dict) else None
            target=(p.parent/str(step.get("path",""))).resolve() if isinstance(step,dict) else p
            if p.parent.resolve() not in target.parents and target!=p.parent.resolve(): raise RuntimeError("workflow input paths must remain inside the workflow directory")
            if op=="sha256" and target.is_file() and target.stat().st_size<=MAX_BYTES: results.append({"op":op,"path":target.name,"sha256":hashlib.sha256(target.read_bytes()).hexdigest()})
            elif op=="text-stats" and target.is_file() and target.stat().st_size<=MAX_BYTES:
                txt=target.read_text(encoding="utf-8",errors="replace"); words=re.findall(r"\\b[\\w'-]+\\b",txt.casefold()); results.append({"op":op,"path":target.name,"characters":len(txt),"words":len(words)})
            elif op=="csv-profile" and target.is_file() and target.stat().st_size<=MAX_BYTES:
                with target.open(encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
                results.append({"op":op,"path":target.name,"rows":len(rows),"columns":list(rows[0]) if rows else []})
            else: raise RuntimeError("unsupported workflow step or unreadable local input: "+str(op))
        return [{"workflow":p.name,"steps":results,"execution":"local declarative operations only"}]
    if cap=="file":
        p=Path(q).expanduser()
        if not p.is_file() or p.stat().st_size>MAX_BYTES: raise RuntimeError("provide one local file up to 5 MiB")
        b=p.read_bytes(); return [{"name":p.name,"bytes":len(b),"mime":mimetypes.guess_type(p.name)[0],"sha256":hashlib.sha256(b).hexdigest(),"note":"local-only; no upload"}]
    if cap=="text":
        t=Path(q).read_text(encoding="utf-8",errors="replace") if Path(q).is_file() else q
        words=re.findall(r"\b[\w'-]+\b",t.casefold())
        return [{"characters":len(t),"words":len(words),"unique_words":len(set(words)),"top_terms":Counter(x for x in words if len(x)>2).most_common(20),"sha256":hashlib.sha256(t.encode()).hexdigest()}]
    if cap=="csv":
        p=Path(q).expanduser()
        if not p.is_file() or p.stat().st_size>MAX_BYTES: raise RuntimeError("provide a local CSV up to 5 MiB")
        with p.open(encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
        cols=list(rows[0]) if rows else []
        return [{"file":p.name,"rows":len(rows),"columns":cols,"null_counts":{c:sum(not r.get(c) for r in rows) for c in cols},"distinct_counts":{c:len({r.get(c) for r in rows}) for c in cols}}]
    if cap=="password":
        classes=[r"[a-z]",r"[A-Z]",r"\d",r"[^A-Za-z0-9]"]; count=sum(bool(re.search(x,q)) for x in classes)
        pool=sum(v for p,v in zip(classes,[26,26,10,33]) if re.search(p,q))
        entropy=len(q)*math.log2(max(1,pool))
        return [{"length":len(q),"character_classes":count,"estimated_entropy_bits":round(entropy,1),"assessment":"weak" if len(q)<12 or count<3 else "review uniqueness"}]
    if cap=="redact":
        return [{"redacted":q[:2]+"…"+q[-2:] if len(q)>4 else "••••","sha256_prefix":hashlib.sha256(q.encode()).hexdigest()[:12]}]
    if cap=="aliases":
        vals=[x.strip() for x in q.split(",") if x.strip()]; norm=[re.sub(r"[^a-z0-9]","",x.casefold()) for x in vals]; c=Counter(norm)
        return [{"input_count":len(vals),"unique_normalized":len(c),"duplicate_groups":[{"normalized":k,"count":v} for k,v in c.items() if v>1],"scope":"only supplied local aliases; no identity resolution"}]
    if cap=="phone":
        x=re.sub(r"[\s().-]","",q); ok=bool(re.fullmatch(r"\+?[0-9]{7,15}",x))
        return [{"format_valid":ok,"digit_count":sum(z.isdigit() for z in x),"redacted":x[:3]+"••••"+x[-2:],"scope":"offline only; no subscriber lookup"}]
    if cap=="email":
        name,address=parseaddr(q); ok=bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+",address))
        return [{"display_name":name,"syntax_valid":ok,"domain":address.rsplit("@",1)[-1].lower() if ok else None,"scope":"no mailbox probing"}]
    if cap=="secrets":
        p=Path(q).expanduser()
        if not p.is_file() or p.stat().st_size>MAX_BYTES: raise RuntimeError("provide a local file you own up to 5 MiB")
        patterns={"private-key":r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----","token-assignment":r"(?i)(?:api[_-]?key|access[_-]?token|secret)\s*[:=]\s*['\"][^'\"]{8,}","cloud-token":r"\b(?:AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{20,})\b"}
        out=[]
        for i,line in enumerate(p.read_text(encoding="utf-8",errors="replace").splitlines(),1):
            for label,pat in patterns.items():
                if re.search(pat,line): out.append({"line":i,"type":label})
        return out[:n]
    if cap=="aggregate":
        p=Path(q).expanduser()
        if not p.is_file() or p.stat().st_size>MAX_BYTES: raise RuntimeError("provide a local CSV/JSON dataset you are authorized to analyze")
        raw=p.read_text(encoding="utf-8",errors="replace")
        try: rows=json.loads(raw)
        except ValueError: rows=list(csv.DictReader(raw.splitlines()))
        if not isinstance(rows,list): raise RuntimeError("dataset must be JSON array or CSV")
        c=Counter((str(x.get("time_bucket") or x.get("date","?"))[:16],str(x.get("content_hash") or x.get("text_hash",""))[:16]) for x in rows if isinstance(x,dict) and (x.get("content_hash") or x.get("text_hash")))
        return [{"time_bucket":k[0],"shared_content_fingerprint":k[1],"count":v} for k,v in c.items() if v>1][:n]
    if cap=="privacy": return [{"check":x,"status":"not_assessed"} for x in ["MFA and unique passwords","App permissions and location sharing","Third-party cookies","Browser and OS updates","Public profile minimization","Data broker opt-outs"]]
    if cap=="tools": return [{"tool":x,"path":shutil.which(x)} for x in ["qemu-system-aarch64","qemu-system-x86_64","virsh","VBoxManage","podman","docker"] if shutil.which(x)]
    if cap=="dns":
        import socket
        host=q.strip().rstrip(".")
        if not re.fullmatch(r"(?=.{1,253}$)[A-Za-z0-9.-]+",host): raise RuntimeError("provide a public hostname, not an IP range or URL")
        try: rows=sorted({x[4][0] for x in socket.getaddrinfo(host,None)})
        except OSError: rows=[]
        return [{"hostname":host,"resolved_addresses":rows,"note":"single DNS resolution only; no port scan or service probing"}]
    if cap=="image":
        p=Path(q).expanduser()
        if not p.is_file() or p.stat().st_size>MAX_BYTES: raise RuntimeError("provide one local image up to 5 MiB")
        b=p.read_bytes(); dims=None
        if b.startswith(b"\\x89PNG\\r\\n\\x1a\\n") and len(b)>=24: dims={"width":int.from_bytes(b[16:20],"big"),"height":int.from_bytes(b[20:24],"big")}
        elif b[:2]==b"\\xff\\xd8":
            i=2
            while i+9<len(b):
                if b[i]!=255: i+=1; continue
                marker=b[i+1]; size=int.from_bytes(b[i+2:i+4],"big")
                if marker in (192,193,194,195,197,198,199,201,202,203,205,206,207): dims={"height":int.from_bytes(b[i+5:i+7],"big"),"width":int.from_bytes(b[i+7:i+9],"big")}; break
                if size<2: break
                i+=2+size
        return [{"file":p.name,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"dimensions":dims,"note":"local non-biometric image metadata only"}]
    if cap=="web":
        u=urllib.parse.urlparse(q)
        if u.scheme!="https" or not u.hostname: raise RuntimeError("requires HTTPS URL for a domain you own or are authorized to assess")
        try:
            with urllib.request.urlopen(urllib.request.Request(q,headers={"User-Agent":UA},method="HEAD"),timeout=15) as r:
                allowed={"server","content-type","content-security-policy","strict-transport-security","x-content-type-options","x-frame-options","referrer-policy","permissions-policy"}
                return [{"status":r.status,"headers":{k:v for k,v in r.headers.items() if k.lower() in allowed}}]
        except Exception: raise RuntimeError("authorized HTTPS endpoint could not be inspected") from None
    if cap=="translation":
        key=os.getenv("DEEPL_AUTH_KEY")
        if not key: raise RuntimeError("set DEEPL_AUTH_KEY for optional DeepL translation")
        body=urllib.parse.urlencode({"text":q,"target_lang":os.getenv("AOC_TRANSLATE_TARGET","EN")}).encode()
        return _json("https://api-free.deepl.com/v2/translate",body,{"Authorization":"DeepL-Auth-Key "+key,"Content-Type":"application/x-www-form-urlencoded"}).get("translations",[])
    raise RuntimeError("local capability is not wired")
def run_sector(sector_id,query,limit=20):
    if sector_id not in CAP: raise RuntimeError("unknown sector: "+sector_id)
    if not query.strip(): raise RuntimeError("query/input cannot be empty")
    n=_limit(limit); cap=CAP[sector_id]
    if cap in {"file","text","csv","vega","workflow","password","redact","aliases","phone","email","secrets","aggregate","privacy","tools","web","dns","image","translation"}:
        provider="AOC local/optional adapter"; records=_local(cap,query,n); source=None
    else: provider,source,records=_remote(cap,query,n)
    return {"sector":sector_id,"provider":provider,"source_url":source,"collected_at":dt.datetime.now(dt.timezone.utc).isoformat(),
            "provenance":{"method":"read-only public API or local user-supplied processing","query_sha256":hashlib.sha256(query.encode()).hexdigest(),"limit":n},
            "records":records}
def list_sectors():
    return [{"id":k,"capability":v,"distribution":"restricted" if k in RESTRICTED else "public"} for k,v in CAP.items()]
def emit(data,output=None):
    value=json.dumps(data,ensure_ascii=False,indent=2,default=str)
    if output: Path(output).write_text(value+"\n",encoding="utf-8")
    else: print(value)
    return 0
