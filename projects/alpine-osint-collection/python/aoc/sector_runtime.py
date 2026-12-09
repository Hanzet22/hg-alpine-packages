"""Executable OSINT sector runtime. Public-source requests are read-only and bounded;
restricted sectors expose local privacy/defensive processing only."""
from __future__ import annotations
import base64, csv, datetime as dt, gzip, hashlib, html, ipaddress, io, json, math, mimetypes, os, re, shutil, socket, urllib.error, urllib.parse, urllib.request
from collections import Counter
from email.utils import parseaddr
from pathlib import Path

UA="Alpine-OSINT-Collection/0.8.0 (+https://github.com/Hanzet22/hg-alpine-packages)"
LIMIT=50
MAX_BYTES=5*1024*1024
RESTRICTED={"passwords","ids","nicknames","phone-numbers","contact-and-leak-search","sock-puppets","device-identifiers"}
CAP={
"maps-geolocation-transport":"osm","social-media":"bluesky","messengers":"matrix","domain-ip-links":"domain-intel",
"text-analysis":"text","audio":"musicbrainz","video":"youtube","image-search":"openverse","image-analysis":"image",
"cryptocurrency":"coingecko","code":"github","search-engines":"commoncrawl","iot":"kev","archives":"wayback-cdx",
"fact-checking":"factcheck","datasets":"ckan","science":"crossref","passwords":"password","emails":"email",
"ids":"redact","nicknames":"aliases","phone-numbers":"phone","contact-and-leak-search":"secrets",
"sock-puppets":"aggregate","language-translation":"translation","noosint":"privacy","visualization":"vega",
"web-capture":"wayback-cdx","automation":"workflow","browser-analysis":"web","files":"file","device-identifiers":"redact",
"nft":"coingecko","trends-news":"gdelt","apps-programs":"github","real-estate":"housing",
"company-intelligence":"sec","advertising-intelligence":"meta-ads","bank-intelligence":"fdic","brand-trademark":"brand-trademark",
"tender-shipment":"openc","commerce":"food","movies":"tmdb-movie","streaming":"tmdb-watch","tv-radio":"radio-browser",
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

def _domain_intel(query):
    raw=query.strip().rstrip(".")
    try:
        address=ipaddress.ip_address(raw)
        if not address.is_global: raise RuntimeError("only globally routable public IP addresses are accepted")
        kind="ip"; target=str(address)
        rdap_url="https://rdap.org/ip/"+urllib.parse.quote(target,safe=":")
    except ValueError:
        try: target=raw.encode("idna").decode("ascii").lower()
        except UnicodeError: raise RuntimeError("provide one valid public domain name or public IP address") from None
        labels=target.split(".")
        if len(labels)<2 or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",x) for x in labels):
            raise RuntimeError("provide one public domain name, not a URL, range, or local hostname")
        if target.endswith((".local",".localhost",".internal")):
            raise RuntimeError("local and internal hostnames are not supported")
        kind="domain"; rdap_url="https://rdap.org/domain/"+urllib.parse.quote(target,safe=".-")
    rdap={}
    try:
        data=_json(rdap_url,headers={"Accept":"application/rdap+json"})
        keep=("objectClassName","handle","ldhName","name","type","country","startAddress","endAddress","ipVersion","status")
        rdap={k:data[k] for k in keep if k in data}
        rdap["events"]=[{"eventAction":x.get("eventAction"),"eventDate":x.get("eventDate")} for x in data.get("events",[]) if isinstance(x,dict)]
        rdap["nameservers"]=[x.get("ldhName") for x in data.get("nameservers",[]) if isinstance(x,dict) and x.get("ldhName")]
    except RuntimeError as exc:
        rdap={"unavailable":str(exc)}
    dns={}
    if kind=="domain":
        for record_type in ("A","AAAA","MX","NS","CAA"):
            url=_url("https://cloudflare-dns.com/dns-query",{"name":target,"type":record_type})
            try:
                payload=_json(url,headers={"Accept":"application/dns-json"})
                answers=[]
                for item in payload.get("Answer",[]):
                    value=str(item.get("data","")).strip()
                    if record_type in ("A","AAAA"):
                        try:
                            ip=ipaddress.ip_address(value)
                            if ip.is_global: answers.append(str(ip))
                        except ValueError: continue
                    elif value: answers.append(value)
                dns[record_type]=answers
            except RuntimeError:
                dns[record_type]=[]
    return [{"target":target,"target_type":kind,"rdap":rdap,"dns":dns,
             "scope":"public registration and DNS metadata only; no port scanning, service probing, contact harvesting, or private-address enumeration"}]

def _nvd_search(query,n):
    selector,term=query.split(":",1)
    term=term.strip()
    if not term: raise RuntimeError("provide terms after nvd: or one or more CVE IDs after cve:")
    params={"resultsPerPage":_limit(n)}
    if selector.lower()=="cve":
        ids=[item.strip().upper() for item in term.split(",") if item.strip()]
        if not 1<=len(ids)<=20 or any(not re.fullmatch(r"CVE-[0-9]{4}-[0-9]{4,}",item) for item in ids):
            raise RuntimeError("use cve:CVE-YYYY-NNNN or a comma-separated list of up to 20 CVE IDs")
        params["cveIds"]=",".join(ids)
    else:
        params["keywordSearch"]=term
    url=_url("https://services.nvd.nist.gov/rest/json/cves/2.0",params)
    headers={}
    api_key=os.getenv("NVD_API_KEY")
    if api_key: headers["apiKey"]=api_key
    payload=_json(url,headers=headers)
    rows=[]
    for wrapper in payload.get("vulnerabilities",[])[:n]:
        cve=wrapper.get("cve",{}) if isinstance(wrapper,dict) else {}
        descriptions=cve.get("descriptions",[])
        description=next((x.get("value") for x in descriptions if isinstance(x,dict) and x.get("lang")=="en"),None)
        metrics=[]
        for key in ("cvssMetricV40","cvssMetricV31","cvssMetricV30","cvssMetricV2"):
            for metric in cve.get("metrics",{}).get(key,[])[:2]:
                data=metric.get("cvssData",{}) if isinstance(metric,dict) else {}
                metrics.append({"version":data.get("version"),"source":metric.get("source"),"type":metric.get("type"),"base_score":data.get("baseScore"),"base_severity":data.get("baseSeverity") or metric.get("baseSeverity"),"vector":data.get("vectorString")})
        weaknesses=[]
        for weakness in cve.get("weaknesses",[]):
            if not isinstance(weakness,dict): continue
            for item in weakness.get("description",[]):
                if isinstance(item,dict) and item.get("value"): weaknesses.append(item["value"])
        rows.append({"cve_id":cve.get("id"),"published":cve.get("published"),"last_modified":cve.get("lastModified"),"vulnerability_status":cve.get("vulnStatus"),"description":description[:1800] if isinstance(description,str) else None,"cvss":metrics,"weaknesses":sorted(set(weaknesses))})
    return "NIST National Vulnerability Database API 2.0",url,rows

def _spdx_search(query,n):
    term=query.strip()
    if not term: raise RuntimeError("use spdx:LICENSE_ID_OR_NAME")
    url="https://spdx.org/licenses/licenses.json"
    payload=_json(url)
    licenses=payload.get("licenses",[]) if isinstance(payload,dict) else []
    needle=term.casefold()
    matches=[]
    for item in licenses:
        if not isinstance(item,dict): continue
        license_id=str(item.get("licenseId",""))
        name=str(item.get("name",""))
        if needle not in license_id.casefold() and needle not in name.casefold(): continue
        matches.append({key:item[key] for key in ("licenseId","name","isDeprecatedLicenseId","isOsiApproved","reference","detailsUrl","seeAlso") if key in item})
    matches.sort(key=lambda row:(row.get("licenseId","").casefold()!=needle,row.get("licenseId","").casefold()))
    return "SPDX License List JSON",url,{"license_list_version":payload.get("licenseListVersion"),"total_licenses":len(licenses),"match_count":len(matches),"results":matches[:_limit(n)],"note":"license identifiers and summary metadata only; this does not determine legal compatibility or replace review of the full license text"}
 
def _scorecard_lookup(query):
    match=re.fullmatch(r"([A-Za-z0-9_.-]{1,100})/([A-Za-z0-9_.-]{1,100})",query.strip())
    if not match: raise RuntimeError("use scorecard:OWNER/REPOSITORY for a public GitHub repository")
    owner,repo=match.groups()
    if owner in {".",".."} or repo in {".",".."}:
        raise RuntimeError("provide a valid GitHub owner/repository pair")
    url="https://api.scorecard.dev/projects/"+urllib.parse.quote("github.com/"+owner+"/"+repo,safe="/.")
    payload=_json(url)
    if not isinstance(payload,dict): raise RuntimeError("OpenSSF Scorecard returned an unexpected response")
    project=payload.get("repo",{}) if isinstance(payload.get("repo"),dict) else {}
    scorecard=payload.get("scorecard",{}) if isinstance(payload.get("scorecard"),dict) else {}
    checks=[]
    for item in payload.get("checks",[]) if isinstance(payload.get("checks"),list) else []:
        if not isinstance(item,dict): continue
        documentation=item.get("documentation",{}) if isinstance(item.get("documentation"),dict) else {}
        checks.append({key:item[key] for key in ("name","score","reason","details") if key in item} | {"documentation":{key:documentation[key] for key in ("url","short") if key in documentation}})
    return "OpenSSF Scorecard public results API",url,[{"repository":project.get("name"),"analyzed_commit":project.get("commit"),"scan_date":payload.get("date"),"scorecard_version":scorecard.get("version"),"scorecard_engine_commit":scorecard.get("commit"),"aggregate_score":payload.get("score"),"checks":checks,"interpretation":"heuristic supply-chain signals, not a security verdict; weekly public scans omit selected cost-intensive checks"}]

def _census_search(query,n):
    fields=query.split("|")
    if len(fields) not in (3,4): raise RuntimeError("use census:DATASET|VARIABLES|FOR[,IN]")
    dataset,variables,geography=fields[:3]
    if not re.fullmatch(r"[0-9]{4}/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)?",dataset) or ".." in dataset:
        raise RuntimeError("Census dataset must be a year/dataset path such as 2023/acs/acs5")
    vars_list=[x.strip() for x in variables.split(",") if x.strip()]
    if not 1<=len(vars_list)<=50 or any(not re.fullmatch(r"[A-Za-z0-9_]+",x) for x in vars_list):
        raise RuntimeError("Census query requires 1 to 50 variable names")
    if not re.fullmatch(r"[A-Za-z0-9_]+:[A-Za-z0-9_*,.-]+",geography.strip()):
        raise RuntimeError("Census geography must use a safe FOR predicate such as state:* or county:001")
    params={"get":",".join(vars_list),"for":geography.strip()}
    if len(fields)==4 and fields[3].strip():
        if not re.fullmatch(r"[A-Za-z0-9_]+:[A-Za-z0-9_*,.-]+",fields[3].strip()):
            raise RuntimeError("Census IN predicate must use a geography code such as state:06")
        params["in"]=fields[3].strip()
    source=_url("https://api.census.gov/data/"+dataset,params)
    request_params=dict(params)
    api_key=os.getenv("CENSUS_API_KEY","").strip()
    if api_key: request_params["key"]=api_key
    payload=_json(_url("https://api.census.gov/data/"+dataset,request_params))
    if not isinstance(payload,list) or not payload or not isinstance(payload[0],list):
        raise RuntimeError("Census API returned an unexpected tabular response")
    return "U.S. Census Bureau Data API",source,{"columns":payload[0],"rows":payload[1:_limit(n)+1],"row_count":len(payload)-1,"note":"aggregate statistical data only; no individual records are queried"}

def _fema_search(query,n):
    parts=query.split(":")
    params={"$top":_limit(n),"$orderby":"declarationDate desc"}
    if len(parts)==1 and parts[0].lower()=="disasters":
        pass
    elif len(parts)==2 and parts[0].lower()=="state":
        state=parts[1].strip().upper()
        if not re.fullmatch(r"[A-Z]{2}",state): raise RuntimeError("use fema:state:US_STATE_CODE")
        params["$filter"]="state eq '"+state+"'"
    elif len(parts)==2 and parts[0].lower()=="number":
        number=parts[1].strip()
        if not re.fullmatch(r"[0-9]{1,6}",number): raise RuntimeError("use fema:number:DISASTER_NUMBER")
        params["$filter"]="disasterNumber eq "+number
    else:
        raise RuntimeError("use fema:disasters, fema:state:US_STATE_CODE, or fema:number:DISASTER_NUMBER")
    url=_url("https://www.fema.gov/api/open/v2/DisasterDeclarationsSummaries",params)
    payload=_json(url)
    rows=payload.get("DisasterDeclarationsSummaries",[]) if isinstance(payload,dict) else []
    return "OpenFEMA Disaster Declarations API",url,{"metadata":payload.get("metadata",{}) if isinstance(payload,dict) else {},"disasters":rows[:n],"count":len(rows),"note":"public disaster declaration summaries only; survivor and household records are not queried"}

def _gbif_taxon(query,n):
    if query.lower().startswith("search:"):
        term=query.split(":",1)[1].strip()
        if not term: raise RuntimeError("use gbif:search:SCIENTIFIC_OR_COMMON_NAME")
        url=_url("https://api.gbif.org/v2/taxon/search",{"q":term,"limit":_limit(n)})
        payload=_json(url,headers={"Accept":"application/json"})
        results=payload.get("results",[]) if isinstance(payload,dict) else []
        fields=("key","scientificName","canonicalName","authorship","rank","status","parentKey","kingdom","phylum","class","order","family","genus","species","vernacularName","datasetKey","datasetTitle")
        rows=[{k:item[k] for k in fields if k in item} for item in results[:n] if isinstance(item,dict)]
        return "GBIF Taxon API v2",url,{"count":payload.get("count"),"results":rows,"note":"taxonomy metadata only; occurrence coordinates and sensitive-species locations are not requested"}
    if query.lower().startswith("match:"):
        name=query.split(":",1)[1].strip()
        if not name: raise RuntimeError("use gbif:match:SCIENTIFIC_NAME")
        url=_url("https://api.gbif.org/v2/taxon/match",{"scientificName":name})
        payload=_json(url,headers={"Accept":"application/json"})
        usage=payload.get("usage",payload) if isinstance(payload,dict) else {}
        fields=("key","scientificName","canonicalName","authorship","rank","status","parentKey","kingdom","phylum","class","order","family","genus","species","vernacularName","datasetKey","datasetTitle")
        row={k:usage[k] for k in fields if k in usage} if isinstance(usage,dict) else {}
        return "GBIF Taxon API v2",url,{"match":row,"confidence":payload.get("confidence"),"note":"taxonomy match only; no occurrence records or location coordinates are requested"}
    raise RuntimeError("use gbif:search:QUERY or gbif:match:SCIENTIFIC_NAME")



def _usgs_water_catalog(query,n):
    selector=query.strip()
    if selector.lower().startswith("collection:"):
        collection=selector.split(":",1)[1].strip()
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}",collection):
            raise RuntimeError("USGS Water collection ID must be a simple identifier from usgs-water:collections")
        url="https://api.waterdata.usgs.gov/ogcapi/v1/collections/"+urllib.parse.quote(collection,safe="-_")
        payload=_json(url+"?f=json")
        return "USGS Water Data OGC API",url,{"collection":{key:payload[key] for key in ("id","title","description","keywords","extent","itemType","crs","storageCRS","links") if key in payload},"note":"collection metadata only; no monitoring-site or observation records are queried"}
    if selector.lower()=="collections":
        term=""
    elif selector.lower().startswith("collections:"):
        term=selector.split(":",1)[1].strip().casefold()
    else:
        raise RuntimeError("use usgs-water:collections[:SEARCH_TERM] or usgs-water:collection:COLLECTION_ID")
    url="https://api.waterdata.usgs.gov/ogcapi/v1/collections?f=json"
    payload=_json(url)
    collections=payload.get("collections",[]) if isinstance(payload,dict) else []
    output=[]
    for item in collections:
        if not isinstance(item,dict): continue
        if term and term not in " ".join(str(item.get(key,"")) for key in ("id","title","description","keywords")).casefold():
            continue
        output.append({key:item[key] for key in ("id","title","description","keywords","extent","itemType","crs","storageCRS") if key in item})
    return "USGS Water Data OGC API",url,{"count":len(output),"collections":output[:_limit(n)],"note":"public water-data collection catalogue only; no site-level or observation data are queried"}

def _eonet_search(query,n):
    selector=query.strip()
    if not selector:
        raise RuntimeError("use eonet:open, eonet:closed, eonet:all, eonet:categories, eonet:sources, or eonet:category:CATEGORY_ID[|days=N]")
    if selector.lower() in {"categories","sources"}:
        endpoint=selector.lower()
        url="https://eonet.gsfc.nasa.gov/api/v3/"+endpoint
        payload=_json(url)
        key="categories" if endpoint=="categories" else "sources"
        rows=payload.get(key,[]) if isinstance(payload,dict) else []
        return "NASA Earth Observatory Natural Event Tracker API v3",url,{"count":len(rows),"results":rows[:_limit(n)],"note":"public natural-event taxonomy/source metadata only"}
    parts,sep,options=selector.partition("|")
    parts=parts.split(":")
    if len(parts)==1 and parts[0].lower() in {"open","closed","all"}:
        status=parts[0].lower()
        category=None
    elif len(parts)==2 and parts[0].lower()=="category":
        status="open"
        category=parts[1].strip()
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}",category):
            raise RuntimeError("EONET category must be one category ID from eonet:categories")
    else:
        raise RuntimeError("use eonet:open, eonet:closed, eonet:all, or eonet:category:CATEGORY_ID")
    params={"status":status,"limit":_limit(n)}
    if category: params["category"]=category
    if sep:
        for item in options.split("&"):
            key,equals,value=item.partition("=")
            if not equals or key!="days" or not value.isdigit() or not 1<=int(value)<=365:
                raise RuntimeError("EONET options support only days=1..365, e.g. eonet:open|days=30")
            params["days"]=int(value)
    url=_url("https://eonet.gsfc.nasa.gov/api/v3/events",params)
    payload=_json(url)
    events=payload.get("events",[]) if isinstance(payload,dict) else []
    output=[]
    for event in events[:n]:
        if not isinstance(event,dict): continue
        row={key:event[key] for key in ("id","title","description","link","closed","categories","sources") if key in event}
        geometries=[]
        for geometry in event.get("geometry",[])[:5] if isinstance(event.get("geometry"),list) else []:
            if not isinstance(geometry,dict): continue
            geometries.append({key:geometry[key] for key in ("date","type","coordinates","magnitudeValue","magnitudeUnit","magnitudeDescription") if key in geometry})
        row["geometry"]=geometries
        output.append(row)
    return "NASA Earth Observatory Natural Event Tracker API v3",url,{"title":payload.get("title"),"description":payload.get("description"),"count":len(events),"events":output,"note":"curated public natural-event metadata; geometry is source-reported and may not represent exact event boundaries or current conditions"}

def _govinfo_search(query,n):
    term=query.strip()
    if not term: raise RuntimeError("provide search terms after govinfo:")
    key=os.getenv("GOVINFO_API_KEY","").strip()
    if not key: raise RuntimeError("set GOVINFO_API_KEY for GovInfo public document search")
    url="https://api.govinfo.gov/search"
    body=json.dumps({"query":term,"pageSize":str(_limit(n)),"offsetMark":"*","sorts":[{"field":"score","sortOrder":"DESC"}],"resultLevel":"package"}).encode()
    payload=_json(url,body,{"Content-Type":"application/json","X-Api-Key":key})
    results=payload.get("results",[]) if isinstance(payload,dict) else []
    fields=("title","collectionCode","packageId","granuleId","dateIssued","lastModified","branch","docClass","congress","governmentAuthor","download","content","summary","relatedLink")
    rows=[{k:item[k] for k in fields if k in item} for item in results[:n] if isinstance(item,dict)]
    return "GovInfo API Search Service",url,{"count":payload.get("count"),"results":rows,"offset_mark":payload.get("offsetMark"),"note":"public government publication metadata and links only"}

def _tika_local_metadata(path):
    p=Path(path).expanduser()
    if not p.is_file() or p.stat().st_size>MAX_BYTES:
        raise RuntimeError("Apache Tika accepts one local file up to 5 MiB")
    base=os.getenv("AOC_TIKA_URL","http://127.0.0.1:9998").strip().rstrip("/")
    parsed=urllib.parse.urlsplit(base)
    host=(parsed.hostname or "").lower()
    try:
        loopback=host=="localhost" or ipaddress.ip_address(host).is_loopback
    except ValueError:
        loopback=False
    if parsed.scheme!="http" or not loopback or parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path not in ("","/"):
        raise RuntimeError("AOC_TIKA_URL must be an HTTP loopback URL such as http://127.0.0.1:9998")
    with p.open("rb") as source_file:
        raw=source_file.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES: raise RuntimeError("Apache Tika accepts one local file up to 5 MiB")
    content_type=mimetypes.guess_type(p.name)[0] or "application/octet-stream"
    try:
        metadata=_local_json(base+"/meta",{"User-Agent":UA,"Accept":"application/json","Content-Type":content_type,"Content-Disposition":"attachment; filename="+re.sub(r"[^A-Za-z0-9._-]","_",p.name)[:180]},data=raw,method="PUT")
    except RuntimeError as exc:
        raise RuntimeError("local Apache Tika request failed: "+str(exc)) from None
    if not isinstance(metadata,dict):
        raise RuntimeError("Apache Tika returned an unexpected metadata structure")
    allowed=("Content-Type","Content-Length","X-TIKA:Parsed-By","X-TIKA:Parsed-By-Full-Set","pdf:PDFVersion","pdf:encrypted","xmpTPg:NPages","Page-Count","meta:page-count","dc:format")
    safe={}
    for key in allowed:
        value=metadata.get(key)
        if value is not None:
            if isinstance(value,list): safe[key]=[str(v)[:300] for v in value[:10]]
            else: safe[key]=str(value)[:500]
    return [{"name":p.name,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"tika_server":"loopback","metadata":safe,"note":"local Apache Tika metadata-only parsing; author, creator, GPS, comments, embedded content and personal identity fields are excluded"}]

def _duckdb_csv_profile(filename):
    p=Path(filename).expanduser()
    if not p.is_file() or p.stat().st_size>MAX_BYTES:
        raise RuntimeError("DuckDB profiling accepts one local CSV up to 5 MiB")
    if re.search(r"[*?\[\]]",str(p.resolve())):
        raise RuntimeError("DuckDB CSV profiling does not accept glob patterns; provide one exact local file")
    try:
        import duckdb
    except ImportError:
        raise RuntimeError("install the optional DuckDB Python package to use duckdb:/path/to/file.csv") from None
    con=None
    try:
        con=duckdb.connect(database=":memory:",config={"memory_limit":"256MB","threads":"2"})
        safe_path=str(p.resolve()).replace("'","''")
        con.execute("CREATE TEMP TABLE aoc_input AS SELECT * FROM read_csv_auto('"+safe_path+"', header=true)")
        schema=con.execute("DESCRIBE aoc_input").fetchall()
        row_count=con.execute("SELECT COUNT(*) FROM aoc_input").fetchone()[0]
        columns=[]
        for name,kind,*_ in schema[:200]:
            identifier='"'+str(name).replace('"','""')+'"'
            stats=con.execute("SELECT COUNT("+identifier+"), COUNT(DISTINCT "+identifier+") FROM aoc_input").fetchone()
            item={"column":str(name)[:160],"duckdb_type":str(kind)[:80],"nonempty":stats[0],"nulls":max(0,row_count-stats[0]),"distinct_values":stats[1]}
            if re.match(r"^(TINYINT|SMALLINT|INTEGER|BIGINT|HUGEINT|UTINYINT|USMALLINT|UINTEGER|UBIGINT|FLOAT|DOUBLE|DECIMAL)",str(kind).upper()):
                numeric=con.execute("SELECT MIN("+identifier+"), MAX("+identifier+"), AVG("+identifier+"), MEDIAN("+identifier+") FROM aoc_input").fetchone()
                item["numeric_summary"]={"min":numeric[0],"max":numeric[1],"mean":round(float(numeric[2]),8) if numeric[2] is not None else None,"median":numeric[3]}
            columns.append(item)
        return [{"file":p.name,"bytes":p.stat().st_size,"engine":"DuckDB in-memory","rows":row_count,"column_count":len(schema),"columns_truncated":len(schema)>200,"column_profiles":columns,"privacy_note":"aggregate column statistics only; raw rows and text values are never returned or persisted"}]
    except RuntimeError:
        raise
    except Exception as exc:
        raise RuntimeError("DuckDB could not profile the supplied CSV: "+type(exc).__name__) from None
    finally:
        if con is not None: con.close()

def _findtender(query,n):
    spec=query.strip()
    if not spec: raise RuntimeError("use findtender:feed, findtender:stage:STAGE, findtender:updated:FROM|TO[|STAGE], findtender:notice:NNNNNN-YYYY, or findtender:ocid:OCID")
    base="https://www.find-tender.service.gov.uk/api/1.0/ocdsReleasePackages"
    params={"limit":_limit(n)}
    exact=False
    if spec.lower()=="feed":
        pass
    elif spec.lower().startswith("stage:"):
        stage=spec.split(":",1)[1].strip().lower()
        if stage not in {"planning","tender","award"}: raise RuntimeError("Find a Tender stage must be planning, tender, or award")
        params["stages"]=stage
    elif spec.lower().startswith("updated:"):
        fields=spec.split(":",1)[1].split("|")
        if len(fields) not in (2,3): raise RuntimeError("use updated:YYYY-MM-DDTHH:MM:SS|YYYY-MM-DDTHH:MM:SS[|STAGE]")
        start,end=(x.strip() for x in fields[:2])
        try:
            first=dt.datetime.strptime(start,"%Y-%m-%dT%H:%M:%S")
            last=dt.datetime.strptime(end,"%Y-%m-%dT%H:%M:%S")
        except ValueError: raise RuntimeError("Find a Tender update dates must use YYYY-MM-DDTHH:MM:SS") from None
        if last<first: raise RuntimeError("updatedTo must not precede updatedFrom")
        params.update({"updatedFrom":start,"updatedTo":end})
        if len(fields)==3 and fields[2].strip():
            stage=fields[2].strip().lower()
            if stage not in {"planning","tender","award"}: raise RuntimeError("Find a Tender stage must be planning, tender, or award")
            params["stages"]=stage
    elif spec.lower().startswith("notice:"):
        notice=spec.split(":",1)[1].strip()
        if not re.fullmatch(r"[0-9]{6}-(?:19|20)[0-9]{2}",notice): raise RuntimeError("notice ID must use NNNNNN-YYYY")
        base+="/"+notice
        exact=True
    elif spec.lower().startswith("ocid:"):
        ocid=spec.split(":",1)[1].strip()
        if not re.fullmatch(r"ocds-[a-z0-9-]{6,120}",ocid): raise RuntimeError("provide one valid public OCDS procurement process ID")
        base+="/"+ocid
        exact=True
    else:
        raise RuntimeError("unsupported Find a Tender selector; use feed, stage, updated, notice, or ocid")
    url=_url(base,params) if not exact else base
    payload=_json(url,headers={"Accept":"application/json"})
    releases=payload.get("releases",[]) if isinstance(payload,dict) else []
    notices=[]
    for release in releases[:n]:
        if not isinstance(release,dict): continue
        tender=release.get("tender",{}) if isinstance(release.get("tender"),dict) else {}
        classification=tender.get("classification",{}) if isinstance(tender.get("classification"),dict) else {}
        buyer=release.get("buyer",{}) if isinstance(release.get("buyer"),dict) else {}
        value=tender.get("value",{}) if isinstance(tender.get("value"),dict) else {}
        notices.append({"ocid":release.get("ocid"),"release_id":release.get("id"),"date":release.get("date"),"stage":release.get("tag"),"title":tender.get("title"),"description":str(tender.get("description") or "")[:1200],"status":tender.get("status"),"procurement_category":tender.get("mainProcurementCategory"),"classification":{"scheme":classification.get("scheme"),"id":classification.get("id"),"description":classification.get("description")},"value":{"amount":value.get("amount"),"currency":value.get("currency")},"buyer":str(buyer.get("name") or "")[:300]})
    links=payload.get("links",{}) if isinstance(payload,dict) else {}
    return "UK Find a Tender OCDS Release Package API",url,{"license":payload.get("license") if isinstance(payload,dict) else None,"published_date":payload.get("publishedDate") if isinstance(payload,dict) else None,"release_count":len(releases),"notices":notices,"next_page":links.get("next") if isinstance(links,dict) else None,"note":"public UK procurement notices only; bounded OCDS release-package results; no private submission or supplier account data"}

def _n8n_readonly(query,n):
    key=os.getenv("N8N_API_KEY",os.getenv("AOC_N8N_API_KEY","")).strip()
    if not key: raise RuntimeError("set N8N_API_KEY for read-only access to your own n8n instance")
    base=os.getenv("AOC_N8N_URL","http://127.0.0.1:5678").strip().rstrip("/")
    parsed=urllib.parse.urlsplit(base)
    host=(parsed.hostname or "").lower()
    try:
        loopback=host=="localhost" or ipaddress.ip_address(host).is_loopback
    except ValueError:
        loopback=False
    if parsed.scheme!="http" or not loopback or parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path not in ("","/"):
        raise RuntimeError("AOC_N8N_URL must be an HTTP loopback URL such as http://127.0.0.1:5678")
    selector=query.strip().lower()
    headers={"X-N8N-API-KEY":key,"Accept":"application/json"}
    if selector=="workflows":
        url=_url(base+"/api/v1/workflows",{"limit":_limit(n)})
        payload=_local_json(url,headers=headers)
        rows=payload.get("data",[]) if isinstance(payload,dict) else []
        fields=("id","name","active","createdAt","updatedAt")
        return "n8n local read-only API",url,{"workflows":[{k:item[k] for k in fields if k in item} for item in rows[:n] if isinstance(item,dict)],"next_cursor":payload.get("nextCursor") if isinstance(payload,dict) else None,"note":"workflow metadata only; nodes, credentials, secrets and execution payloads are never retrieved"}
    if selector.startswith("executions"):
        parts=selector.split(":")
        if len(parts)>2 or (len(parts)==2 and parts[1] not in {"success","error","waiting","running","canceled","crashed","new"}):
            raise RuntimeError("use n8n:executions or n8n:executions:STATUS")
        params={"limit":_limit(n),"includeData":"false"}
        if len(parts)==2: params["status"]=parts[1]
        url=_url(base+"/api/v1/executions",params)
        payload=_local_json(url,headers=headers)
        rows=payload.get("data",[]) if isinstance(payload,dict) else []
        fields=("id","finished","mode","retryOf","startedAt","stoppedAt","workflowId","status")
        return "n8n local read-only API",url,{"executions":[{k:item[k] for k in fields if k in item} for item in rows[:n] if isinstance(item,dict)],"next_cursor":payload.get("nextCursor") if isinstance(payload,dict) else None,"note":"execution metadata only; includeData=false; no execution data, node payloads or credentials are retrieved"}
    raise RuntimeError("use n8n:workflows, n8n:executions, or n8n:executions:STATUS")

def _arrow_convert(spec):
    parts=spec.split("|")
    if len(parts)!=2: raise RuntimeError("use arrow:/path/to/input.csv|/path/to/output.arrow")
    source=Path(parts[0].strip()).expanduser()
    target=Path(parts[1].strip()).expanduser()
    if not source.is_file() or source.stat().st_size>MAX_BYTES:
        raise RuntimeError("Arrow conversion accepts one local CSV up to 5 MiB")
    if source.resolve().parent!=target.parent.resolve() or target.suffix.lower()!=".arrow" or target.exists() or target.is_symlink():
        raise RuntimeError("Arrow output must be a new .arrow file in the same directory as the input; existing files are never overwritten")
    try:
        import pyarrow as pa
        import pyarrow.csv as pacsv
    except ImportError:
        raise RuntimeError("install the optional PyArrow package to use arrow:INPUT.csv|OUTPUT.arrow") from None
    try:
        source_bytes=source.read_bytes()
        if len(source_bytes)>MAX_BYTES: raise RuntimeError("Arrow conversion accepts one local CSV up to 5 MiB")
        table=pacsv.read_csv(pa.BufferReader(source_bytes))
        if table.num_columns>200 or table.num_rows>1000000:
            raise RuntimeError("Arrow conversion is limited to 200 columns and 1,000,000 rows")
        with pa.OSFile(str(target.resolve()),"wb") as sink:
            with pa.ipc.new_file(sink,table.schema) as writer:
                writer.write_table(table)
        size=target.stat().st_size
        if size>25*1024*1024:
            target.unlink(missing_ok=True)
            raise RuntimeError("Arrow IPC output exceeds the 25 MiB output limit")
        return [{"input":source.name,"output":target.name,"format":"Arrow IPC file","rows":table.num_rows,"columns":table.num_columns,"schema":[{"name":field.name,"type":str(field.type)} for field in list(table.schema)[:200]],"output_bytes":size,"output_sha256":hashlib.sha256(target.read_bytes()).hexdigest(),"note":"local CSV-to-Arrow conversion; no upload, no overwrite, and output is created beside the input"}]
    except RuntimeError:
        raise
    except Exception as exc:
        if target.exists(): target.unlink(missing_ok=True)
        raise RuntimeError("PyArrow could not convert the supplied CSV: "+type(exc).__name__) from None

def _google_sentiment(text):
    key=os.getenv("GOOGLE_CLOUD_LANGUAGE_API_KEY","").strip()
    if not key: raise RuntimeError("set GOOGLE_CLOUD_LANGUAGE_API_KEY for optional Google Cloud Natural Language sentiment analysis")
    content=text.strip()
    if not content: raise RuntimeError("provide non-empty text after google-nlp:")
    if len(content.encode("utf-8"))>10000: raise RuntimeError("Google sentiment adapter is limited to 10,000 UTF-8 bytes per request")
    if re.search(r"(?i)\b[^\s@]+@[^\s@]+\.[^\s@]+\b",content) or re.search(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",content):
        raise RuntimeError("text containing email addresses or private-key material is blocked; remove personal or secret data before cloud processing")
    body=json.dumps({"document":{"type":"PLAIN_TEXT","content":content},"encodingType":"UTF8"}).encode("utf-8")
    payload=_json("https://language.googleapis.com/v1/documents:analyzeSentiment",body,{"Content-Type":"application/json; charset=utf-8","X-Goog-Api-Key":key})
    sentiment=payload.get("documentSentiment",{}) if isinstance(payload,dict) else {}
    sentences=[]
    raw_sentences=payload.get("sentences",[]) if isinstance(payload,dict) else []
    for item in raw_sentences[:100]:
        score=item.get("sentiment",{}) if isinstance(item,dict) else {}
        sentences.append({"score":score.get("score"),"magnitude":score.get("magnitude")})
    return [{"provider":"Google Cloud Natural Language API v1","language":payload.get("language"),"document_sentiment":{"score":sentiment.get("score"),"magnitude":sentiment.get("magnitude")},"sentence_sentiments":sentences,"sentence_count":len(raw_sentences),"note":"sentiment scores only; sentence text and entities are not returned. Text is sent to Google Cloud. Do not submit personal/sensitive data or use sentiment to score private individuals"}]

def _playwright_audit(target):
    parsed=urllib.parse.urlsplit(target if "://" in target else "https://"+target)
    if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password or parsed.port not in (None,443):
        raise RuntimeError("use playwright:https://PUBLIC_HOST for a site you own or are authorized to assess")
    host=parsed.hostname.encode("idna").decode("ascii").lower().rstrip(".")
    try:
        addresses={ipaddress.ip_address(item[4][0]) for item in socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)}
    except OSError:
        raise RuntimeError("Playwright target DNS lookup failed") from None
    if not addresses or any(not address.is_global for address in addresses):
        raise RuntimeError("Playwright is restricted to globally routable public hosts")
    ipv4=next((address for address in addresses if address.version==4),None)
    if ipv4 is None: raise RuntimeError("Playwright audit currently requires a public IPv4 address to pin the browser connection")
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise RuntimeError("install the optional Playwright Python package and Chromium browser to use playwright:") from None
    request_state={"seen":0,"blocked":0}
    with sync_playwright() as playwright:
        browser=None
        context=None
        try:
            browser=playwright.chromium.launch(headless=True,args=["--host-resolver-rules=MAP "+host+" "+str(ipv4)])
            context=browser.new_context(java_script_enabled=False,accept_downloads=False,service_workers="block",ignore_https_errors=False)
            page=context.new_page()
            page.set_default_timeout(5000)
            console_errors=[]
            page_errors=[]
            page.on("console",lambda msg: console_errors.append(1) if msg.type=="error" and len(console_errors)<100 else None)
            page.on("pageerror",lambda exc: page_errors.append(1) if len(page_errors)<100 else None)
            origin="https://"+host
            def guard(route):
                request_state["seen"]+=1
                req=route.request
                current=urllib.parse.urlsplit(req.url)
                allowed=(request_state["seen"]<=50 and req.method in {"GET","HEAD"} and current.scheme=="https" and (current.hostname or "").lower()==host and current.port in (None,443) and req.resource_type not in {"image","media","websocket","eventsource","xhr","fetch","script"})
                if allowed:
                    route.continue_()
                else:
                    request_state["blocked"]+=1
                    route.abort()
            page.route("**/*",guard)
            response=page.goto(parsed.geturl(),wait_until="domcontentloaded",timeout=12000)
            if response is None: raise RuntimeError("Playwright navigation returned no HTTP response")
            metrics=page.evaluate("""() => {
              const one = (selector) => document.querySelector(selector);
              const meta = one('meta[name="description"]');
              const canonical = one('link[rel="canonical"]');
              return {
                title: (document.title || '').slice(0, 240),
                description: (meta?.content || '').slice(0, 500),
                canonical: canonical?.href || null,
                language: document.documentElement?.lang || null,
                headings: document.querySelectorAll('h1,h2,h3,h4,h5,h6').length,
                links: document.querySelectorAll('a[href]').length,
                forms: document.forms.length,
                inputs: document.querySelectorAll('input,textarea,select,button').length,
                images: document.images.length,
                scripts: document.scripts.length,
                text_characters: (document.body?.innerText || '').length
              };
            }""")
            allowed_headers={"content-type","content-security-policy","strict-transport-security","x-content-type-options","x-frame-options","referrer-policy","permissions-policy","cache-control"}
            headers={key:value[:1000] for key,value in response.headers.items() if key.lower() in allowed_headers}
            return [{"host":host,"status":response.status,"final_url_same_origin":urllib.parse.urlsplit(page.url).hostname==host,"page":metrics,"security_headers":headers,"console_error_count":len(console_errors),"page_error_count":len(page_errors),"requests_seen":request_state["seen"],"requests_blocked":request_state["blocked"],"scope":"ephemeral unauthenticated browser context; same-origin HTTPS GET/HEAD only with JavaScript disabled; external origins, scripts, XHR/fetch, forms/POST, downloads, images, media, WebSockets and service workers blocked; no cookies, storage state or page content exported"}]
        except RuntimeError:
            raise
        except Exception as exc:
            raise RuntimeError("Playwright could not complete the constrained public-site audit: "+type(exc).__name__) from None
        finally:
            if context is not None: context.close()
            if browser is not None: browser.close()

def _cdp_local_metadata(selector):
    base=os.getenv("AOC_CDP_URL","http://127.0.0.1:9222").strip().rstrip("/")
    parsed=urllib.parse.urlsplit(base)
    host=(parsed.hostname or "").lower()
    try:
        loopback=host=="localhost" or ipaddress.ip_address(host).is_loopback
    except ValueError:
        loopback=False
    if parsed.scheme!="http" or not loopback or parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path not in ("","/"):
        raise RuntimeError("AOC_CDP_URL must be an HTTP loopback URL such as http://127.0.0.1:9222")
    version=_local_json(base+"/json/version")
    fields=("Browser","Protocol-Version","User-Agent","V8-Version","WebKit-Version")
    result={key:str(version[key])[:300] for key in fields if key in version}
    if selector=="protocol":
        protocol=_local_json(base+"/json/protocol")
        domains=protocol.get("domains",[]) if isinstance(protocol,dict) else []
        names=[]
        methods=events=0
        for domain in domains:
            if not isinstance(domain,dict): continue
            names.append(str(domain.get("domain",""))[:100])
            methods+=len(domain.get("commands",[]))
            events+=len(domain.get("events",[]))
        result.update({"protocol_domain_count":len(names),"protocol_domains":names[:100],"protocol_methods":methods,"protocol_events":events})
    elif selector!="inventory":
        raise RuntimeError("use cdp:inventory or cdp:protocol")
    return [{"endpoint":"local Chrome DevTools Protocol","metadata":result,"scope":"loopback-only browser runtime/protocol metadata; target tabs, URLs, cookies, storage, page content, WebSocket debugger URLs and remote-debugging commands are never accessed"}]

def _local_json(url,headers=None,data=None,method=None):
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,req,fp,code,msg,response_headers,newurl):
            return None
    request=urllib.request.Request(url,data=data,headers=headers or {},method=method)
    try:
        with urllib.request.build_opener(NoRedirect).open(request,timeout=20) as response:
            raw=response.read(MAX_BYTES+1)
    except urllib.error.HTTPError as exc:
        raise RuntimeError("local service HTTP "+str(exc.code)+"; redirects are not followed") from None
    except (urllib.error.URLError,TimeoutError):
        raise RuntimeError("local service unavailable or timed out") from None
    if len(raw)>MAX_BYTES: raise RuntimeError("local service response exceeds 5 MiB")
    try: return json.loads(raw.decode("utf-8"))
    except (ValueError,UnicodeDecodeError): raise RuntimeError("local service returned invalid JSON") from None

def _remote(cap,q,n):
    if cap=="brand-trademark" and q.strip().lower().startswith("inpi:"):
        from .providers import inpi_trademark
        return inpi_trademark.search(q, n)
    if cap=="brand-trademark" and q.strip().lower().startswith("ipau:"):
        from .providers import ip_australia_trademark
        return ip_australia_trademark.search(q, n)
    if cap=="brand-trademark" and q.strip().lower().startswith("euipo:"):
        from .providers import euipo_trademark
        return euipo_trademark.search(q, n)
    if cap=="brand-trademark" and not q.strip().lower().startswith("uspto:decision:"):
        from .providers import wipo_trademark
        return wipo_trademark.search(q, n)
    if cap=="brand-trademark" and q.strip().lower().startswith("uspto:decision:"):
        q=q.strip()[len("uspto:decision:"):].strip()
        if not q: raise RuntimeError("use uspto:decision:SEARCH_TERMS")
        key=os.getenv("USPTO_ODP_API_KEY")
        if not key: raise RuntimeError("set USPTO_ODP_API_KEY for the official USPTO Trademark Decisions and Proceedings API")
        u="https://api.uspto.gov/api/v1/trademark/decision-proceeding/search"
        payload={"q":q,"pagination":{"offset":0,"limit":_limit(n)}}
        data=_json(u,json.dumps(payload).encode("utf-8"),{"Content-Type":"application/json","X-API-KEY":key})
        rows=data.get("tradeMarkDecisionsDataBag",data.get("results",[]))
        return "USPTO Trademark Decisions and Proceedings API",u,rows[:n] if isinstance(rows,list) else data
    if cap=="radio-browser" and q.strip().lower().startswith("tvmaze:"):
        term=q.strip()[len("tvmaze:"):].strip()
        if not term or len(term)>120 or any(ord(ch)<32 for ch in term):
            raise RuntimeError("use tvmaze:SHOW_NAME with 1-120 printable characters")
        url=_url("https://api.tvmaze.com/search/shows",{"q":term})
        payload=_json(url,headers={"Accept":"application/json","User-Agent":UA})
        if not isinstance(payload,list):
            raise RuntimeError("TVmaze returned an unexpected show-search response")
        allowed=("id","url","name","type","language","genres","status","runtime","averageRuntime","premiered","ended","officialSite","schedule","rating","weight","network","webChannel","externals","summary")
        rows=[]
        for result in payload[:min(_limit(n),10)]:
            show=result.get("show") if isinstance(result,dict) else None
            if isinstance(show,dict): rows.append({key:show[key] for key in allowed if key in show})
        return "TVmaze public TV metadata API",url,{"results":rows,"attribution":"TVmaze data is licensed under CC BY-SA; provide attribution and comply with ShareAlike. Metadata only; no media files are downloaded.","limits":{"requests_per_10_seconds":20,"results":10}}
    if cap=="radio-browser":
        field,value=(q.split(":",1) if ":" in q else ("name",q))
        field=field.strip().lower()
        if field not in {"name","tag","country","countrycode","language","codec","state"}:
            raise RuntimeError("Radio Browser query prefix must be name:, tag:, country:, countrycode:, language:, codec:, or state:")
        param="countrycode" if field=="country" else field
        if param=="countrycode" and not re.fullmatch(r"[A-Za-z]{2}",value.strip()):
            raise RuntimeError("Radio Browser country code must be ISO 3166-1 alpha-2")
        try:
            ips=sorted({x[4][0] for x in socket.getaddrinfo("all.api.radio-browser.info",443,type=socket.SOCK_STREAM)})
            hosts=sorted({socket.gethostbyaddr(ip)[0].rstrip(".") for ip in ips if ip})
        except OSError:
            hosts=[]
        hosts=[h for h in hosts if h.endswith(".api.radio-browser.info")]
        if not hosts: raise RuntimeError("Radio Browser server discovery failed; retry later")
        host=hosts[0]
        u=_url("https://"+host+"/json/stations/search",{param:value.strip(),"limit":_limit(n),"hidebroken":"true","order":"clickcount","reverse":"true"})
        data=_json(u,headers={"User-Agent":UA})
        fields=("stationuuid","name","url_resolved","homepage","favicon","tags","countrycode","language","codec","bitrate","lastcheckok","clickcount")
        return "Radio Browser public station directory",u,[{k:x.get(k) for k in fields if k in x} for x in data if isinstance(x,dict)]
    if cap=="tmdb-watch":
        token=os.getenv("TMDB_READ_TOKEN")
        if not token: raise RuntimeError("set TMDB_READ_TOKEN for TMDB watch-provider availability")
        match=re.match(r"^(movie|tv):(.+?)(?:@([A-Za-z]{2}))?$",q.strip(),re.I)
        if not match: raise RuntimeError("use movie:TITLE@CC or tv:TITLE@CC, e.g. movie:Arrival@ID; CC defaults to AOC_STREAMING_COUNTRY or US")
        kind,title,country=match.groups()
        kind=kind.lower(); country=(country or os.getenv("AOC_STREAMING_COUNTRY","US")).upper()
        if not re.fullmatch(r"[A-Z]{2}",country): raise RuntimeError("streaming country must be a two-letter ISO country code")
        headers={"Authorization":"Bearer "+token,"Accept":"application/json"}
        search_url=_url("https://api.themoviedb.org/3/search/"+kind,{"query":title.strip(),"include_adult":"false","page":1})
        found=_json(search_url,headers=headers).get("results",[])
        if not found: return "TMDB Watch Provider API (JustWatch data)",search_url,[]
        item=found[0]; media_id=item.get("id")
        watch_url=f"https://api.themoviedb.org/3/{kind}/{media_id}/watch/providers"
        availability=_json(watch_url,headers=headers).get("results",{}).get(country,{})
        categories=("flatrate","free","ads","rent","buy")
        return "TMDB Watch Provider API (JustWatch data)",watch_url,[{
            "title":item.get("title") or item.get("name"),
            "media_type":kind,"tmdb_id":media_id,"country":country,
            "provider_categories":{category:[{"provider_id":x.get("provider_id"),"provider_name":x.get("provider_name"),"display_priority":x.get("display_priority")} for x in availability.get(category,[])] for category in categories if availability.get(category)},
            "tmdb_watch_link":availability.get("link"),
            "data_attribution":"JustWatch (required by TMDB for watch-provider data)"
        }]
    if cap=="housing":
        query=q.strip()
        if query.lower().startswith("hud:"):
            state=query.split(":",1)[1].strip().upper()
            token=os.getenv("HUD_USER_API_KEY")
            if not token: raise RuntimeError("set HUD_USER_API_KEY for HUD Fair Market Rent data")
            if not re.fullmatch(r"[A-Z]{2}",state): raise RuntimeError("HUD query format is hud:CA using a two-letter US state code")
            year=os.getenv("AOC_HUD_YEAR","2026")
            u="https://www.huduser.gov/hudapi/public/fmr/statedata/"+state+"?"+urllib.parse.urlencode({"year":year})
            return "HUD USER Fair Market Rent API",u,_json(u,headers={"Authorization":"Bearer "+token})
        states={"AL":"01","AK":"02","AZ":"04","AR":"05","CA":"06","CO":"08","CT":"09","DE":"10","DC":"11","FL":"12","GA":"13","HI":"15","ID":"16","IL":"17","IN":"18","IA":"19","KS":"20","KY":"21","LA":"22","ME":"23","MD":"24","MA":"25","MI":"26","MN":"27","MS":"28","MO":"29","MT":"30","NE":"31","NV":"32","NH":"33","NJ":"34","NM":"35","NY":"36","NC":"37","ND":"38","OH":"39","OK":"40","OR":"41","PA":"42","RI":"44","SC":"45","SD":"46","TN":"47","TX":"48","UT":"49","VT":"50","VA":"51","WA":"53","WV":"54","WI":"55","WY":"56"}
        state=query.upper()
        if state not in states: raise RuntimeError("use a two-letter US state code for ACS housing data, or hud:CA for HUD Fair Market Rent")
        year=os.getenv("AOC_ACS_YEAR","2024")
        if not re.fullmatch(r"20[0-9]{2}",year): raise RuntimeError("AOC_ACS_YEAR must be a four-digit year")
        fields="NAME,B25064_001E,B25003_001E,B25003_002E,B25003_003E,B25002_001E,B25002_003E"
        params={"get":fields,"for":"county:*","in":"state:"+states[state]}
        api_key=os.getenv("CENSUS_API_KEY")
        if api_key: params["key"]=api_key
        u=_url(f"https://api.census.gov/data/{year}/acs/acs5",params)
        payload=_json(u)
        if not isinstance(payload,list) or len(payload)<2: return "U.S. Census ACS 5-year housing estimates",u,[]
        header=payload[0]; output=[]
        for row in payload[1:1+_limit(n)]:
            item=dict(zip(header,row))
            output.append({"county":item.get("NAME"),"state_fips":states[state],
                "median_gross_rent_usd":item.get("B25064_001E"),
                "occupied_housing_units":item.get("B25003_001E"),
                "owner_occupied_units":item.get("B25003_002E"),
                "renter_occupied_units":item.get("B25003_003E"),
                "total_housing_units":item.get("B25002_001E"),
                "vacant_housing_units":item.get("B25002_003E"),
                "survey":"American Community Survey 5-year estimates","year":year})
        return "U.S. Census ACS 5-year housing estimates",u.split("&key=")[0],output
    if cap=="domain-intel":
        u="https://rdap.org/"
        return "RDAP + Cloudflare DNS-over-HTTPS",u,_domain_intel(q)

    if cap=="commoncrawl":
        raw=q.strip()
        collection=None
        if "@" in raw:
            raw,collection=raw.rsplit("@",1)
            if not re.fullmatch(r"CC-MAIN-[0-9]{4}-[0-9]{2}",collection):
                raise RuntimeError("Common Crawl collection suffix must look like @CC-MAIN-2025-43")
        parsed=urllib.parse.urlparse(raw if "://" in raw else "https://"+raw)
        if parsed.scheme not in {"http","https"} or not parsed.hostname or parsed.username or parsed.password:
            raise RuntimeError("provide one public website domain or URL path, optionally followed by @CC-MAIN-YYYY-NN")
        host=parsed.hostname.encode("idna").decode("ascii").lower().rstrip(".")
        try:
            ipaddress.ip_address(host)
            raise RuntimeError("Common Crawl lookup accepts public domain names, not IP addresses")
        except ValueError:
            pass
        labels=host.split(".")
        if len(labels)<2 or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",x) for x in labels):
            raise RuntimeError("provide a valid public DNS domain name")
        if host.endswith((".local",".localhost",".internal")):
            raise RuntimeError("local and internal hostnames are not supported")
        if not collection:
            collections=_json("https://index.commoncrawl.org/collinfo.json")
            if not isinstance(collections,list) or not collections or not collections[0].get("id"):
                raise RuntimeError("Common Crawl collection list is unavailable")
            collection=collections[0]["id"]
        pathpart=parsed.path or "/"
        params={"url":host+(pathpart if pathpart!="/" else ""),"output":"json","filter":"status:200","limit":_limit(n)}
        if pathpart!="/": params["matchType"]="prefix"
        else: params["matchType"]="domain"
        u=_url("https://index.commoncrawl.org/"+collection+"-index",params)
        raw_result=_get(u).decode("utf-8","replace")
        rows=[]
        for line in raw_result.splitlines():
            if not line.strip(): continue
            try: rows.append(json.loads(line))
            except ValueError: continue
            if len(rows)>=n: break
        return "Common Crawl CDXJ URL Index",u,rows

    if cap=="gdelt" and q.strip().lower().startswith("govinfo:"): return _govinfo_search(q.strip()[len("govinfo:"):],n)
    if cap=="gdelt":
        u=_url("https://api.gdeltproject.org/api/v2/doc/doc",{"query":q,"mode":"ArtList","format":"json","maxrecords":_limit(n),"sort":"HybridRel"})
        return "GDELT DOC API",u,_json(u).get("articles",[])
    if cap=="musicbrainz" and q.strip().lower().startswith("acoustid:"):
        client=os.getenv("ACOUSTID_CLIENT_KEY","").strip()
        if not client: raise RuntimeError("set ACOUSTID_CLIENT_KEY for AcoustID fingerprint lookup")
        user_key=os.getenv("ACOUSTID_USER_KEY","").strip()
        if dt.date.today()>=dt.date(2027,1,1) and not user_key:
            raise RuntimeError("AcoustID lookups require ACOUSTID_USER_KEY from 2027-01-01")
        selector=q.strip()[len("acoustid:"):].strip()
        if selector.lower().startswith("file:"):
            filename=selector.split(":",1)[1].strip()
            media=Path(filename).expanduser()
            if not media.is_file() or media.stat().st_size>MAX_BYTES: raise RuntimeError("provide one local audio file up to 5 MiB")
            fpcalc=shutil.which("fpcalc")
            if not fpcalc: raise RuntimeError("install Chromaprint fpcalc to fingerprint a local audio file")
            try:
                result=subprocess.run([fpcalc,"-json",str(media.resolve())],capture_output=True,text=True,timeout=20,check=False)
            except subprocess.TimeoutExpired:
                raise RuntimeError("Chromaprint exceeded the 20-second local processing limit") from None
            if result.returncode!=0: raise RuntimeError("Chromaprint could not fingerprint the supplied audio file")
            try: fingerprint_data=json.loads(result.stdout)
            except json.JSONDecodeError: raise RuntimeError("Chromaprint returned invalid JSON") from None
            duration=fingerprint_data.get("duration")
            fingerprint=fingerprint_data.get("fingerprint","")
        else:
            duration_text,separator,fingerprint=selector.partition("|")
            if not separator: raise RuntimeError("use acoustid:file:/path/to/audio or acoustid:DURATION|FINGERPRINT")
            try: duration=float(duration_text)
            except ValueError: raise RuntimeError("AcoustID duration must be a number of seconds") from None
        if not isinstance(duration,(int,float)) or not (1<=duration<=86400): raise RuntimeError("audio duration must be between 1 and 86400 seconds")
        if not isinstance(fingerprint,str) or not re.fullmatch(r"[A-Za-z0-9_+/=-]{32,20000}",fingerprint):
            raise RuntimeError("Chromaprint fingerprint format or length is invalid")
        body=urllib.parse.urlencode({"format":"json","meta":"recordings+releasegroups+compress","duration":duration,"fingerprint":fingerprint}).encode()
        headers={"Content-Type":"application/x-www-form-urlencoded","Acoustid-App-Key":client}
        if user_key: headers["Acoustid-User-Key"]=user_key
        url="https://api.acoustid.org/v2/lookup"
        payload=_json(url,body,headers)
        if payload.get("status")!="ok": raise RuntimeError("AcoustID rejected the fingerprint lookup request")
        rows=[]
        for match in payload.get("results",[])[:n]:
            recordings=[]
            for recording in match.get("recordings",[])[:5]:
                recordings.append({"id":recording.get("id"),"title":recording.get("title"),"duration":recording.get("duration"),"artists":[{"id":artist.get("id"),"name":artist.get("name")} for artist in recording.get("artists",[]) if isinstance(artist,dict)],"releasegroups":[{"id":group.get("id"),"title":group.get("title"),"type":group.get("type")} for group in recording.get("releasegroups",[]) if isinstance(group,dict)]})
            rows.append({"acoustid":match.get("id"),"score":match.get("score"),"recordings":recordings})
        return "AcoustID Web Service and Chromaprint",url,{"results":rows,"note":"only the audio fingerprint and duration are sent; no audio file or voice identity data is uploaded"}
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
    if cap=="bluesky" and q.strip().lower().startswith("mastodon:"):
        tag=q.strip()[len("mastodon:"):].strip().lstrip("#")
        if tag.lower().startswith("tag:"): tag=tag.split(":",1)[1].strip().lstrip("#")
        if not re.fullmatch(r"[A-Za-z0-9_]{1,64}",tag):
            raise RuntimeError("Mastodon adapter accepts one hashtag only: mastodon:TAG; user/account searches are not supported")
        instance=os.getenv("AOC_MASTODON_INSTANCE","mastodon.social").strip()
        parsed=urllib.parse.urlparse(instance if "://" in instance else "https://"+instance)
        if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password or parsed.path not in ("","/") or parsed.query or parsed.fragment or parsed.port not in (None,443):
            raise RuntimeError("AOC_MASTODON_INSTANCE must be one HTTPS Mastodon host without a path, credentials, or custom port")
        host=parsed.hostname.encode("idna").decode("ascii").lower().rstrip(".")
        if len(host)>253 or len(host.split("."))<2 or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",part) for part in host.split(".")):
            raise RuntimeError("AOC_MASTODON_INSTANCE must be a public DNS hostname")
        try:
            addresses={ipaddress.ip_address(item[4][0]) for item in socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)}
        except OSError:
            raise RuntimeError("Mastodon instance DNS lookup failed") from None
        if not addresses or any(not address.is_global for address in addresses):
            raise RuntimeError("Mastodon instance must resolve only to globally routable addresses")
        u=_url("https://"+host+"/api/v1/timelines/tag/"+urllib.parse.quote(tag,safe=""),{"limit":min(_limit(n),40)})
        headers={"Accept":"application/json"}
        token=os.getenv("MASTODON_ACCESS_TOKEN")
        if token: headers["Authorization"]="Bearer "+token
        try:
            statuses=_json(u,headers=headers)
        except RuntimeError as exc:
            if "HTTP 401" in str(exc):
                raise RuntimeError("Mastodon instance requires an access token or has disabled unauthenticated hashtag timelines; set MASTODON_ACCESS_TOKEN with read:statuses scope if authorized") from None
            raise
        if not isinstance(statuses,list): raise RuntimeError("Mastodon returned an unexpected public hashtag timeline")
        rows=[]
        for status in statuses:
            if not isinstance(status,dict) or status.get("visibility")!="public": continue
            body=html.unescape(re.sub(r"<[^>]*>"," ",str(status.get("content",""))))
            body=re.sub(r"\s+"," ",body).strip()[:2000]
            rows.append({
                "status_id":status.get("id"),
                "created_at":status.get("created_at"),
                "language":status.get("language"),
                "content_text":body,
                "hashtags":[item.get("name") for item in status.get("tags",[]) if isinstance(item,dict) and item.get("name")],
                "media_attachment_count":len(status.get("media_attachments",[])) if isinstance(status.get("media_attachments"),list) else 0,
                "visibility":"public"
            })
        return "Mastodon public hashtag timeline API",u,rows[:n]
    if cap=="bluesky":
        u=_url("https://public.api.bsky.app/xrpc/app.bsky.feed.searchPosts",{"q":q,"limit":_limit(n)})
        return "Bluesky public API",u,_json(u).get("posts",[])
    if cap=="matrix":
        host=os.getenv("AOC_MATRIX_HOMESERVER","https://matrix.org").rstrip("/")
        u=_url(host+"/_matrix/client/v3/publicRooms",{"limit":_limit(n)})
        rows=_json(u).get("chunk",[])
        return "Matrix public room directory",u,[x for x in rows if q.casefold() in (str(x.get("name",""))+" "+str(x.get("topic",""))).casefold()]
    if cap=="github":
        if q.strip().lower().startswith(("nvd:","cve:")): return _nvd_search(q.strip(),n)
        u=_url("https://api.github.com/search/repositories",{"q":q,"per_page":_limit(n),"sort":"updated"})
        return "GitHub REST API",u,_json(u,headers={"Accept":"application/vnd.github+json"}).get("items",[])
    if cap=="crossref" and q.strip().lower().startswith("macrostrat:"):
        spec=q.strip()[len("macrostrat:"):]
        if spec.lower().startswith("defs:"):
            name=spec.split(":",1)[1].strip().lower()
            allowed_defs={"lithologies","lithology_attributes","environments","intervals","timescales","strat_names","minerals","projects","refs"}
            if name not in allowed_defs:
                raise RuntimeError("Macrostrat definitions are limited to lithologies, lithology_attributes, environments, intervals, timescales, strat_names, minerals, projects, or refs")
            url="https://macrostrat.org/api/v2/defs/"+name
            payload=_json(url,headers={"Accept":"application/json"})
        else:
            parts=[part.strip() for part in spec.split("|")]
            route=parts[0].split(":",1)[0].lower() if parts else ""
            if route!="columns":
                raise RuntimeError("use macrostrat:columns|interval_name=Permian|lith_type=carbonate or macrostrat:defs:lithologies")
            filters={}
            allowed={"interval_name","age","age_top","age_bottom","lith","lith_type","lith_class","environ","environ_type","environ_class","status_code"}
            for part in parts[1:]:
                key,sep,value=part.partition("=")
                key=key.strip().lower(); value=value.strip()
                if key in {"lat","lng","location","coordinates"}:
                    raise RuntimeError("Macrostrat coordinate and location queries are not exposed")
                if not sep or key not in allowed or key in filters or not value or len(value)>80:
                    raise RuntimeError("Macrostrat column filters allow one each of interval_name, age, age_top, age_bottom, lith, lith_type, lith_class, environ, environ_type, environ_class, or status_code")
                filters[key]=value
            if not filters:
                raise RuntimeError("Macrostrat columns require at least one bounded geology filter; coordinate and location queries are not exposed")
            if ("age_top" in filters) != ("age_bottom" in filters):
                raise RuntimeError("Macrostrat age_top and age_bottom must be supplied together")
            for key in ("age","age_top","age_bottom"):
                if key in filters:
                    try: number=float(filters[key])
                    except ValueError: raise RuntimeError("Macrostrat age filters must be numeric") from None
                    if not 0<=number<=4600: raise RuntimeError("Macrostrat age filters must be between 0 and 4600 Ma")
            if "age_top" in filters and float(filters["age_top"])>=float(filters["age_bottom"]):
                raise RuntimeError("Macrostrat age_top must be younger than age_bottom")
            if filters.get("status_code","active") not in {"active","in process","obsolete"}:
                raise RuntimeError("Macrostrat status_code must be active, in process, or obsolete")
            filters["response"]="short"; filters["format"]="json"
            url=_url("https://macrostrat.org/api/v2/columns",filters)
            payload=_json(url,headers={"Accept":"application/json"})
        if not isinstance(payload,dict) or "success" not in payload:
            raise RuntimeError("Macrostrat returned an unexpected API response")
        result=payload.get("success",{})
        if isinstance(result,dict) and isinstance(result.get("data"),list):
            records=result["data"]
            result["data"]=records[:_limit(n)]
            result["returned_records"]=min(len(records),_limit(n))
            result["source_record_count"]=len(records)
        return "Macrostrat public geology API v2",url,{"response":payload,"license":"CC-BY 4.0","note":"public geological reference data; coordinate filters are not exposed; cite Macrostrat and record-level source references"}
    if cap=="crossref" and q.strip().lower().startswith("eurostat:"):
        spec=q.strip()[len("eurostat:"):]
        parts=[part.strip() for part in spec.split("|")]
        dataset=parts[0] if parts else ""
        if not re.fullmatch(r"[A-Za-z0-9_]{1,100}",dataset):
            raise RuntimeError("use eurostat:DATASET_CODE[|geo=CODE|geoLevel=aggregate|since=YYYY|until=YYYY|last=N]")
        options={}
        for part in parts[1:]:
            key,sep,value=part.partition("=")
            key=key.strip()
            if not sep or key not in {"geo","geoLevel","since","until","last"} or key in options or not value.strip():
                raise RuntimeError("Eurostat options: geo=CODE, geoLevel=aggregate|country, since=YYYY, until=YYYY, or last=1..10")
            options[key]=value.strip()
        if "geo" in options and "geoLevel" in options:
            raise RuntimeError("Eurostat geo and geoLevel filters are mutually exclusive")
        params={"format":"JSON","lang":"EN"}
        if "geo" in options:
            if not re.fullmatch(r"[A-Za-z0-9_]{2,20}",options["geo"]):
                raise RuntimeError("Eurostat geo code must be 2-20 letters, digits or underscores")
            params["geo"]=options["geo"]
        else:
            level=options.get("geoLevel","aggregate").lower()
            if level not in {"aggregate","country"}:
                raise RuntimeError("Eurostat geoLevel is restricted to aggregate or country")
            params["geoLevel"]=level
        if "last" in options:
            if "since" in options or "until" in options or not re.fullmatch(r"(?:[1-9]|10)",options["last"]):
                raise RuntimeError("Eurostat last must be 1-10 and cannot be combined with since/until")
            params["lastTimePeriod"]=options["last"]
        elif "since" in options or "until" in options:
            if not all(key in options for key in ("since","until")):
                raise RuntimeError("Eurostat time range requires both since=YYYY and until=YYYY")
            if not re.fullmatch(r"(?:19|20)[0-9]{2}",options["since"]) or not re.fullmatch(r"(?:19|20)[0-9]{2}",options["until"]):
                raise RuntimeError("Eurostat since/until values must be four-digit years from 1900 to 2099")
            start,end=int(options["since"]),int(options["until"])
            if end<start or end-start>10:
                raise RuntimeError("Eurostat year range must be ordered and no wider than 10 years")
            params["sinceTimePeriod"]=options["since"]
            params["untilTimePeriod"]=options["until"]
        else:
            params["lastTimePeriod"]="5"
        url=_url("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"+dataset,params)
        payload=_json(url,headers={"Accept":"application/json"})
        if not isinstance(payload,dict) or payload.get("class")!="dataset" or not isinstance(payload.get("id"),list):
            raise RuntimeError("Eurostat returned an unexpected JSON-stat dataset response")
        return "Eurostat Statistics API (JSON-stat 2.0)",url,{"dataset":payload}
    if cap=="wayback-cdx" and q.strip().lower().startswith("loc:"):
        term=q.strip()[len("loc:"):].strip()
        if not term or len(term)>160 or any(ord(ch)<32 for ch in term):
            raise RuntimeError("use loc:SEARCH_TERMS with 1-160 printable characters")
        params={"q":term,"fo":"json","at":"results","c":str(min(_limit(n),25)),"sp":"1"}
        url=_url("https://www.loc.gov/search/",params)
        payload=_json(url,headers={"Accept":"application/json","User-Agent":UA})
        if not isinstance(payload,dict) or not isinstance(payload.get("results"),list):
            raise RuntimeError("Library of Congress returned an unexpected search response")
        allowed=("id","title","date","description","format","language","subject","contributor","created","publish_date","online_format","rights","aka")
        rows=[{key:item[key] for key in allowed if key in item} for item in payload["results"][:min(_limit(n),25)] if isinstance(item,dict)]
        return "Library of Congress loc.gov JSON API",url,{"total":payload.get("pagination",{}).get("total"),"results":rows,"attribution":"Library of Congress; review each item’s rights statement before reuse. API metadata access does not grant rights to digitized media.","limits":{"requests_per_minute":20,"page_size":25,"pages":1}}
    if cap=="crossref" and q.strip().lower().startswith("nasa-power:"):
        spec=q.strip()[len("nasa-power:"):]
        parts=[part.strip() for part in spec.split("|")]
        coords=parts[0].split(",") if parts else []
        if len(coords)!=2:
            raise RuntimeError("use nasa-power:LATITUDE,LONGITUDE|parameters=T2M,PRECTOTCORR|start=YYYYMMDD|end=YYYYMMDD[|community=SB]")
        try:
            latitude=float(coords[0]); longitude=float(coords[1])
        except ValueError:
            raise RuntimeError("NASA POWER latitude and longitude must be numeric") from None
        if not math.isfinite(latitude) or not math.isfinite(longitude) or not -90<=latitude<=90 or not -180<=longitude<=180:
            raise RuntimeError("NASA POWER coordinates must be within latitude -90..90 and longitude -180..180")
        if any(len(x.split(".")[-1])>2 for x in coords):
            raise RuntimeError("NASA POWER coordinates are limited to two decimal places for coarse public climate data")
        options={}
        for item in parts[1:]:
            key,sep,value=item.partition("="); key=key.strip().lower(); value=value.strip()
            if not sep or key not in {"parameters","start","end","community"} or key in options or not value:
                raise RuntimeError("NASA POWER options are parameters=..., start=YYYYMMDD, end=YYYYMMDD and community=AG|RE|SB")
            options[key]=value
        if not {"parameters","start","end"}<=set(options):
            raise RuntimeError("NASA POWER requires explicit parameters, start and end filters")
        params_list=[x.strip().upper() for x in options["parameters"].split(",") if x.strip()]
        if not 1<=len(params_list)<=5 or any(not re.fullmatch(r"[A-Z][A-Z0-9_]{1,39}",x) for x in params_list):
            raise RuntimeError("NASA POWER requires 1-5 explicit parameter identifiers")
        if not re.fullmatch(r"20[0-9]{6}",options["start"]) or not re.fullmatch(r"20[0-9]{6}",options["end"]):
            raise RuntimeError("NASA POWER dates must use YYYYMMDD")
        try:
            start=dt.datetime.strptime(options["start"],"%Y%m%d").date()
            end=dt.datetime.strptime(options["end"],"%Y%m%d").date()
        except ValueError:
            raise RuntimeError("NASA POWER dates must be valid calendar dates") from None
        if end<start or (end-start).days>30:
            raise RuntimeError("NASA POWER daily time range must be ordered and no wider than 31 days")
        community=options.get("community","SB").upper()
        if community not in {"AG","RE","SB"}:
            raise RuntimeError("NASA POWER community must be AG, RE or SB")
        params={"parameters":",".join(params_list),"community":community,"longitude":str(longitude),"latitude":str(latitude),"start":options["start"],"end":options["end"],"format":"JSON","time-standard":"UTC"}
        url=_url("https://power.larc.nasa.gov/api/temporal/daily/point",params)
        payload=_json(url,headers={"Accept":"application/json"})
        if not isinstance(payload,dict) or not isinstance(payload.get("properties"),dict) or not isinstance(payload["properties"].get("parameter"),dict):
            raise RuntimeError("NASA POWER returned an unexpected daily point response")
        parameter_data=payload["properties"]["parameter"]
        for parameter,values in list(parameter_data.items()):
            if isinstance(values,dict):
                keys=sorted(values)[:min(_limit(n),31)]
                parameter_data[parameter]={key:values[key] for key in keys}
        header=payload.get("header",{})
        return "NASA POWER Daily Point API",url,{"header":header,"parameters":parameter_data,"geometry":payload.get("geometry"),"period":{"start":options["start"],"end":options["end"],"days":(end-start).days+1},"attribution":"NASA POWER; cite NASA POWER and the selected data community. Avoid repeated high-frequency requests and do not download the entire global grid.","limits":{"parameters":5,"period_days":31,"coordinate_decimal_places":2,"response_bytes":MAX_BYTES}}
    if cap=="crossref" and q.strip().lower().startswith("open-meteo-air:"):
        spec=q.strip()[len("open-meteo-air:"):]
        parts=[part.strip() for part in spec.split("|")]
        coords=parts[0].split(",") if parts else []
        if len(coords)!=2:
            raise RuntimeError("use open-meteo-air:LATITUDE,LONGITUDE|variables=pm2_5,pm10|days=1..5")
        try:
            latitude=float(coords[0]); longitude=float(coords[1])
        except ValueError:
            raise RuntimeError("Open-Meteo Air Quality coordinates must be numeric") from None
        if not math.isfinite(latitude) or not math.isfinite(longitude) or not -90<=latitude<=90 or not -180<=longitude<=180:
            raise RuntimeError("Open-Meteo Air Quality coordinates must be within latitude -90..90 and longitude -180..180")
        if any(len(x.split(".")[-1])>2 for x in coords):
            raise RuntimeError("Open-Meteo Air Quality coordinates are limited to two decimal places")
        options={}
        for item in parts[1:]:
            key,sep,value=item.partition("="); key=key.strip().lower(); value=value.strip()
            if not sep or key not in {"variables","days"} or key in options or not value:
                raise RuntimeError("Open-Meteo Air Quality options are variables=... and days=1..5")
            options[key]=value
        if "variables" not in options:
            raise RuntimeError("Open-Meteo Air Quality requires explicit pollutant variables")
        allowed={"pm10","pm2_5","carbon_monoxide","carbon_dioxide","nitrogen_dioxide","sulphur_dioxide","ozone","dust"}
        variables=[x.strip().lower() for x in options["variables"].split(",") if x.strip()]
        if not 1<=len(variables)<=5 or len(set(variables))!=len(variables) or any(x not in allowed for x in variables):
            raise RuntimeError("Open-Meteo Air Quality supports 1-5 unique pollutant variables from its documented allowlist")
        days=options.get("days","3")
        if not re.fullmatch(r"[1-5]",days):
            raise RuntimeError("Open-Meteo Air Quality forecast days must be between 1 and 5")
        params={"latitude":coords[0],"longitude":coords[1],"hourly":",".join(variables),"forecast_days":days,"timezone":"UTC"}
        url=_url("https://air-quality-api.open-meteo.com/v1/air-quality",params)
        payload=_json(url,headers={"Accept":"application/json"})
        if not isinstance(payload,dict) or not isinstance(payload.get("hourly"),dict) or not isinstance(payload["hourly"].get("time"),list):
            raise RuntimeError("Open-Meteo Air Quality returned an unexpected hourly forecast response")
        hourly=payload["hourly"]
        times=hourly.get("time",[])[:int(days)*24]
        values={"time":times}
        for variable in variables:
            series=hourly.get(variable)
            if not isinstance(series,list):
                raise RuntimeError("Open-Meteo Air Quality response omitted a requested pollutant series")
            values[variable]=series[:len(times)]
        units=payload.get("hourly_units",{})
        safe={"latitude":payload.get("latitude"),"longitude":payload.get("longitude"),"elevation":payload.get("elevation"),"timezone":payload.get("timezone"),"utc_offset_seconds":payload.get("utc_offset_seconds"),"hourly":values,"hourly_units":{key:units[key] for key in variables if isinstance(units,dict) and key in units}}
        return "Open-Meteo Air Quality API (CAMS)",url,{"response":safe,"forecast_days":int(days),"variables":variables,"attribution":"Air-quality forecasts by Open-Meteo, based on CAMS atmospheric-composition forecasts. Attribute both Open-Meteo and the CAMS data providers; data are provided as-is.","license":"Open-Meteo API data CC BY 4.0; verify CAMS dataset-specific notices.","limits":{"coordinates_decimal_places":2,"variables":5,"forecast_days":5,"response_bytes":MAX_BYTES}}
    if cap=="crossref" and q.strip().lower().startswith("ons:"):
        spec=q.strip()[len("ons:"):]
        if spec.lower().startswith("datasets"):
            parts=spec.split("|")
            if len(parts)>4:
                raise RuntimeError("use ons:datasets[|type=static|id=DATASET_ID|offset=0]")
            options={}
            for item in parts[1:]:
                key,sep,value=item.partition("="); key=key.strip().lower(); value=value.strip()
                if not sep or key not in {"type","id","offset"} or key in options or not value:
                    raise RuntimeError("ONS dataset catalogue options are limited to type=static|cantabular_table, id=DATASET_ID and offset=0..10000")
                options[key]=value
            params={"limit":str(_limit(n)),"sort_order":"DESC","offset":"0"}
            if "type" in options:
                if options["type"] not in {"static","cantabular_table"}:
                    raise RuntimeError("ONS dataset type must be static or cantabular_table")
                params["type"]=options["type"]
            if "id" in options:
                if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}",options["id"]):
                    raise RuntimeError("ONS dataset ID contains unsupported characters")
                params["id"]=options["id"]
            if "offset" in options:
                if not re.fullmatch(r"(?:0|[1-9][0-9]{0,4})",options["offset"]) or int(options["offset"])>10000:
                    raise RuntimeError("ONS dataset offset must be between 0 and 10000")
                params["offset"]=options["offset"]
            url=_url("https://api.beta.ons.gov.uk/v1/datasets",params)
            payload=_json(url)
            if not isinstance(payload,dict) or not isinstance(payload.get("items"),list):
                raise RuntimeError("ONS returned an unexpected dataset catalogue response")
            allowed=("id","title","description","keywords","last_updated","license","release_frequency","state","topics","unit_of_measure","type")
            items=[{key:item[key] for key in allowed if key in item} for item in payload["items"] if isinstance(item,dict)]
            return "Office for National Statistics Beta API",url,{"total_count":payload.get("total_count"),"offset":payload.get("offset"),"items":items[:_limit(n)],"note":"public dataset catalogue metadata only; contact details and personal records are not returned","api_status":"beta; endpoints may change"}
        if spec.lower().startswith("dataset:"):
            dataset=spec.split(":",1)[1].strip()
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}",dataset):
                raise RuntimeError("ONS dataset ID must contain only letters, digits, underscores or hyphens")
            url="https://api.beta.ons.gov.uk/v1/datasets/"+urllib.parse.quote(dataset,safe="-_")
            payload=_json(url)
            if not isinstance(payload,dict) or not payload.get("id"):
                raise RuntimeError("ONS returned an unexpected dataset detail response")
            allowed=("id","title","description","keywords","last_updated","license","release_frequency","state","topics","subtopics","unit_of_measure","type","national_statistic","next_release","survey")
            result={key:payload[key] for key in allowed if key in payload}
            links=payload.get("links",{})
            if isinstance(links,dict):
                result["links"]={key:links[key] for key in ("editions","latest_edition","latest_version","self") if key in links}
            result["api_status"]="beta; endpoints may change"
            result["note"]="public dataset metadata only; contact details and personal records are not returned"
            return "Office for National Statistics Beta API",url,result
        raise RuntimeError("use ons:datasets[|type=static|id=DATASET_ID|offset=0] or ons:dataset:DATASET_ID")
    if cap=="crossref" and q.strip().lower().startswith("oecd:"):
        spec=q.strip()[len("oecd:"):]
        parts=spec.split("|")
        if len(parts)<4:
            raise RuntimeError("use oecd:AGENCY,DATASET,VERSION|DIMENSION.KEY|start=YYYY|end=YYYY; copy dimension codes from the OECD Data Explorer API query builder")
        flow=parts[0].strip()
        flow_parts=flow.split(",")
        if len(flow_parts)!=3:
            raise RuntimeError("OECD dataflow must contain AGENCY,DATASET,VERSION")
        agency,dataset,version=(part.strip() for part in flow_parts)
        if not re.fullmatch(r"[A-Za-z0-9_.-]{2,80}",agency) or not re.fullmatch(r"[A-Za-z0-9_@.-]{2,120}",dataset) or not re.fullmatch(r"(?:\+|[0-9]+(?:\.[0-9]+)?)",version):
            raise RuntimeError("OECD agency, dataset and version identifiers contain unsupported characters")
        key=parts[1].strip()
        dimensions=key.split(".")
        if key.lower()=="all" or not 1<=len(dimensions)<=12 or any(not dimension for dimension in dimensions):
            raise RuntimeError("OECD data selection must specify 1-12 non-empty dimension selectors; unfiltered 'all' queries are not exposed")
        for dimension in dimensions:
            values=dimension.split("+")
            if len(values)>20 or any(not re.fullmatch(r"[A-Za-z0-9_@-]{1,40}",value) for value in values):
                raise RuntimeError("OECD dimension selectors must use explicit identifier codes, with at most 20 values per dimension")
        options={}
        for item in parts[2:]:
            name,separator,value=item.partition("=")
            name=name.strip().lower(); value=value.strip()
            if not separator or name not in {"start","end"} or name in options or not value:
                raise RuntimeError("OECD options are limited to one each of start=YYYY and end=YYYY")
            options[name]=value
        if set(options)!={"start","end"} or not all(re.fullmatch(r"(?:19|20)[0-9]{2}",options[name]) for name in ("start","end")):
            raise RuntimeError("OECD queries require four-digit start=YYYY and end=YYYY values")
        start,end=int(options["start"]),int(options["end"])
        if end<start or end-start>3:
            raise RuntimeError("OECD year range must be ordered and no wider than four calendar years")
        params={"startPeriod":options["start"],"endPeriod":options["end"],"dimensionAtObservation":"AllDimensions","format":"jsondata"}
        url=_url("https://sdmx.oecd.org/public/rest/data/"+flow+"/"+key,params)
        payload=_json(url,headers={"Accept":"application/vnd.sdmx.data+json; charset=utf-8; version=1.0"})
        if not isinstance(payload,dict):
            raise RuntimeError("OECD returned an unexpected SDMX-JSON response")
        return "OECD Data Explorer SDMX API",url,{"dataflow":flow,"selection":key,"period":{"start":options["start"],"end":options["end"]},"response":payload,"limits":{"dimensions":12,"values_per_dimension":20,"period_years":4,"response_bytes":MAX_BYTES},"attribution":"OECD Data Explorer; check dataset-specific terms and OECD Terms and Conditions"}
    if cap=="crossref" and q.strip().lower().startswith("boc:"):
        spec=q.strip()[len("boc:"):]
        parts=[part.strip() for part in spec.split("|")]
        series=parts[0].split(",") if parts else []
        if not 1<=len(series)<=5 or any(not re.fullmatch(r"[A-Za-z0-9_.-]{1,40}",item.strip()) for item in series):
            raise RuntimeError("Bank of Canada requires 1-5 explicit series identifiers; use boc:SERIES_ID[,SERIES_ID]|since=YYYY-MM-DD|until=YYYY-MM-DD or |recent=1..1000")
        options={}
        for item in parts[1:]:
            name,sep,value=item.partition("=")
            name=name.strip().lower(); value=value.strip()
            if not sep or name not in {"since","until","recent"} or name in options or not value:
                raise RuntimeError("Bank of Canada options are limited to since=YYYY-MM-DD, until=YYYY-MM-DD, or recent=1..1000")
            options[name]=value
        if "recent" in options:
            if len(options)!=1 or not re.fullmatch(r"(?:[1-9][0-9]{0,2}|1000)",options["recent"]):
                raise RuntimeError("Bank of Canada recent must be 1-1000 and cannot be combined with dates")
            params={"recent":options["recent"]}
        else:
            if set(options)!={"since","until"} or not all(re.fullmatch(r"20[0-9]{2}-[0-9]{2}-[0-9]{2}",options.get(k,"")) for k in ("since","until")):
                raise RuntimeError("Bank of Canada queries require both since=YYYY-MM-DD and until=YYYY-MM-DD, or recent=1..1000")
            try:
                start=dt.date.fromisoformat(options["since"]); end=dt.date.fromisoformat(options["until"])
            except ValueError:
                raise RuntimeError("Bank of Canada dates must be valid ISO calendar dates") from None
            if end<start or (end-start).days>366*5:
                raise RuntimeError("Bank of Canada date range must be ordered and no wider than five years")
            params={"start_date":options["since"],"end_date":options["until"]}
        names=",".join(item.strip() for item in series)
        url=_url("https://www.bankofcanada.ca/valet/observations/"+names+"/json",params)
        payload=_json(url,headers={"Accept":"application/json"})
        if not isinstance(payload,dict) or not isinstance(payload.get("observations"),list):
            raise RuntimeError("Bank of Canada Valet returned an unexpected observations response")
        rows=payload["observations"]
        payload["observations"]=rows[:_limit(n)]
        payload["returned_observations"]=min(len(rows),_limit(n))
        payload["source_observation_count"]=len(rows)
        return "Bank of Canada Valet API",url,{"response":payload,"attribution":"Bank of Canada; https://www.bankofcanada.ca/terms/","limits":{"series":5,"date_range_years":5,"recent_observations":1000,"response_bytes":MAX_BYTES}}
    if cap=="crossref" and q.strip().lower().startswith("frost:"):
        spec=q.strip()[len("frost:"):]
        parts=[part.strip() for part in spec.split("|")]
        source=parts[0] if parts else ""
        if not re.fullmatch(r"SN[0-9]{1,6}(?::(?:0|[1-9][0-9]{0,3}|all))?",source,re.I):
            raise RuntimeError("use frost:SN_STATION_ID|elements=ELEMENT[,ELEMENT]|from=YYYY-MM-DDTHH:MM:SSZ|to=YYYY-MM-DDTHH:MM:SSZ")
        options={}
        for item in parts[1:]:
            name,sep,value=item.partition("=")
            name=name.strip().lower(); value=value.strip()
            if not sep or name not in {"elements","from","to"} or name in options or not value:
                raise RuntimeError("Frost options are limited to elements=..., from=ISO_DATETIME and to=ISO_DATETIME")
            options[name]=value
        if set(options)!={"elements","from","to"}:
            raise RuntimeError("Frost queries require explicit elements, from and to filters")
        elements=options["elements"].split(",")
        if not 1<=len(elements)<=5 or any(not re.fullmatch(r"[A-Za-z][A-Za-z0-9_() .-]{1,79}",e.strip()) for e in elements):
            raise RuntimeError("Frost requires 1-5 explicit element identifiers")
        try:
            start=dt.datetime.fromisoformat(options["from"].replace("Z","+00:00"))
            end=dt.datetime.fromisoformat(options["to"].replace("Z","+00:00"))
        except ValueError:
            raise RuntimeError("Frost from/to must be valid ISO-8601 date-times") from None
        if start.tzinfo is None or end.tzinfo is None or end<=start or (end-start).total_seconds()>31*86400:
            raise RuntimeError("Frost time range must be timezone-aware, ordered and no wider than 31 days")
        client_id=os.getenv("AOC_FROST_CLIENT_ID","").strip()
        if not client_id:
            raise RuntimeError("Frost requires the user-supplied AOC_FROST_CLIENT_ID environment variable")
        token=base64.b64encode((client_id+":").encode()).decode()
        params={"sources":source,"referencetime":options["from"]+"/"+options["to"],"elements":",".join(e.strip() for e in elements),"timeoffsets":"default","levels":"default","qualities":"0,1,2,3,4","format":"jsonld"}
        url=_url("https://frost.met.no/observations/v0.jsonld",params)
        payload=_json(url,headers={"Accept":"application/json","Authorization":"Basic "+token})
        if not isinstance(payload,dict) or not isinstance(payload.get("data"),list):
            raise RuntimeError("MET Norway Frost returned an unexpected observations response")
        rows=payload["data"]
        payload["data"]=rows[:_limit(n)]
        payload["returned_sources"]=min(len(rows),_limit(n))
        payload["source_record_count"]=len(rows)
        return "MET Norway Frost API",url,{"response":payload,"attribution":"Norwegian Meteorological Institute (MET Norway); NLOD 2.0 / CC BY 4.0 as applicable","limits":{"stations":1,"elements":5,"period_days":31,"response_bytes":MAX_BYTES}}
    if cap=="crossref" and q.strip().lower().startswith("whoafro:"):
        spec=q.strip()[len("whoafro:"):]
        if spec.lower().startswith("indicators:"):
            term=spec.split(":",1)[1].strip()
            if not term: raise RuntimeError("use whoafro:indicators:SEARCH_TERM")
            url="https://data.afro.who.int/api/indicators"
            payload=_json(url)
            if not isinstance(payload,list): raise RuntimeError("WHO AFRO indicator catalog returned an unexpected response")
            needle=term.casefold()
            rows=[]
            for item in payload:
                if not isinstance(item,dict): continue
                text=" ".join(str(item.get(k,"")) for k in ("indicator_code","dataset_table","column_name","indicator_name","name","description"))
                if needle in text.casefold():
                    rows.append({k:item[k] for k in ("indicator_code","dataset_table","column_name","indicator_name","name","description","example_url") if k in item})
            return "WHO AFRO Regional Data Hub indicator catalog",url,{"total_indicators":len(payload),"match_count":len(rows),"results":rows[:_limit(n)]}
        if spec.lower().startswith("data:"):
            fields=spec.split(":",1)[1].split("|")
            if len(fields) not in (2,3): raise RuntimeError("use whoafro:data:DATASET|INDICATOR[|PERIOD], e.g. whoafro:data:dpc_who_gho_malaria|MALARIA_CONF_CASES|Y/2020/2024")
            dataset,indicator=(x.strip() for x in fields[:2])
            if not re.fullmatch(r"[A-Za-z0-9_]{1,120}",dataset) or not re.fullmatch(r"[A-Za-z0-9_]{1,120}",indicator):
                raise RuntimeError("WHO AFRO dataset and indicator codes must contain only letters, digits and underscores")
            path=["ck","ic",dataset]
            if len(fields)==3 and fields[2].strip():
                period=fields[2].strip()
                if not re.fullmatch(r"(?:Y|W|M|D)/[0-9]{1,8}(?:/[0-9]{1,8})?",period):
                    raise RuntimeError("WHO AFRO period must use Y/YYYY[/YYYY], W/YYYYWW[/YYYYWW], M/YYYYMM[/YYYYMM], or D/YYYYMMDD[/YYYYMMDD]")
                path.extend(period.split("/"))
            path.append(indicator+".json")
            url="https://data.afro.who.int/api/data/"+"/".join(urllib.parse.quote(x,safe="") for x in path)
            payload=_json(url)
            if isinstance(payload,list):
                return "WHO AFRO Regional Data Hub public indicator API",url,{"rows":payload[:_limit(n)],"returned_rows":min(len(payload),_limit(n)),"source_row_count":len(payload),"note":"public aggregate indicator data; cite the Data Hub and the source listed in the returned dataset"}
            return "WHO AFRO Regional Data Hub public indicator API",url,payload
        raise RuntimeError("use whoafro:indicators:SEARCH_TERM or whoafro:data:DATASET|INDICATOR[|PERIOD]")
    if cap=="crossref" and q.strip().lower().startswith("govinfo:"): return _govinfo_search(q.strip()[len("govinfo:"):],n)
    if cap=="crossref" and q.strip().lower().startswith("gbif:"): return _gbif_taxon(q.strip()[len("gbif:"):],n)
    if cap=="crossref" and q.strip().lower().startswith("census:"): return _census_search(q.strip()[len("census:"):],n)
    if cap=="crossref" and q.strip().lower().startswith("worldbank:"):
        fields=q.strip()[len("worldbank:"):].split(",")
        if len(fields)!=4: raise RuntimeError("use worldbank:ISO3,INDICATOR_CODE,START_YEAR,END_YEAR")
        try: start_year,end_year=int(fields[2]),int(fields[3])
        except ValueError: raise RuntimeError("World Bank years must be integers") from None
        from aoc.providers import world_bank
        result=world_bank.get_indicator(country=fields[0].strip(),indicator=fields[1].strip(),start_year=start_year,end_year=end_year,per_page=_limit(n))
        return "World Bank Indicators API v2",world_bank.API_BASE+"/country/"+fields[0].strip().upper()+"/indicator/"+fields[1].strip(),result
    if cap=="crossref":
        query=q.strip()
        if query.lower().startswith("openalex:"):
            search=query.split(":",1)[1].strip()
            if not search: raise RuntimeError("use openalex:SEARCH TERMS to query OpenAlex")
            u=_url("https://api.openalex.org/works",{"search":search,"per-page":_limit(n)})
            return "OpenAlex API",u,_json(u).get("results",[])
        if query.lower().startswith("crossref:"):
            query=query.split(":",1)[1].strip()

        headers={"User-Agent":UA}
        contact=os.getenv("CROSSREF_MAILTO") or os.getenv("AOC_CONTACT_EMAIL")
        if contact:
            if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",contact):
                raise RuntimeError("CROSSREF_MAILTO must be a valid contact email address")
            headers["User-Agent"]=UA+" mailto:"+contact
        fields="DOI,title,author,published,container-title,type,URL,is-referenced-by-count,license,created,updated"
        if query.lower().startswith("doi:"):
            doi=query.split(":",1)[1].strip()
            if not re.fullmatch(r"10\.\d{4,9}/[^\s]+",doi):
                raise RuntimeError("Crossref DOI query must use doi:10.xxxx/suffix")
            u="https://api.crossref.org/works/"+urllib.parse.quote(doi,safe="")
            message=_json(u,headers=headers).get("message",{})
            return "Crossref REST API",u,[{k:message.get(k) for k in fields.split(",") if k in message}]
        year_filter={}
        if query.lower().startswith("year:") and "|" in query:
            selector,query=query.split("|",1)
            year=selector.split(":",1)[1].strip()
            if not re.fullmatch(r"19[0-9]{2}|20[0-9]{2}",year):
                raise RuntimeError("Crossref year filter must be year:YYYY|search terms")
            year_filter["filter"]="from-pub-date:"+year+"-01-01,until-pub-date:"+year+"-12-31"
        params={"query.bibliographic":query.strip(),"rows":_limit(n),"select":fields}
        params.update(year_filter)
        u=_url("https://api.crossref.org/works",params)
        payload=_json(u,headers=headers).get("message",{})
        return "Crossref REST API",u,payload.get("items",[])[:n]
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
    if cap in {"ckan","crossref","gdelt"} and q.strip().lower().startswith("govinfo:"): return _govinfo_search(q.strip()[len("govinfo:"):],n)
    if cap=="ckan" and q.strip().lower().startswith("gbif:"): return _gbif_taxon(q.strip()[len("gbif:"):],n)
    if cap=="ckan" and q.strip().lower().startswith("census:"): return _census_search(q.strip()[len("census:"):],n)
    if cap=="ckan" and q.strip().lower().startswith("fema:"): return _fema_search(q.strip()[len("fema:"):],n)
    if cap=="ckan" and q.strip().lower().startswith("noaa:"):
        query=q.strip()[len("noaa:"):]
        from aoc.providers import noaa_cdo
        if query.lower()=="datasets":
            result=noaa_cdo.get_datasets(limit=_limit(n))
            return "NOAA NCEI Climate Data Online API v2",noaa_cdo.API_BASE+"/datasets",result
        if query.lower().startswith("stations:"):
            dataset_id=query.split(":",1)[1].strip()
            if not dataset_id: raise RuntimeError("use noaa:stations:DATASET_ID")
            result=noaa_cdo.get_stations(datasetid=dataset_id,limit=_limit(n))
            return "NOAA NCEI Climate Data Online API v2",noaa_cdo.API_BASE+"/stations",result
        if query.lower().startswith("data:"):
            fields=query.split(":",1)[1].split("|")
            if len(fields)!=3: raise RuntimeError("use noaa:data:DATASET_ID|START_DATE|END_DATE")
            result=noaa_cdo.get_data(datasetid=fields[0].strip(),start_date=fields[1].strip(),end_date=fields[2].strip(),limit=_limit(n))
            return "NOAA NCEI Climate Data Online API v2",noaa_cdo.API_BASE+"/data",result
        raise RuntimeError("use noaa:datasets, noaa:stations:DATASET_ID, or noaa:data:DATASET_ID|START_DATE|END_DATE")
    if cap=="ckan" and q.strip().lower().startswith("worldbank:"):
        fields=q.strip()[len("worldbank:"):].split(",")
        if len(fields)!=4: raise RuntimeError("use worldbank:ISO3,INDICATOR_CODE,START_YEAR,END_YEAR")
        try: start_year,end_year=int(fields[2]),int(fields[3])
        except ValueError: raise RuntimeError("World Bank years must be integers") from None
        from aoc.providers import world_bank
        result=world_bank.get_indicator(country=fields[0].strip(),indicator=fields[1].strip(),start_year=start_year,end_year=end_year,per_page=_limit(n))
        return "World Bank Indicators API v2",world_bank.API_BASE+"/country/"+fields[0].strip().upper()+"/indicator/"+fields[1].strip(),result
    if cap=="ckan":
        query=q.strip()
        if query.lower().startswith("hdx:"):
            query=query.split(":",1)[1].strip()
            host="https://data.humdata.org"
            provider="Humanitarian Data Exchange CKAN API"
        elif query.lower().startswith("datagov:"):
            query=query.split(":",1)[1].strip()
            host="https://catalog.data.gov"
            provider="Data.gov CKAN API"
        else:
            host="https://catalog.data.gov"
            provider="Data.gov CKAN API"
        if not query: raise RuntimeError("provide search terms after hdx: or datagov:")
        u=_url(host+"/api/3/action/package_search",{"q":query,"rows":_limit(n)})
        payload=_json(u)
        if not payload.get("success",False): raise RuntimeError("CKAN catalog returned an unsuccessful package_search response")
        return provider,u,payload.get("result",{}).get("results",[])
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
        if q.strip().lower().startswith(("nvd:","cve:")): return _nvd_search(q.strip(),n)
        u="https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
        rows=_json(u).get("vulnerabilities",[])
        return "CISA KEV public catalog",u,[x for x in rows if q.casefold() in json.dumps(x).casefold()][:n]
    if cap=="osv":
        if q.strip().lower().startswith("spdx:"): return _spdx_search(q.strip()[len("spdx:"):],n)
        if q.strip().lower().startswith("scorecard:"): return _scorecard_lookup(q.strip()[len("scorecard:"):])
        if q.strip().lower().startswith(("nvd:","cve:")): return _nvd_search(q.strip(),n)
        body=json.dumps({"package":{"name":q,"ecosystem":"PyPI"}}).encode()
        u="https://api.osv.dev/v1/query"
        return "OSV vulnerability API",u,_json(u,body,{"Content-Type":"application/json"}).get("vulns",[])[:n]
    if cap=="sec":
        query=q.strip()
        headers={"User-Agent":os.getenv("AOC_SEC_USER_AGENT",UA),"Accept-Encoding":"gzip, deflate"}
        if query.lower().startswith("facts:"):
            parts=query.split(":")
            if len(parts)!=3:
                raise RuntimeError("use facts:CIK:US_GAAP_CONCEPT, for example facts:0000320193:Revenues")
            cik_value,concept=parts[1].strip(),parts[2].strip()
            if not re.fullmatch(r"[0-9]{1,10}",cik_value):
                raise RuntimeError("SEC facts lookup requires a numeric CIK of up to 10 digits")
            if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]{0,99}",concept):
                raise RuntimeError("SEC facts concept must be one us-gaap concept identifier")
            cik=cik_value.zfill(10)
            u="https://data.sec.gov/api/xbrl/companyfacts/CIK"+cik+".json"
            payload=_json(u,headers=headers)
            company_facts=payload.get("facts",{}).get("us-gaap",{})
            fact=company_facts.get(concept)
            if not isinstance(fact,dict):
                raise RuntimeError("SEC us-gaap concept was not found for this filer")
            units=fact.get("units",{})
            if not isinstance(units,dict) or not units:
                raise RuntimeError("SEC concept has no reported unit observations")
            observations={}
            for unit in sorted(units)[:3]:
                values=units.get(unit,[])
                if not isinstance(values,list):
                    continue
                observations[unit]=[
                    {key:item[key] for key in ("fy","fp","form","filed","end","val","frame") if key in item}
                    for item in values[-n:] if isinstance(item,dict)
                ]
            return "SEC EDGAR Company Facts API",u,{"company_name":payload.get("entityName"),
                "cik":cik,"taxonomy":"us-gaap","concept":concept,"label":fact.get("label"),
                "description":fact.get("description"),"units":observations,
                "note":"Standardized company-reported XBRL facts only. Values retain their reported periods and units; this is not an investment recommendation, audited interpretation, or substitute for reading the underlying filing."}
        if query.lower().startswith(("cik:","ticker:")):
            selector,value=query.split(":",1)
            value=value.strip()
            if selector.lower()=="cik":
                if not re.fullmatch(r"[0-9]{1,10}",value): raise RuntimeError("use cik: followed by a numeric SEC CIK (up to 10 digits)")
                cik=value.zfill(10)
            else:
                if not re.fullmatch(r"[A-Za-z0-9.-]{1,12}",value): raise RuntimeError("use ticker: followed by one public company ticker")
                ticker_rows=list(_json("https://www.sec.gov/files/company_tickers.json",headers=headers).values())
                match=next((x for x in ticker_rows if str(x.get("ticker","")).casefold()==value.casefold()),None)
                if not match: raise RuntimeError("SEC ticker was not found in the current company ticker map")
                cik=str(match.get("cik_str","")).zfill(10)
            u="https://data.sec.gov/submissions/CIK"+cik+".json"
            company=_json(u,headers=headers)
            recent=company.get("filings",{}).get("recent",{})
            accession=recent.get("accessionNumber",[]) if isinstance(recent,dict) else []
            keys=("filingDate","reportDate","form","primaryDocument","primaryDocDescription","fileNumber","items")
            filings=[]
            for i,accession_number in enumerate(accession[:n]):
                row={"accession_number":accession_number}
                for key in keys:
                    values=recent.get(key,[])
                    if isinstance(values,list) and i<len(values) and values[i] not in (None,""):
                        row[key]=values[i]
                filings.append(row)
            profile={key:company.get(key) for key in ("cik","name","entityType","sic","sicDescription","tickers","exchanges","category","fiscalYearEnd","stateOfIncorporation","stateOfIncorporationDescription") if company.get(key) is not None}
            return "SEC EDGAR Company Submissions API",u,{"company":profile,"recent_filings":filings,"filings_available":len(accession)}
        u="https://www.sec.gov/files/company_tickers.json"
        rows=list(_json(u,headers=headers).values())
        return "SEC EDGAR issuer metadata",u,[x for x in rows if query.casefold() in (str(x.get("title",""))+" "+str(x.get("ticker",""))).casefold()][:n]
    if cap=="fdic":
        if q.strip().lower().startswith("ecb:"):
            from aoc.providers import ecb_supervised
            provider, source_url, records = ecb_supervised.run(q, n)
            return provider, source_url, records
        if q.strip().lower().startswith("bis:"):
            from aoc.providers import bis_sdmx
            provider, records = bis_sdmx.run(q.strip()[4:], n)
            return provider, "https://stats.bis.org/api-doc/v2/", records
        from aoc.providers import fdic_bankfind
        source_url, records = fdic_bankfind.run(q, n)
        return "FDIC BankFind Suite API", source_url, records
    if cap=="food" and q.strip().lower().startswith("prices:"):
        spec=q.strip()[len("prices:"):].strip()
        parts=[part.strip() for part in spec.split("|")]
        name=parts[0] if parts else ""
        if not name or len(name)>100 or any(ord(ch)<32 for ch in name):
            raise RuntimeError("product name must contain 1-100 printable characters; use prices:PRODUCT_NAME[|currency=USD|since=YYYY-MM-DD|until=YYYY-MM-DD]")
        options={}
        for part in parts[1:]:
            key,sep,value=part.partition("="); key=key.strip().lower(); value=value.strip()
            if not sep or key not in {"currency","since","until"} or key in options or not value:
                raise RuntimeError("Open Prices options: currency=ISO-4217, since=YYYY-MM-DD, until=YYYY-MM-DD")
            options[key]=value
        if "currency" in options and not re.fullmatch(r"[A-Z]{3}",options["currency"]):
            raise RuntimeError("Open Prices currency must be a three-letter uppercase currency code")
        if ("since" in options) != ("until" in options):
            raise RuntimeError("Open Prices date filtering requires both since and until")
        if "since" in options:
            try:
                start=dt.date.fromisoformat(options["since"]); end=dt.date.fromisoformat(options["until"])
            except ValueError:
                raise RuntimeError("Open Prices dates must use valid YYYY-MM-DD calendar dates") from None
            if end<start or (end-start).days>366:
                raise RuntimeError("Open Prices date range must be ordered and no wider than 367 days")
        params={"product_name":name,"size":str(min(_limit(n),50)),"page":"1"}
        if "currency" in options: params["currency"]=options["currency"]
        if "since" in options:
            params["date__gte"]=options["since"]; params["date__lte"]=options["until"]
        u=_url("https://prices.openfoodfacts.org/api/v1/prices",params)
        payload=_json(u,headers={"Accept":"application/json"})
        if not isinstance(payload,dict) or not isinstance(payload.get("items"),list):
            raise RuntimeError("Open Prices returned an unexpected paginated response")
        allowed=("type","product_code","product_name","category_tag","labels_tags","origins_tags","price","price_without_discount","price_is_discounted","discount_type","currency","date","updated")
        rows=[]
        for item in payload["items"][:min(_limit(n),50)]:
            if not isinstance(item,dict): continue
            product=item.get("product",{}) if isinstance(item.get("product"),dict) else {}
            row={key:item[key] for key in allowed if key in item}
            if "product_name" not in row and product.get("product_name"): row["product_name"]=product["product_name"]
            if "product_code" not in row and product.get("code"): row["product_code"]=product["code"]
            if "category_tag" not in row and product.get("categories_tags"): row["category_tag"]=product["categories_tags"][:10]
            if "labels_tags" not in row and product.get("labels_tags"): row["labels_tags"]=product["labels_tags"][:10]
            rows.append(row)
        return "Open Prices public read API",u,{"pagination":{key:payload.get(key) for key in ("page","pages","size","total") if key in payload},"results":rows,"attribution":"Open Prices / Open Food Facts; database reuse is subject to ODbL attribution and share-alike requirements. Product images and contributed content may have separate terms.","limits":{"requests_per_call":1,"page_size":50,"max_records":50,"date_window_days":367,"response_bytes":MAX_BYTES},"privacy":"Only minimized product, price, currency and date fields are returned. Owner identifiers/comments, proof records, store identifiers, addresses and coordinates are excluded."}
    if cap=="food":
        u=_url("https://world.openfoodfacts.org/cgi/search.pl",{"search_terms":q,"search_simple":1,"action":"process","json":1,"page_size":_limit(n)})
        return "Open Food Facts API",u,_json(u).get("products",[])
    if cap=="coingecko" and q.strip().lower().startswith("opensea:"):
        key=os.getenv("OPENSEA_API_KEY","").strip()
        if not key: raise RuntimeError("set OPENSEA_API_KEY for OpenSea collection metadata")
        parts=q.strip().split(":")
        if len(parts)!=3 or parts[1].lower() not in {"collection","stats"} or not re.fullmatch(r"[A-Za-z0-9-]{1,100}",parts[2]):
            raise RuntimeError("use opensea:collection:SLUG or opensea:stats:SLUG; wallet/account lookups are not supported")
        slug=parts[2]
        endpoint="collections/"+urllib.parse.quote(slug,safe="-")
        if parts[1].lower()=="stats": endpoint+="/stats"
        url="https://api.opensea.io/api/v2/"+endpoint
        payload=_json(url,headers={"x-api-key":key,"Accept":"application/json"})
        if parts[1].lower()=="stats":
            total=payload.get("total",{}) if isinstance(payload,dict) else {}
            intervals=payload.get("intervals",[]) if isinstance(payload,dict) else []
            allowed={"volume","sales","average_price","floor_price","floor_price_symbol","volume_symbol","interval"}
            return "OpenSea Marketplace API v2",url,{"total":{k:v for k,v in total.items() if k in allowed},"intervals":[{k:v for k,v in item.items() if k in allowed} for item in intervals[:n] if isinstance(item,dict)],"note":"aggregate collection statistics only; no wallet or owner lookups"}
        collection=payload.get("collection",payload) if isinstance(payload,dict) else {}
        fields=("collection","name","description","image_url","banner_image_url","category","is_disabled","is_nsfw","safelist_status","opensea_url","project_url","discord_url","telegram_url","twitter_username")
        result={k:collection[k] for k in fields if k in collection}
        if isinstance(result.get("description"),str): result["description"]=result["description"][:1200]
        contracts=collection.get("contracts",[])
        if isinstance(contracts,list):
            result["contracts"]=[{k:c[k] for k in ("chain","address","token_standard") if k in c} for c in contracts[:20] if isinstance(c,dict)]
        fees=collection.get("fees",[])
        if isinstance(fees,list):
            result["fees"]=[{k:item[k] for k in ("fee","fee_type") if k in item} for item in fees[:20] if isinstance(item,dict)]
        return "OpenSea Marketplace API v2",url,result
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
    if cap=="openc" and q.strip().lower().startswith("usaspending:"):
        term=q.strip()[len("usaspending:"):].strip()
        if not term or len(term)>200: raise RuntimeError("use usaspending:KEYWORD (1-200 characters)")
        url="https://api.usaspending.gov/api/v2/search/spending_by_award/"
        body={"filters":{"keywords":[term],"award_type_codes":["A","B","C","D"]},
              "fields":["Award ID","Description","Start Date","End Date","Award Amount","Awarding Agency","Awarding Sub Agency","Funding Agency","Funding Sub Agency","Contract Award Type","Award Type"],
              "limit":_limit(n),"page":1,"sort":"Award Amount","order":"desc","subawards":False}
        payload=_json(url,json.dumps(body).encode("utf-8"),{"Content-Type":"application/json","Accept":"application/json"})
        results=payload.get("results",[]) if isinstance(payload,dict) else []
        safe_fields=("Award ID","Description","Start Date","End Date","Award Amount","Awarding Agency","Awarding Sub Agency","Funding Agency","Funding Sub Agency","Contract Award Type","Award Type")
        safe_results=[{key:item[key] for key in safe_fields if key in item} for item in results if isinstance(item,dict)]
        return "USAspending.gov public award search API",url,{"results":safe_results[:_limit(n)],"page_metadata":payload.get("page_metadata",{}),"note":"public award-level metadata only; recipient names, recipient identifiers, recipient locations and individual-recipient searches are excluded"}
    if cap=="openc" and q.strip().lower().startswith("findtender:"):
        return _findtender(q.strip()[len("findtender:"):],n)
    if cap=="openc":
        query=q.strip()
        registry="https://data.open-contracting.org"
        if query.lower().startswith("release:"):
            spec=query.split(":",1)[1]
            selector,sep,keyword=spec.partition("|")
            match=re.fullmatch(r"([0-9]{1,6})@((?:19|20)[0-9]{2})",selector.strip())
            if not match:
                raise RuntimeError("use release:PUBLICATION_ID@YEAR|optional keyword, e.g. release:68@2024|solar")
            publication_id,year=match.groups()
            download=_url(registry+"/en/publication/"+publication_id+"/download",{"name":year+".jsonl.gz"})
            compressed=_get(download)
            try:
                with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as stream:
                    raw=stream.read(MAX_BYTES+1)
            except (OSError,EOFError):
                raise RuntimeError("OCP publication download was not a valid gzip JSONL file") from None
            if len(raw)>MAX_BYTES:
                raise RuntimeError("decompressed OCDS release exceeds the 5 MiB processing limit; use a smaller publication/year")
            rows=[]
            needle=keyword.strip().casefold()
            for line in raw.splitlines():
                if not line.strip(): continue
                try: record=json.loads(line.decode("utf-8"))
                except (ValueError,UnicodeDecodeError): continue
                if needle and needle not in json.dumps(record,ensure_ascii=False,default=str).casefold(): continue
                rows.append(record)
                if len(rows)>=_limit(n): break
            return "OCP Data Registry compiled OCDS releases",download,rows
        needle=query.split(":",1)[1].strip() if query.lower().startswith("dataset:") else query
        metadata=_json(registry+"/publications.json")
        if not isinstance(metadata,list): raise RuntimeError("OCP Data Registry returned an unexpected publications catalog")
        terms=needle.casefold()
        rows=[]
        for item in metadata:
            if not isinstance(item,dict): continue
            haystack=" ".join(str(item.get(k,"")) for k in ("title","country","region","source_id","source_url","language","description")).casefold()
            if not terms or terms in haystack:
                rows.append(item)
                if len(rows)>=_limit(n): break
        return "Open Contracting Partnership Data Registry",registry+"/publications.json",rows
    if cap=="osm" and q.strip().lower().startswith("usgs-water:"): return _usgs_water_catalog(q.strip()[len("usgs-water:"):],n)
    if cap=="osm" and q.strip().lower().startswith("eonet:"): return _eonet_search(q.strip()[len("eonet:"):],n)
    if cap=="osm" and q.strip().lower().startswith("gbif:"): return _gbif_taxon(q.strip()[len("gbif:"):],n)
    if cap=="osm" and q.strip().lower().startswith("fema:"): return _fema_search(q.strip()[len("fema:"):],n)
    if cap=="osm" and q.strip().lower().startswith("usgs:"):
        parts=q.strip().split(":",1)[1].split(",")
        if len(parts) not in (2,3): raise RuntimeError("use usgs:START_DATE,END_DATE[,MIN_MAGNITUDE]")
        from aoc.providers import usgs_earthquake
        magnitude=float(parts[2]) if len(parts)==3 and parts[2].strip() else None
        result=usgs_earthquake.get_events(start_date=parts[0].strip(),end_date=parts[1].strip(),min_magnitude=magnitude,limit=_limit(n))
        return "USGS Earthquake Hazards Program",usgs_earthquake.API_URL,{"metadata":result.get("metadata",{}),"features":result.get("features",[]),"query":result.get("query",{})}
    if cap=="osm" and q.strip().lower().startswith("nws:"):
        parts=q.strip().split(":")
        from aoc.providers import nws
        if len(parts)==3 and parts[1].lower()=="alerts":
            result=nws.get_alerts(parts[2])
            features=result.get("features",[])
            result["count"]=len(features)
            result["features"]=features[:_limit(n)]
            result["truncated"]=len(features)>n
            return "US National Weather Service",_url("https://api.weather.gov/alerts/active",{"area":parts[2].upper()}),result
        if len(parts)==3 and parts[1].lower() in {"forecast","hourly"}:
            try: latitude,longitude=map(float,parts[2].split(","))
            except (TypeError,ValueError): raise RuntimeError("use nws:forecast:LAT,LON or nws:hourly:LAT,LON") from None
            result=nws.get_forecast(latitude,longitude,hourly=parts[1].lower()=="hourly")
            properties=result.get("properties",{})
            periods=properties.get("periods")
            if isinstance(periods,list):
                properties["periods"]=periods[:_limit(n)]
                properties["periods_truncated"]=len(periods)>n
            return "US National Weather Service",result.get("forecast_url"),result
        raise RuntimeError("use nws:forecast:LAT,LON, nws:hourly:LAT,LON, or nws:alerts:US_STATE")
    if cap=="osm" and q.strip().lower().startswith("openmeteo:"):
        selector,sep,dates=q.strip().split(":",1)[1].partition("|")
        if not sep: raise RuntimeError("use openmeteo:LAT,LON|START_DATE,END_DATE")
        try: latitude,longitude=map(float,selector.split(","))
        except (TypeError,ValueError): raise RuntimeError("Open-Meteo coordinates must be LAT,LON") from None
        date_parts=[x.strip() for x in dates.split(",")]
        if len(date_parts)!=2: raise RuntimeError("Open-Meteo date range must be START_DATE,END_DATE")
        from aoc.providers import open_meteo
        result=open_meteo.get_historical_weather(latitude,longitude,start_date=date_parts[0],end_date=date_parts[1])
        for period in ("hourly","daily"):
            block=result.get("data",{}).get(period)
            if isinstance(block,dict):
                original=len(block.get("time",[])) if isinstance(block.get("time"),list) else 0
                result["data"][period]={key:(value[:_limit(n)] if isinstance(value,list) else value) for key,value in block.items()}
                result["data"][period+"_truncated"]=original>n
        return "Open-Meteo Historical Weather API",result.get("source_url"),result
    if cap=="osm" and q.strip().lower().startswith("openaq:"):
        parts=q.strip().split(":")
        from aoc.providers import openaq
        if len(parts)==3 and parts[1].lower()=="locations":
            target=parts[2].strip()
            if re.fullmatch(r"[A-Za-z]{2}",target):
                result=openaq.get_locations(iso=target,limit=_limit(n))
            else:
                coords=target.split(",")
                if len(coords) not in (2,3): raise RuntimeError("use openaq:locations:ISO2 or openaq:locations:LAT,LON[,RADIUS_METERS]")
                radius=int(coords[2]) if len(coords)==3 else 1000
                result=openaq.get_locations(coordinates=",".join(coords[:2]),radius=radius,limit=_limit(n))
            return "OpenAQ API v3",result.get("retrieved_from"),result
        if len(parts)==3 and parts[1].lower()=="measurements":
            fields=parts[2].split("|")
            if not fields or not fields[0].isdigit(): raise RuntimeError("use openaq:measurements:SENSOR_ID[|DATETIME_FROM|DATETIME_TO]")
            from_value=fields[1].strip() if len(fields)>1 and fields[1].strip() else None
            to_value=fields[2].strip() if len(fields)>2 and fields[2].strip() else None
            result=openaq.get_measurements(int(fields[0]),datetime_from=from_value,datetime_to=to_value,limit=_limit(n))
            return "OpenAQ API v3",result.get("retrieved_from"),result
        raise RuntimeError("use openaq:locations:ISO2 or openaq:locations:LAT,LON[,RADIUS_METERS], or openaq:measurements:SENSOR_ID")
    if cap=="osm" and q.strip().lower().startswith("transit:"):
        api_key=os.getenv("TRANSITLAND_API_KEY")
        if not api_key:
            raise RuntimeError("set TRANSITLAND_API_KEY for Transitland v2 feed discovery; the API requires an API key")
        query=q.strip()[len("transit:"):].strip()
        params={"limit":_limit(n),"spec":"gtfs","format":"json"}
        if query.lower().startswith("search:"):
            params["search"]=query.split(":",1)[1].strip()
        elif query.lower().startswith("onestop:"):
            onestop=query.split(":",1)[1].strip()
            if not re.fullmatch(r"[A-Za-z0-9~-]{3,100}",onestop):
                raise RuntimeError("Transitland Onestop ID must be a valid feed identifier")
            params["onestop_id"]=onestop
        elif query.lower().startswith("spec:"):
            selector,_,term=query.partition("|")
            spec=selector.split(":",1)[1].strip().lower()
            if spec not in {"gtfs","gtfs-rt","gbfs","mds"}:
                raise RuntimeError("Transitland spec must be gtfs, gtfs-rt, gbfs, or mds")
            params["spec"]=spec
            if term.strip(): params["search"]=term.strip()
        elif query.lower().startswith("near:"):
            selector,_,term=query.partition("|")
            try: lat,lon,radius=map(float,selector.split(":",1)[1].split(","))
            except (TypeError,ValueError): raise RuntimeError("use transit:near:LAT,LON,RADIUS_METERS|optional search text") from None
            if not (-90<=lat<=90 and -180<=lon<=180 and 0<radius<=100000):
                raise RuntimeError("Transitland near query requires valid WGS84 coordinates and a radius up to 100 km")
            params.update({"lat":lat,"lon":lon,"radius":int(radius)})
            if term.strip(): params["search"]=term.strip()
        elif query.lower().startswith("bbox:"):
            selector,_,term=query.partition("|")
            try: west,south,east,north=map(float,selector.split(":",1)[1].split(","))
            except (TypeError,ValueError): raise RuntimeError("use transit:bbox:WEST,SOUTH,EAST,NORTH|optional search text") from None
            if not (-180<=west<east<=180 and -90<=south<north<=90):
                raise RuntimeError("Transitland bbox requires WEST,SOUTH,EAST,NORTH WGS84 bounds")
            params["bbox"]=",".join(str(x) for x in (west,south,east,north))
            if term.strip(): params["search"]=term.strip()
        else:
            params["search"]=query
        if not params.get("search") and not params.get("onestop_id") and not any(k in params for k in ("lat","bbox")):
            raise RuntimeError("provide a Transitland search term, Onestop ID, near point, or bounding box")
        u=_url("https://transit.land/api/v2/rest/feeds",params)
        payload=_json(u,headers={"apikey":api_key,"Accept":"application/json"})
        feeds=payload.get("feeds",[]) if isinstance(payload,dict) else []
        if not isinstance(feeds,list):
            raise RuntimeError("Transitland returned an unexpected feeds response")
        fields=("id","onestop_id","spec","name","languages","tags","urls")
        rows=[]
        for feed in feeds[:n]:
            if not isinstance(feed,dict): continue
            item={k:feed[k] for k in fields if k in feed}
            license_data=feed.get("license")
            if isinstance(license_data,dict):
                item["license"]={k:license_data[k] for k in ("spdx_identifier","url","use_without_attribution","create_derived_product","redistribution_allowed","commercial_use_allowed","share_alike_optional","attribution_text","attribution_instructions") if k in license_data}
            state=feed.get("feed_state")
            if isinstance(state,dict) and isinstance(state.get("feed_version"),dict):
                version=state["feed_version"]
                item["active_feed_version"]={k:version[k] for k in ("id","sha1","url","fetched_at","earliest_calendar_date","latest_calendar_date") if k in version}
            versions=feed.get("feed_versions")
            if isinstance(versions,list):
                item["recent_feed_versions"]=[{k:v[k] for k in ("id","sha1","url","fetched_at","earliest_calendar_date","latest_calendar_date") if k in v} for v in versions[:3] if isinstance(v,dict)]
            authorization=feed.get("authorization")
            if isinstance(authorization,dict):
                item["feed_authorization"]={k:authorization[k] for k in ("type","info_url") if k in authorization}
            rows.append(item)
        return "Transitland v2 REST API (GTFS, GTFS-Realtime and GBFS feed registry)",u,rows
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
        if q.strip().lower().startswith("playwright:"):
            return _playwright_audit(q.strip().split(":",1)[1])
        if q.strip().lower().startswith("n8n:"):
            return _n8n_readonly(q.strip()[len("n8n:"):],n)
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
                txt=target.read_text(encoding="utf-8",errors="replace"); words=re.findall(r"\b[\w'-]+\b",txt.casefold()); results.append({"op":op,"path":target.name,"characters":len(txt),"words":len(words)})
            elif op=="csv-profile" and target.is_file() and target.stat().st_size<=MAX_BYTES:
                with target.open(encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
                results.append({"op":op,"path":target.name,"rows":len(rows),"columns":list(rows[0]) if rows else []})
            else: raise RuntimeError("unsupported workflow step or unreadable local input: "+str(op))
        return [{"workflow":p.name,"steps":results,"execution":"local declarative operations only"}]
    if cap=="media":
        kind,sep,filename=q.partition(":")
        kind=kind.lower()
        if kind not in {"audio","video"} or not sep: raise RuntimeError("local media query must specify audio:FILE or video:FILE")
        p=Path(filename).expanduser()
        if not p.is_file() or p.stat().st_size>MAX_BYTES: raise RuntimeError("provide one local media file up to 5 MiB")
        base={"file":p.name,"bytes":p.stat().st_size,"mime":mimetypes.guess_type(p.name)[0],"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
        ffprobe=shutil.which("ffprobe")
        if not ffprobe:
            base["metadata_reader"]="ffprobe unavailable"
            base["note"]="install the ffmpeg package to inspect codec and stream metadata; no media content is uploaded"
            return [base]
        entries="format=format_name,duration,size,bit_rate:stream=codec_type,codec_name,profile,width,height,sample_rate,channels,channel_layout,avg_frame_rate,r_frame_rate,pix_fmt,sample_fmt,bits_per_sample,bits_per_raw_sample,level"
        try:
            result=subprocess.run([ffprobe,"-v","error","-show_entries",entries,"-of","json",str(p.resolve())],capture_output=True,text=True,timeout=10,check=False)
        except subprocess.TimeoutExpired:
            raise RuntimeError("ffprobe exceeded the 10-second local processing limit") from None
        if result.returncode!=0: raise RuntimeError("ffprobe could not parse the supplied media file")
        try: parsed=json.loads(result.stdout)
        except json.JSONDecodeError: raise RuntimeError("ffprobe returned invalid JSON metadata") from None
        streams=parsed.get("streams",[]) if isinstance(parsed,dict) else []
        wanted="audio" if kind=="audio" else "video"
        selected=[{k:v for k,v in item.items() if k in {"codec_type","codec_name","profile","width","height","sample_rate","channels","channel_layout","avg_frame_rate","r_frame_rate","pix_fmt","sample_fmt","bits_per_sample","bits_per_raw_sample","level"}} for item in streams if isinstance(item,dict) and item.get("codec_type") in ({"audio"} if kind=="audio" else {"audio","video"})]
        if not any(item.get("codec_type")==wanted for item in selected):
            raise RuntimeError("supplied file does not contain the requested "+kind+" stream")
        base.update({"metadata_reader":"ffprobe","format":{k:v for k,v in (parsed.get("format") or {}).items() if k in {"format_name","duration","size","bit_rate"}},"streams":selected[:_limit(n)],"note":"local technical media metadata only; embedded tags, GPS, creator identity and media content are not extracted"})
        return [base]
    if cap=="file":
        if q.strip().lower().startswith("arrow:"):
            return _arrow_convert(q.split(":",1)[1].strip())
        if q.strip().lower().startswith("tika:"):
            return _tika_local_metadata(q.split(":",1)[1].strip())
        archive_mode=q.strip().lower().startswith("archive:")
        filename=q.split(":",1)[1].strip() if archive_mode else q
        p=Path(filename).expanduser()
        if not p.is_file() or p.stat().st_size>MAX_BYTES: raise RuntimeError("provide one local file up to 5 MiB")
        b=p.read_bytes()
        if archive_mode:
            try:
                with zipfile.ZipFile(p) as archive:
                    infos=archive.infolist()
            except (zipfile.BadZipFile,OSError):
                raise RuntimeError("archive: requires a valid ZIP file; archive contents are never extracted") from None
            if len(infos)>10000: raise RuntimeError("ZIP central directory exceeds the 10,000-entry metadata limit")
            entries=[]
            for info in infos[:n]:
                name=re.sub(r"[\x00-\x1f\x7f]","?",info.filename)[:240]
                parts=name.replace("\\","/").split("/")
                entries.append({"name":name,"bytes":info.file_size,"compressed_bytes":info.compress_size,"compression":info.compress_type,"directory":info.is_dir(),"encrypted":bool(info.flag_bits&1),"path_traversal_name":name.startswith("/") or ".." in parts})
            total_uncompressed=sum(info.file_size for info in infos)
            return [{"file":p.name,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"archive_format":"ZIP","entry_count":len(infos),"total_uncompressed_bytes":total_uncompressed,"entries":entries,"entries_truncated":len(infos)>n,"note":"central-directory metadata only; no archive entry is extracted or executed"}]
        return [{"name":p.name,"bytes":len(b),"mime":mimetypes.guess_type(p.name)[0],"sha256":hashlib.sha256(b).hexdigest(),"note":"local-only; no upload"}]
    if cap=="text":
        if q.strip().lower().startswith("google-nlp:"):
            return _google_sentiment(q.split(":",1)[1])
        source=Path(q).expanduser()
        if source.is_file():
            if source.stat().st_size>MAX_BYTES: raise RuntimeError("provide a local text file up to 5 MiB")
            t=source.read_text(encoding="utf-8",errors="replace")
            filename=source.name
        else:
            t=q
            filename=None
        words=re.findall(r"\b[\w'-]+\b",t.casefold())
        bigrams=Counter(zip(words,words[1:]))
        trigrams=Counter(zip(words,words[1:],words[2:]))
        emails=len(re.findall(r"(?i)\b[^\s@]+@[^\s@]+\.[^\s@]+\b",t))
        urls=len(re.findall(r"(?i)\bhttps?://[^\s]+",t))
        phones=len(re.findall(r"(?<!\w)(?:\+?\d[\d(). -]{5,}\d)(?!\w)",t))
        return [{"file":filename,"characters":len(t),"lines":len(t.splitlines()),"paragraphs":len([x for x in re.split(r"\n\s*\n",t) if x.strip()]),"sentences":len(re.findall(r"[.!?]+",t)),"words":len(words),"unique_words":len(set(words)),"lexical_diversity":round(len(set(words))/len(words),4) if words else 0.0,"average_word_length":round(sum(map(len,words))/len(words),2) if words else 0.0,"top_terms":Counter(x for x in words if len(x)>2).most_common(20),"top_bigrams":[{"terms":" ".join(k),"count":v} for k,v in bigrams.most_common(10)],"top_trigrams":[{"terms":" ".join(k),"count":v} for k,v in trigrams.most_common(10)],"contact_pattern_counts":{"email_like":emails,"url_like":urls,"phone_like":phones},"sha256":hashlib.sha256(t.encode()).hexdigest(),"privacy_note":"aggregate text statistics and pattern counts only; no contact values are extracted"}]
    if cap=="csv":
        if q.strip().lower().startswith("arrow:"):
            return _arrow_convert(q.split(":",1)[1].strip())
        if q.strip().lower().startswith("duckdb:"):
            return _duckdb_csv_profile(q.split(":",1)[1].strip())
        p=Path(q).expanduser()
        if not p.is_file() or p.stat().st_size>MAX_BYTES: raise RuntimeError("provide a local CSV up to 5 MiB")
        with p.open(encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
        cols=list(rows[0]) if rows else []
        profiles={}
        for column in cols:
            values=[str(row.get(column,"")).strip() for row in rows if str(row.get(column,"")).strip()]
            nonempty=len(values)
            if not values: inferred="empty"
            elif all(value.casefold() in {"true","false"} for value in values): inferred="boolean"
            elif all(re.fullmatch(r"[+-]?[0-9]+",value) for value in values): inferred="integer"
            elif all(_is_number(value) for value in values): inferred="number"
            else:
                try:
                    for value in values: dt.date.fromisoformat(value)
                    inferred="date"
                except ValueError: inferred="text"
            item={"inferred_type":inferred,"nonempty":nonempty,"nulls":len(rows)-nonempty,"distinct_values":len(set(values))}
            if inferred in {"integer","number"}:
                numbers=[float(value) for value in values]
                item["numeric_summary"]={"min":min(numbers),"max":max(numbers),"mean":round(statistics.mean(numbers),6),"median":statistics.median(numbers),"population_stddev":round(statistics.pstdev(numbers),6) if len(numbers)>1 else 0.0}
            profiles[column]=item
        row_counts=Counter(tuple(str(row.get(column,"")) for column in cols) for row in rows)
        duplicate_excess=sum(count-1 for count in row_counts.values() if count>1)
        return [{"file":p.name,"bytes":p.stat().st_size,"rows":len(rows),"columns":cols,"duplicate_rows":duplicate_excess,"column_profiles":profiles,"privacy_note":"aggregate statistics only; row values are not returned"}]
    if cap=="password":
        if not q.strip().lower().startswith("sample:"):
            raise RuntimeError("use sample:TEST_ONLY_VALUE with a synthetic sample; never paste a real password or credential")
        sample=q.split(":",1)[1]
        if not sample: raise RuntimeError("provide a non-empty synthetic sample after sample:")
        classes=[r"[a-z]",r"[A-Z]",r"\d",r"[^A-Za-z0-9]"]; count=sum(bool(re.search(x,sample)) for x in classes)
        pool=sum(v for p,v in zip(classes,[26,26,10,33]) if re.search(p,sample))
        entropy=len(sample)*math.log2(max(1,pool))
        return [{"length":len(sample),"character_classes":count,"estimated_entropy_bits":round(entropy,1),"assessment":"weak" if len(sample)<12 or count<3 else "review uniqueness","note":"offline estimate on a synthetic sample only; no password validation, reuse checks, remote lookup, cracking or credential testing"}]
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
    if cap=="tools":
        selector=q.strip().lower()
        if selector=="qemu:inventory":
            entries=[]
            for name in ("qemu-system-aarch64","qemu-system-x86_64","qemu-img"):
                binary=shutil.which(name)
                if not binary:
                    entries.append({"tool":name,"installed":False})
                    continue
                try:
                    version=subprocess.run([binary,"--version"],capture_output=True,text=True,timeout=5,check=False)
                    item={"tool":name,"installed":version.returncode==0,"version":(version.stdout or version.stderr).splitlines()[0][:180] if (version.stdout or version.stderr) else None}
                    if name.startswith("qemu-system-") and version.returncode==0:
                        machines=subprocess.run([binary,"-machine","help"],capture_output=True,text=True,timeout=5,check=False)
                        machine_names=[]
                        for line in (machines.stdout or "").splitlines():
                            match=re.match(r"^\s*([A-Za-z0-9_.+-]+)\s+",line)
                            if match and match.group(1).lower() not in {"name","supported"}:
                                machine_names.append(match.group(1))
                        item["machine_types"]=machine_names[:50]
                        item["machine_types_truncated"]=len(machine_names)>50
                    entries.append(item)
                except subprocess.TimeoutExpired:
                    entries.append({"tool":name,"installed":True,"status":"metadata-command-timeout"})
            return [{"engine":"QEMU local capability inventory","tools":entries,"scope":"read-only executable/version/machine-type discovery; no guest VM, image or payload is launched"}]
        if selector=="libvirt:inventory":
            virsh=shutil.which("virsh")
            if not virsh: return [{"engine":"libvirt/virsh","installed":False,"scope":"local read-only hypervisor discovery"}]
            def run_virsh(args):
                try:
                    result=subprocess.run([virsh,"-c","qemu:///system",*args],capture_output=True,text=True,timeout=8,check=False,env={**os.environ,"LC_ALL":"C"})
                    if result.returncode!=0: return {"error":"command-unavailable-or-permission-denied"}
                    return {"output":result.stdout[:12000]}
                except subprocess.TimeoutExpired:
                    return {"error":"command-timeout"}
            version=run_virsh(["version"])
            node=run_virsh(["nodeinfo"])
            domains=run_virsh(["list","--all","--name"])
            resources={}
            if "output" in node:
                for line in node["output"].splitlines():
                    match=re.match(r"^\s*(CPU model|CPU\(s\)|CPU frequency|CPU socket\(s\)|Core\(s\) per socket|Thread\(s\) per core|NUMA cell\(s\)|Memory size):\s*(.*?)\s*$",line)
                    if match: resources[match.group(1)]=match.group(2)[:100]
            domain_count=sum(bool(line.strip()) for line in domains.get("output","").splitlines()) if "output" in domains else None
            version_lines=version.get("output","").splitlines() if "output" in version else []
            return [{"engine":"libvirt local hypervisor inventory","installed":True,"connection":"qemu:///system","version":version_lines[:5],"host_resources":resources,"defined_domain_count":domain_count,"domain_names_exposed":False,"nodeinfo_status":"available" if "output" in node else node.get("error"),"domain_list_status":"available" if "output" in domains else domains.get("error"),"scope":"read-only local hypervisor metadata; guest names, disks, console output, snapshots and guest execution are not accessed"}]
        kind=selector.partition(":")[2] if selector.startswith("tools:") else "all"
        catalogs={
            "emulators":["qemu-system-aarch64","qemu-system-x86_64","qemu-img","bochs","dosbox","dosbox-staging","pcsx2","retroarch","rpcs3","mupen64plus","flycast"],
            "virtualization":["virsh","virt-install","VBoxManage","vmrun","prlctl","podman","docker","incus","lxc","firecracker","cloud-hypervisor"]
        }
        if kind not in {"all","emulators","virtualization"}: raise RuntimeError("use tools, tools:emulators, tools:virtualization, qemu:inventory, or libvirt:inventory")
        selected=(catalogs["emulators"]+catalogs["virtualization"]) if kind=="all" else catalogs[kind]
        found=[{"tool":name,"path":shutil.which(name),"category":"emulator" if name in catalogs["emulators"] else "virtualization"} for name in selected if shutil.which(name)]
        return [{"requested_category":kind,"installed_count":len(found),"installed_tools":found[:n],"scope":"local executable discovery only; no virtual machines or containers are started"}]
    if cap=="image":
        p=Path(q).expanduser()
        if not p.is_file() or p.stat().st_size>MAX_BYTES: raise RuntimeError("provide one local image up to 5 MiB")
        b=p.read_bytes(); dims=None; metadata={}; reader="built-in image header parser"
        if b.startswith(b"\x89PNG\r\n\x1a\n") and len(b)>=24: dims={"width":int.from_bytes(b[16:20],"big"),"height":int.from_bytes(b[20:24],"big")}
        elif b[:2]==b"\xff\xd8":
            i=2
            while i+9<len(b):
                if b[i]!=255: i+=1; continue
                marker=b[i+1]; size=int.from_bytes(b[i+2:i+4],"big")
                if marker in (192,193,194,195,197,198,199,201,202,203,205,206,207): dims={"height":int.from_bytes(b[i+5:i+7],"big"),"width":int.from_bytes(b[i+7:i+9],"big")}; break
                if size<2: break
                i+=2+size
        exiftool=shutil.which("exiftool")
        if exiftool:
            try:
                result=subprocess.run([exiftool,"-j","-n","-G1",str(p.resolve())],capture_output=True,text=True,timeout=10,check=False)
            except subprocess.TimeoutExpired:
                raise RuntimeError("ExifTool exceeded the 10-second local processing limit") from None
            if result.returncode!=0: raise RuntimeError("ExifTool could not read the supplied image")
            try: parsed=json.loads(result.stdout)
            except json.JSONDecodeError: raise RuntimeError("ExifTool returned invalid JSON metadata") from None
            if isinstance(parsed,list) and parsed and isinstance(parsed[0],dict):
                allowed={"FileType","MIMEType","ImageWidth","ImageHeight","Orientation","Make","Model","LensModel","Software","ColorSpace","Compression","Megapixels","Duration","FrameRate"}
                for key,value in parsed[0].items():
                    name=key.rsplit(":",1)[-1]
                    if name in allowed and isinstance(value,(str,int,float,bool)):
                        metadata[name]=str(value)[:200] if isinstance(value,str) else value
                reader="ExifTool (GPS, serial numbers, owner names, comments and file paths omitted)"
        opencv_metrics={"status":"not-installed"}
        try:
            import cv2
            if dims and dims["width"]>0 and dims["height"]>0 and dims["width"]*dims["height"]<=40000000:
                image=cv2.imread(str(p.resolve()),cv2.IMREAD_UNCHANGED)
                if image is not None:
                    if len(image.shape)==2: gray=image
                    elif image.shape[2]==4: gray=cv2.cvtColor(image,cv2.COLOR_BGRA2GRAY)
                    else: gray=cv2.cvtColor(image,cv2.COLOR_BGR2GRAY)
                    mean,stddev=cv2.meanStdDev(gray)
                    opencv_metrics={"mean_luminance":round(float(mean[0][0]),3),"luminance_stddev":round(float(stddev[0][0]),3),"laplacian_variance":round(float(cv2.Laplacian(gray,cv2.CV_64F).var()),3),"note":"technical image quality metrics only; no object, face or identity recognition"}
                    reader+=" + OpenCV"
                else: opencv_metrics={"status":"image-decode-unavailable"}
            else: opencv_metrics={"status":"skipped-unknown-or-over-40-megapixel-dimensions"}
        except ImportError:
            pass
        except Exception:
            opencv_metrics={"status":"opencv-analysis-unavailable"}
        return [{"file":p.name,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"dimensions":dims,"metadata_reader":reader,"metadata":metadata,"opencv_metrics":opencv_metrics,"note":"local non-biometric image metadata and quality metrics only; sensitive location and identity fields are excluded"}]
    if cap=="web" and q.strip().lower().startswith("cdp:"):
        return _cdp_local_metadata(q.strip().split(":",1)[1].lower())
    if cap=="web" and q.strip().lower().startswith("playwright:"):
        return _playwright_audit(q.strip().split(":",1)[1])
    if cap=="web" and q.strip().lower().startswith("tls:"):
        target=q.strip().split(":",1)[1].strip()
        parsed=urllib.parse.urlparse(target if "://" in target else "https://"+target)
        if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password or parsed.port not in (None,443):
            raise RuntimeError("use tls:HOST or tls:https://HOST for an authorized public HTTPS hostname on port 443")
        host=parsed.hostname.encode("idna").decode("ascii").lower().rstrip(".")
        try:
            addresses={ipaddress.ip_address(item[4][0]) for item in socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)}
        except OSError:
            raise RuntimeError("TLS hostname DNS lookup failed") from None
        if not addresses or any(not address.is_global for address in addresses):
            raise RuntimeError("TLS inspection is restricted to globally routable public hosts")
        address=next(iter(addresses))
        context=ssl.create_default_context()
        try:
            with socket.create_connection((str(address),443),timeout=10) as raw:
                with context.wrap_socket(raw,server_hostname=host) as conn:
                    cert=conn.getpeercert()
                    der=conn.getpeercert(binary_form=True)
                    san=[value for kind,value in cert.get("subjectAltName",[]) if kind=="DNS"][:100]
                    return [{"host":host,"resolved_address":str(address),"tls_version":conn.version(),"cipher":conn.cipher(),"certificate":{"subject":cert.get("subject"),"issuer":cert.get("issuer"),"not_before":cert.get("notBefore"),"not_after":cert.get("notAfter"),"dns_subject_alt_names":san,"sha256":hashlib.sha256(der).hexdigest()},"certificate_validation":"passed"}]
        except ssl.SSLCertVerificationError:
            raise RuntimeError("TLS certificate verification failed for the requested public host") from None
        except (OSError,ssl.SSLError,TimeoutError):
            raise RuntimeError("could not complete a verified TLS handshake with the requested public host") from None
    if cap=="web":
        u=urllib.parse.urlparse(q)
        if u.scheme!="https" or not u.hostname or u.username or u.password or u.port not in (None,443):
            raise RuntimeError("requires an HTTPS URL on port 443 for a domain you own or are authorized to assess")
        try:
            addresses={ipaddress.ip_address(item[4][0]) for item in socket.getaddrinfo(u.hostname,443,type=socket.SOCK_STREAM)}
        except OSError:
            raise RuntimeError("authorized HTTPS hostname DNS lookup failed") from None
        if not addresses or any(not address.is_global for address in addresses):
            raise RuntimeError("browser analysis is restricted to globally routable public hosts")
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self,req,fp,code,msg,headers,newurl): return None
        try:
            opener=urllib.request.build_opener(NoRedirect)
            request=urllib.request.Request(q,headers={"User-Agent":UA},method="HEAD")
            with opener.open(request,timeout=15) as response:
                allowed={"server","content-type","content-security-policy","strict-transport-security","x-content-type-options","x-frame-options","referrer-policy","permissions-policy"}
                return [{"status":response.status,"headers":{k:v for k,v in response.headers.items() if k.lower() in allowed}}]
        except Exception: raise RuntimeError("authorized HTTPS endpoint could not be inspected without following redirects") from None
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
    if sector_id in {"audio","video"} and query.strip().lower().startswith("file:"):
        provider="AOC local ffprobe media metadata"; records=_local("media",sector_id+":"+query.strip()[5:],n); source=None
    elif sector_id in {"os-emulators","virtual-machines"} and (query.strip().lower()=="tools" or query.strip().lower().startswith(("tools:","qemu:","libvirt:"))):
        provider="AOC local virtualization tool discovery"; records=_local("tools",query,n); source=None
    elif cap in {"file","text","csv","vega","workflow","password","redact","aliases","phone","email","secrets","aggregate","privacy","tools","web","image","translation"}:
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
