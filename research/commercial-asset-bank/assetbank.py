"""Metadata-only rights-aware asset catalog. Python standard library, no network.

A license disposition is not legal clearance or proof an asset was imported.
The manifest will not mark an item ready unless acquisition, validation and
third-party review have explicit evidence. No asset downloads, EULA acceptance,
remote execution, or raw redistribution are performed by this program.
"""
from __future__ import annotations
import argparse,csv,datetime as dt,json,re,sqlite3,sys,ipaddress,unicodedata,math,tempfile,os,hashlib
from contextlib import closing
from pathlib import Path,PurePosixPath
from urllib.parse import urlsplit

LICENSE_CLEAR={"CC0-1.0","PD-media","CC-BY-4.0"}
LICENSE_CONDITIONAL={"CC-BY-SA-4.0","FAB-STANDARD","PDL-1.0"}
LICENSE_DENIED={"UNKNOWN","NC-RESTRICTED","CC-BY-NC","CC-BY-NC-SA","CC-BY-ND","EDITORIAL"}
ALLOWED_SCOPES={"provider_original_assets","media_individual","metadata_only"}
ALLOWED_PROJECTS={"cpu-youtube","bible-props","propmesh-reference"}
ALLOWED_KINDS={"3d_model","pbr_texture","hdri","reference_photos","point_cloud","city_dataset"}
ALLOWED_COSTS={"free_verified","provider_free_unchecked","paid","unknown"}
ALLOWED_ACQUISITION={"metadata_only"} # V1 cannot attest real file acquisition
ALLOWED_REVIEW={"review_required","blocked"}
ALLOWED_SECURITY={"not_downloaded","blocked"}
SAFE_ID=re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{1,180}$")
SAFE_MD5=re.compile(r"^[0-9a-f]{32}$")
SAFE_SHA=re.compile(r"^[0-9a-f]{64}$")
SAFE_DEPENDENCY_EXT={".gltf",".bin",".jpg",".jpeg",".png",".webp",".ktx2",".dds",".exr"}
SAFE_PATH_CHARS=re.compile(r"^[A-Za-z0-9._/-]+$")
WINDOWS_RESERVED={"CON","PRN","AUX","NUL",*[f"COM{i}" for i in range(1,10)],*[f"LPT{i}" for i in range(1,10)]}
SOURCE_HOSTS={
 "polyhaven":{"polyhaven.com"},"ambientcg":{"ambientcg.com"},"fab-quixel":{"www.fab.com"},
 "smithsonian":{"3d.si.edu"},"sketchfab":{"sketchfab.com"},"nabunken":{"sketchfab.com","www.nabunken.go.jp"},
 "plateau":{"www.mlit.go.jp","front.geospatial.jp","www.geospatial.jp"},"europeana":{"www.europeana.eu"},
 "openheritage3d":{"openheritage3d.org"},"scan-the-world":{"www.myminifactory.com"},"met":{"www.metmuseum.org"}
}
EVIDENCE_HOSTS={
 "polyhaven":{"polyhaven.com","api.polyhaven.com"},"ambientcg":{"docs.ambientcg.com","ambientcg.com"},"fab-quixel":{"www.fab.com","quixel.com"},
 "smithsonian":{"3d.si.edu","www.si.edu"},"sketchfab":{"sketchfab.com","api.sketchfab.com"},"nabunken":{"api.sketchfab.com","sketchfab.com","www.nabunken.go.jp"},
 "plateau":{"www.mlit.go.jp","front.geospatial.jp","www.geospatial.jp"},"europeana":{"pro.europeana.eu","www.europeana.eu"},
 "openheritage3d":{"openheritage3d.org"},"scan-the-world":{"www.myminifactory.com","creator.myminifactory.com","cdn.myminifactory.com"},"met":{"www.metmuseum.org","collectionapi.metmuseum.org"}
}
LIC_URL={
 "CC0-1.0":"https://creativecommons.org/publicdomain/zero/1.0/",
 "CC-BY-4.0":"https://creativecommons.org/licenses/by/4.0/",
 "CC-BY-SA-4.0":"https://creativecommons.org/licenses/by-sa/4.0/",
 "PD-media":"https://www.si.edu/openaccess/faq",
 "PDM":"https://creativecommons.org/publicdomain/mark/1.0/",
 "FAB-STANDARD":"https://www.fab.com/eula",
 "PDL-1.0":"https://www.mlit.go.jp/plateau/site-policy/"
}
COMMERCIAL_BY_LICENSE={
 "CC0-1.0":{"allowed"},"PD-media":{"allowed"},"CC-BY-4.0":{"allowed_with_credit"},
 "CC-BY-SA-4.0":{"conditional_review"},"PDM":{"reference_only"},"FAB-STANDARD":{"conditional_eula"},"PDL-1.0":{"conditional_review"}
}
RAW_POLICIES={"allowed_on_copyright_terms","standalone_not_allowed","not_applicable","conditional_review"}
SOURCE_PINS={
 "smithsonian:2011.61":("smithsonian","https://3d.si.edu/object/3d/82adf5d6-5ec4-46cc-9e68-6a4d7c5ea824","https://3d.si.edu/object/3d/82adf5d6-5ec4-46cc-9e68-6a4d7c5ea824","PD-media","media_individual"),
 "nabunken:6235A":("nabunken","https://sketchfab.com/3d-models/6235a-8ac2c0dc500f4477ad31ccfd82a106f3","https://api.sketchfab.com/v3/models/8ac2c0dc500f4477ad31ccfd82a106f3","CC-BY-4.0","media_individual"),
 "fab:378f57ef-1450-4c1d-b96f-2e2cc6f10b27":("fab-quixel","https://www.fab.com/listings/378f57ef-1450-4c1d-b96f-2e2cc6f10b27","https://www.fab.com/p/agents/listings/378f57ef-1450-4c1d-b96f-2e2cc6f10b27","FAB-STANDARD","media_individual"),
 "ambientcg:PavingStones036":("ambientcg","https://ambientcg.com/a/PavingStones036","https://docs.ambientcg.com/license/","CC0-1.0","provider_original_assets"),
 "met:327555":("met","https://www.metmuseum.org/art/collection/search/327555","https://collectionapi.metmuseum.org/public/collection/v1/objects/327555","PDM","media_individual"),
 "met:545762":("met","https://www.metmuseum.org/art/collection/search/545762","https://collectionapi.metmuseum.org/public/collection/v1/objects/545762","PDM","media_individual"),
 "met:473394":("met","https://www.metmuseum.org/art/collection/search/473394","https://collectionapi.metmuseum.org/public/collection/v1/objects/473394","PDM","media_individual"),
 "met:552612":("met","https://www.metmuseum.org/art/collection/search/552612","https://www.metmuseum.org/art/collection/search/552612","PDM","media_individual")
}



class CatalogError(ValueError):pass

def https_url(url:str,hosts=None)->bool:
    if not isinstance(url,str) or len(url)>2048 or "\\" in url or any(c.isspace() or unicodedata.category(c).startswith("C") for c in url):return False
    try:
        p=urlsplit(url);host=p.hostname
        if p.scheme!="https" or not host or p.username is not None or p.password is not None or p.fragment or p.port not in (None,443):return False
        if not re.fullmatch(r"[a-z0-9.-]+",host) or "." not in host or host.startswith(".") or host.endswith("."):return False
        try:ipaddress.ip_address(host);return False
        except ValueError:pass
        if hosts is not None and host not in hosts:return False
        return True
    except (ValueError,TypeError):return False

def clean_text(v,allow_empty=False):
    return isinstance(v,str) and (bool(v.strip()) or allow_empty) and not any(unicodedata.category(c).startswith("C") for c in v)

def safe_path(name):
    if not isinstance(name,str) or len(name)>240 or not SAFE_PATH_CHARS.fullmatch(name):return False
    parts=name.split("/")
    return all(0<len(p)<=255 and p not in {"",".",".."} and not p.endswith(".") and p.split(".")[0].upper() not in WINDOWS_RESERVED for p in parts) and PurePosixPath(name).suffix.lower() in SAFE_DEPENDENCY_EXT
def require(ok,msg):
    if not ok:raise CatalogError(msg)

PROVIDERS_SHA256={"4c0372b6090c93569130791db1a61a538e4414bf804298089fbb78e1848692ba"}
CATALOG_SHA256={"86fbfeb38c8fa552cef9e0871d35f9f125db8f2986c12bcf19c32cc3f6c8cd81","504e2a4c183bf7ad76e91504772f188fb5883298aae6c12cdb46829762f26a2c"}

def load_json(path:Path,expected_sha256s=None):
    def unique_keys(pairs):
        d={}
        for k,v in pairs:
            require(k not in d,f"Duplicate JSON key: {k}");d[k]=v
        return d
    try:
        require(not path.is_symlink() and path.is_file() and path.stat().st_size<=25_000_000,"Catalog must be an ordinary bounded local JSON file")
        def finite_float(value):
            x=float(value);require(math.isfinite(x),"Non-finite JSON float");return x
        raw=path.read_bytes()
        require(len(raw)<=25_000_000,'Catalog size limit exceeded')
        if expected_sha256s is not None:require(hashlib.sha256(raw).hexdigest() in expected_sha256s,'Unreviewed catalog snapshot; do not trust its license claims')
        return json.loads(raw.decode('utf-8'),object_pairs_hook=unique_keys,parse_float=finite_float,parse_constant=lambda x: (_ for _ in ()).throw(CatalogError("Non-finite JSON number")))
    except (OSError,ValueError,TypeError,RecursionError) as exc:raise CatalogError(f"Invalid catalog: {exc}") from exc

def validate(db:dict, providers:dict)->dict:
    def finite_tree(x,depth=0):
        require(depth<24,"JSON nesting exceeds catalog limit")
        if isinstance(x,float):require(math.isfinite(x),"Nonfinite number")
        elif isinstance(x,dict):
            for k,v in x.items():require(isinstance(k,str),"Invalid key");finite_tree(v,depth+1)
        elif isinstance(x,list):
            for v in x:finite_tree(v,depth+1)
        else:require(x is None or isinstance(x,(str,int,bool)),"Unsupported JSON type")
    finite_tree(db);finite_tree(providers)
    require(isinstance(db,dict) and set(db)=={"schema_version","verified_on","source_snapshot_count","filtered_count","metadata_only","assets","quarantine"},"Unknown or missing catalog fields")
    require(type(db["schema_version"]) is int and db["schema_version"]==1 and db["metadata_only"] is True,"Unsupported catalog schema")
    require(isinstance(db["assets"],list) and isinstance(db["quarantine"],list),"Assets and quarantine must be arrays")
    require(type(db["source_snapshot_count"]) is int and type(db["filtered_count"]) is int and 0<=db["filtered_count"]<=db["source_snapshot_count"],"Invalid snapshot counts")
    require(isinstance(providers,dict) and type(providers.get("schema_version")) is int and providers["schema_version"]==1 and isinstance(providers.get("providers"),list),"Unsupported provider schema")
    require(all(isinstance(p,dict) and clean_text(p.get("id")) for p in providers["providers"]),"Invalid provider records")
    names={p["id"]:p for p in providers["providers"]}
    require(len(names)==len(providers["providers"]),"Duplicate provider")
    try:
        day=dt.date.fromisoformat(db["verified_on"]);require(day<=dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date(),"Future catalog date")
    except (ValueError,TypeError) as e:raise CatalogError("Invalid catalog date") from e
    qids=set();qurls=set()
    for q in db["quarantine"]:
        require(isinstance(q,dict) and set(q)=={"id","provider","source_url","reason","license_id"} and clean_text(q.get("id")) and clean_text(q.get("reason")) and https_url(q.get("source_url")),"Invalid quarantine record")
        require(q["id"] not in qids,"Duplicate quarantine ID");qids.add(q["id"]);qu=urlsplit(q["source_url"]);qurls.add((qu.hostname,qu.path.rstrip("/")))
    ids=set();result={}
    allowed_fields={"id","provider","title","category","kind","method","source_url","creator","license_id","license_url","license_evidence","license_scope","verified_on","price_status","commercial_license","raw_redistribution_license","acquisition_state","requires_user_eula_acceptance","third_party_rights","security_review","polycount_provider","formats_verified","file_options","bible_props","notes"}
    for row in db["assets"]:
        require(isinstance(row,dict) and set(row)==allowed_fields,"Unknown or missing record fields")
        aid=row.get("id")
        require(isinstance(aid,str) and SAFE_ID.fullmatch(aid) is not None and aid not in ids and aid not in qids,"Duplicate/invalid asset id")
        ids.add(aid);result[aid]=row
        require(type(row.get("provider")) is str and row["provider"] in names,f"{aid}: unknown provider")
        pid=row["provider"];lic=row.get("license_id")
        require(https_url(row.get("source_url"),SOURCE_HOSTS.get(pid,set())),f"{aid}: invalid official source URL")
        require(https_url(row.get("license_evidence"),EVIDENCE_HOSTS.get(pid,set())),f"{aid}: invalid official evidence URL")
        require(type(lic) is str and lic in LIC_URL and row.get("license_url")==LIC_URL[lic],f"{aid}: license ID and official URL do not match")
        require(type(row.get("commercial_license")) is str and row["commercial_license"] in COMMERCIAL_BY_LICENSE[lic],f"{aid}: license disposition mismatch")
        require(type(row.get("raw_redistribution_license")) is str and row["raw_redistribution_license"] in RAW_POLICIES,f"{aid}: invalid raw license policy")
        if lic=="FAB-STANDARD":
            require(row["raw_redistribution_license"]=="standalone_not_allowed" and row.get("requires_user_eula_acceptance") is True,f"{aid}: Fab restriction mismatch")
        if pid=="polyhaven":
            require(aid.startswith("polyhaven:") and row["source_url"]=="https://polyhaven.com/a/"+aid.split(":",1)[1] and row["license_evidence"]=="https://polyhaven.com/license" and lic=="CC0-1.0",f"{aid}: Poly Haven asset/evidence mismatch")
        if pid=="fab-quixel":
            require(aid.startswith("fab:") and row["source_url"]=="https://www.fab.com/listings/"+aid.split(":",1)[1],f"{aid}: Fab asset mismatch")
        require(clean_text(row.get("title")) and clean_text(row.get("category")) and clean_text(row.get("method")),f"{aid}: missing title/category/method")
        require(not any((urlsplit(row[k]).hostname,urlsplit(row[k]).path.rstrip("/")) in qurls for k in ("source_url","license_evidence")),f"{aid}: quarantined source reused")
        if pid=="polyhaven":
            require(row["license_scope"]=="provider_original_assets" and row["commercial_license"]=="allowed" and row["raw_redistribution_license"]=="allowed_on_copyright_terms" and row["requires_user_eula_acceptance"] is False and type(row.get("price_status")) is str and row["price_status"] in {"free_verified","provider_free_unchecked"},f"{aid}: provider policy mismatch")
        else:
            require((pid,row["source_url"],row["license_evidence"],lic,row["license_scope"])==SOURCE_PINS.get(aid),f"{aid}: individual evidence has not been reviewed/pinned")
        require(not urlsplit(row["source_url"]).query and not urlsplit(row["license_evidence"]).query,f"{aid}: unexpected source/evidence query")

        require(clean_text(row.get("creator"),allow_empty=lic not in {"CC-BY-4.0","CC-BY-SA-4.0"}),f"{aid}: invalid creator")
        require(clean_text(row.get("notes",""),allow_empty=True),f"{aid}: invalid notes")
        require(not any(k in row for k in ("local_sha256","acquired_from","acquisition_license_snapshot","eula_status","eula_acceptance_record","project_specific_license_review","third_party_review_evidence")),f"{aid}: V1 does not accept acquisition/clearance attestations")
        require(type(row.get("kind")) is str and row["kind"] in ALLOWED_KINDS,f"{aid}: invalid asset kind")
        require(type(row.get("license_scope")) is str and row["license_scope"] in ALLOWED_SCOPES,f"{aid}: no precise media scope")
        require(type(row.get("price_status")) is str and row["price_status"] in ALLOWED_COSTS,f"{aid}: invalid price")
        require(type(row.get("acquisition_state")) is str and row["acquisition_state"] in ALLOWED_ACQUISITION,f"{aid}: invalid acquisition state")
        require(type(row.get("requires_user_eula_acceptance")) is bool,f"{aid}: EULA flag must be boolean")
        require(type(row.get("third_party_rights")) is str and row["third_party_rights"] in ALLOWED_REVIEW,f"{aid}: rights review missing")
        require(type(row.get("security_review")) is str and row["security_review"] in ALLOWED_SECURITY,f"{aid}: file security review missing")
        require(row.get("bible_props")=="reference_only",f"{aid}: Bible external media policy violation")
        try:
            day=dt.date.fromisoformat(row["verified_on"]);require(day<=dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date(),f"{aid}: future verification date")
        except (ValueError,TypeError,KeyError) as exc:raise CatalogError(f"{aid}: invalid verification date") from exc
        poly=row.get("polycount_provider")
        require(poly is None or (type(poly) is int and 0<=poly<=100_000_000),f"{aid}: invalid polygon count")
        require(isinstance(row["formats_verified"],list) and all(isinstance(f,str) and f in {"gltf","glb","fbx","obj","usd","usdz","stl","zip","CityGML","pbr","hdri"} for f in row["formats_verified"]),f"{aid}: invalid formats")
        require(isinstance(row["file_options"],list),f"{aid}: invalid package options")
        option_ids=set()
        for option in row["file_options"]:
            require(isinstance(option,dict) and set(option)=={"format","texture_resolution","total_bytes","files","source"} and type(option["total_bytes"]) is int and isinstance(option["files"],list),f"{aid}: invalid package schema")
            require(option.get("format")=="gltf" and type(option.get("texture_resolution")) is str and option["texture_resolution"] in {"1k","2k","4k"},f"{aid}: unsupported inspected package option")
            key=(option["format"],option["texture_resolution"]);require(key not in option_ids,f"{aid}: duplicate package option");option_ids.add(key)
            require(pid=="polyhaven" and https_url(option.get("source"),{"api.polyhaven.com"}) and option["source"]=="https://api.polyhaven.com/files/"+aid.split(":",1)[1],f"{aid}: invalid package source")
            names2=set();total=0
            for f in option.get("files",[]):
                require(isinstance(f,dict) and set(f)=={"path","url","bytes","md5"},f"{aid}: invalid dependency fields")
                name=f.get("path","")
                require(safe_path(name) and name.casefold() not in names2,f"{aid}: unsafe or aliasing package path")
                names2.add(name.casefold())
                require(https_url(f.get("url"),{"dl.polyhaven.org"}),f"{aid}: unexpected inspected package CDN")
                parsed=urlsplit(f["url"])
                require(not parsed.query and re.fullmatch(r"/file/ph-assets/Models/[A-Za-z0-9_./-]+",parsed.path) is not None and not any(i in {".","..",""} for i in parsed.path[1:].split("/")) and aid.split(":",1)[1] in parsed.path.split("/"),f"{aid}: unexpected CDN asset path")
                require(type(f.get("bytes")) is int and 0<f["bytes"]<=10_000_000_000,f"{aid}: invalid package bytes")
                require(isinstance(f.get("md5"),str) and SAFE_MD5.fullmatch(f["md5"]) is not None,f"{aid}: invalid package digest")
                total+=f["bytes"]
            require(bool(names2) and total==option.get("total_bytes"),f"{aid}: package size sum mismatch")
        if row["acquisition_state"]=="local_verified":
            require(row.get("security_review")=="passed" and isinstance(row.get("local_sha256"),str) and SAFE_SHA.fullmatch(row["local_sha256"]) is not None,f"{aid}: verified local acquisition lacks digest/security evidence")
            require(https_url(row.get("acquired_from")) and bool(row.get("acquisition_license_snapshot")),f"{aid}: acquisition provenance missing")
    return result

def disposition(row,project):
    require(project in ALLOWED_PROJECTS,"Unknown project")
    # Never infer permissions from file format, zero price, or provider metadata.
    lic=row.get("license_id","UNKNOWN")
    if lic in LICENSE_DENIED or (lic not in LICENSE_CLEAR|LICENSE_CONDITIONAL|{"PDM"}) or row.get("commercial_license") in {"blocked","unknown"} or row.get("license_scope")=="metadata_only":
        return "commercial_excluded"
    if row.get("third_party_rights")=="blocked" or row.get("security_review")=="blocked":
        return "commercial_excluded"
    if project in {"bible-props","propmesh-reference"} or row.get("kind")=="reference_photos" or row.get("commercial_license")=="reference_only" or lic=="PDM":
        return "reference_only"
    if lic not in LICENSE_CLEAR|LICENSE_CONDITIONAL:
        return "commercial_excluded"
    if row.get("acquisition_state")!="local_verified":
        now=dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
        seen=dt.date.fromisoformat(row["verified_on"])
        if seen>now or (now-seen).days>90:
            return "metadata_recheck_required"
    if row.get("price_status")=="paid":
        return "paid_not_authorized"
    if row.get("price_status")!="free_verified":
        return "verify_current_free_status"
    if lic=="FAB-STANDARD" or row.get("requires_user_eula_acceptance"):
        return "user_eula_acceptance_required"
    if lic in {"CC-BY-SA-4.0","PDL-1.0"}:
        return "conditional_license_review"
    if lic=="CC-BY-4.0" and not clean_text(row.get("creator")):
        return "attribution_missing"
    if row.get("acquisition_state")!="metadata_only":
        return "local_asset_review_required"
    return "commercial_license_candidate_not_acquired"

def credit(row,changes="not yet acquired or modified"):
    # Always supply source even where attribution is optional.
    return f'{row["title"]} — {row["creator"] or "credit to source institution"}; source: {row["source_url"]}; license: {row["license_id"]} ({row["license_url"]}); changes: {changes}.'

def load(paths):
    return validate(load_json(paths.catalog,CATALOG_SHA256),load_json(paths.providers,PROVIDERS_SHA256))
def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--catalog",type=Path,default=Path(__file__).with_name("curated-assets.json"))
    p.add_argument("--providers",type=Path,default=Path(__file__).with_name("providers.json"))
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("validate")
    q=sub.add_parser("query");q.add_argument("--q",default="");q.add_argument("--project",choices=sorted(ALLOWED_PROJECTS),default="cpu-youtube");q.add_argument("--max-polygons",type=int);q.add_argument("--max-bundle-mib",type=float)
    m=sub.add_parser("manifest");m.add_argument("ids",nargs="+");m.add_argument("--project",choices=sorted(ALLOWED_PROJECTS),default="cpu-youtube");m.add_argument("--changes",default="not yet acquired or modified");m.add_argument("--require-ready",action="store_true")
    c=sub.add_parser("csv");c.add_argument("path",type=Path)
    s=sub.add_parser("sqlite");s.add_argument("path",type=Path)
    a=p.parse_args()
    try:idx=load(a)
    except CatalogError as e:print(str(e),file=sys.stderr);return 2
    if a.command=="validate":
        print(f"{len(idx)} valid metadata-only asset records; no file acquisition performed.");return 0
    if a.command=="query":
        if a.max_polygons is not None and a.max_polygons<0 or a.max_bundle_mib is not None and (not math.isfinite(a.max_bundle_mib) or a.max_bundle_mib<0):
            print("Search bounds must be finite non-negative values",file=sys.stderr);return 2
        out=[]
        for x in idx.values():
            if a.q.casefold() not in (x["title"]+" "+x["category"]+" "+x["id"]).casefold():continue
            poly=x.get("polycount_provider")
            if a.max_polygons is not None and (poly is None or poly>a.max_polygons):continue
            bytes_options=[o["total_bytes"] for o in x.get("file_options",[])];minimum=min(bytes_options) if bytes_options else None
            if a.max_bundle_mib is not None and (minimum is None or minimum>a.max_bundle_mib*1048576):continue
            out.append({"id":x["id"],"title":x["title"],"category":x["category"],"license":x["license_id"],"disposition":disposition(x,a.project),"provider_polycount":poly,"min_inspected_package_bytes":minimum,"source":x["source_url"]})
        print(json.dumps(out,ensure_ascii=False,indent=2));return 0
    if a.command=="manifest":
        if len(set(a.ids))!=len(a.ids) or any(i not in idx for i in a.ids):print("Unknown or duplicate asset id",file=sys.stderr);return 2
        rows=[{"id":i,"status":disposition(idx[i],a.project),"license":idx[i]["license_id"],"license_verified_on":idx[i]["verified_on"],"source":idx[i]["source_url"],"credit":credit(idx[i],a.changes),"file_options":idx[i]["file_options"],"raw_republication_performed":False} for i in a.ids]
        ready=all(x["status"]=="ready_for_project_under_recorded_terms" for x in rows)
        print(json.dumps({"project":a.project,"ready":ready,"metadata_only":True,"assets":rows},ensure_ascii=False,indent=2))
        return 0 if ready or not a.require_ready else 3
    if a.path.exists() or a.path.is_symlink():print("Output must be new",file=sys.stderr);return 2
    try:
        fd,tmpname=tempfile.mkstemp(prefix=".assetbank-",suffix=".tmp",dir=a.path.parent)
        os.close(fd);staging=Path(tmpname)
    except OSError as e:print(f"Cannot create staged output: {e}",file=sys.stderr);return 2
    columns=["id","title","provider","category","kind","license_id","commercial_license","price_status","source_url","license_evidence","verified_on","polycount_provider","bible_props"]
    try:
        if a.command=="csv":
            # UTF-8 with BOM for spreadsheet readers. Protect against formula
            # injection in text supplied by an external metadata record.
            def cell(x):
                s="" if x is None else str(x)
                normalized=unicodedata.normalize("NFKC",s)
                # Formula prefixes, hidden BOM/zero-width/control characters, and
                # spreadsheet whitespace tricks fail closed with an apostrophe.
                if any(unicodedata.category(c).startswith("C") for c in s) or normalized.lstrip().startswith(("=","+","-","@")):return "'"+s
                return s
            with staging.open("w",encoding="utf-8-sig",newline="") as f:
                w=csv.writer(f);w.writerow(columns+["production_disposition","min_bundle_bytes","credit"])
                for x in idx.values():
                    opts=[o["total_bytes"] for o in x["file_options"]]
                    w.writerow([cell(x.get(k)) for k in columns]+[cell(disposition(x,"cpu-youtube")),cell(min(opts) if opts else None),cell(credit(x))])
        else:
            with closing(sqlite3.connect(staging)) as db, db:
                db.executescript("CREATE TABLE assets(id TEXT PRIMARY KEY,title TEXT,provider TEXT,category TEXT,kind TEXT,license_id TEXT,source_url TEXT,status TEXT,polycount INTEGER,min_bundle_bytes INTEGER,record_json TEXT); CREATE INDEX asset_category ON assets(category); CREATE INDEX asset_status ON assets(status);")
                for x in idx.values():
                    opts=[o["total_bytes"] for o in x["file_options"]]
                    db.execute("INSERT INTO assets VALUES(?,?,?,?,?,?,?,?,?,?,?)",(x["id"],x["title"],x["provider"],x["category"],x["kind"],x["license_id"],x["source_url"],disposition(x,"cpu-youtube"),x.get("polycount_provider"),min(opts) if opts else None,json.dumps(x,ensure_ascii=False,allow_nan=False)))
        os.link(staging,a.path)
    except (OSError,sqlite3.Error,ValueError) as e:
        print(f"Cannot write or publish staged output: {e}",file=sys.stderr);return 2
    finally:
        try:staging.unlink(missing_ok=True)
        except OSError:pass
    print(f"Wrote {len(idx)} records to {a.path}");return 0
if __name__=="__main__":raise SystemExit(cli())
