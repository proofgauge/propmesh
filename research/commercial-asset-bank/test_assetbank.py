import unittest,copy,json,datetime as dt
from pathlib import Path
import assetbank as a
HERE=Path(__file__).resolve().parent
class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.providers=a.load_json(HERE/'providers.json')
        self.db=a.load_json(HERE/'curated-assets.json')
        self.index=a.validate(self.db,self.providers)
        self.base=copy.deepcopy(self.index['polyhaven:ceramic_pot'])
        self.base['verified_on']=dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date().isoformat()
    def test_seed(self):
        self.assertEqual(len(self.index),16)
        self.assertEqual(a.disposition(self.base,'cpu-youtube'),'commercial_license_candidate_not_acquired')
        self.assertEqual(a.disposition(self.base,'bible-props'),'reference_only')
        self.assertEqual(a.disposition(self.index['met:327555'],'cpu-youtube'),'reference_only')
    def test_noncommercial_unknown_or_nd_never_use(self):
        for lic in ('CC-BY-NC','CC-BY-NC-SA','CC-BY-ND','UNKNOWN','EDITORIAL','made-up'):
            r={**self.base,'license_id':lic,'commercial_license':'allowed'}
            for project in a.ALLOWED_PROJECTS:self.assertEqual(a.disposition(r,project),'commercial_excluded')
    def test_metadata_is_not_asset(self):
        self.assertEqual(a.disposition({**self.base,'license_scope':'metadata_only'},'cpu-youtube'),'commercial_excluded')
    def test_fab_user_agreement(self):
        r={**self.base,'license_id':'FAB-STANDARD','requires_user_eula_acceptance':True}
        self.assertEqual(a.disposition(r,'cpu-youtube'),'user_eula_acceptance_required')
        self.assertEqual(a.disposition({**r,'eula_status':'accepted'},'cpu-youtube'),'user_eula_acceptance_required')
    def test_sa_conditional(self):
        self.assertEqual(a.disposition({**self.base,'license_id':'CC-BY-SA-4.0'},'cpu-youtube'),'conditional_license_review')
    def test_paid_blocked(self):
        self.assertEqual(a.disposition({**self.base,'price_status':'paid'},'cpu-youtube'),'paid_not_authorized')
    def test_free_unchecked(self):
        self.assertEqual(a.disposition({**self.base,'price_status':'provider_free_unchecked'},'cpu-youtube'),'verify_current_free_status')
    def test_third_party_blocked(self):
        self.assertEqual(a.disposition({**self.base,'third_party_rights':'blocked'},'cpu-youtube'),'commercial_excluded')
    def test_credit(self):
        r=copy.deepcopy(self.index['nabunken:6235A'])
        r['verified_on']=self.base['verified_on']
        self.assertIn('奈良文化財研究所',a.credit(r,'decimated and rendered'))
        self.assertEqual(a.disposition({**r,'creator':''},'cpu-youtube'),'attribution_missing')
    def test_ready_not_by_hash_alone(self):
        r={**self.base,'acquisition_state':'local_verified','local_sha256':'a'*64,'acquired_from':self.base['source_url'],'acquisition_license_snapshot':'local record','security_review':'passed'}
        self.assertEqual(a.disposition(r,'cpu-youtube'),'local_asset_review_required')
        r.update(third_party_rights='cleared',third_party_review_evidence='fixture review')
        self.assertEqual(a.disposition(r,'cpu-youtube'),'local_asset_review_required')
        d=copy.deepcopy(self.db); d['assets'][0].update(acquisition_state='local_verified',local_sha256='a'*64)
        with self.assertRaises(a.CatalogError):a.validate(d,self.providers)
    def test_duplicate_id(self):
        d=copy.deepcopy(self.db);d['assets'].append(copy.deepcopy(d['assets'][0]))
        with self.assertRaises(a.CatalogError):a.validate(d,self.providers)
    def test_path_traversal_file(self):
        d=copy.deepcopy(self.db);r=next(x for x in d['assets'] if x['file_options']);r['file_options'][0]['files'][0]['path']='../../unsafe.gltf'
        with self.assertRaises(a.CatalogError):a.validate(d,self.providers)
    def test_executable_file(self):
        d=copy.deepcopy(self.db);r=next(x for x in d['assets'] if x['file_options']);r['file_options'][0]['files'][0]['path']='bad.exe'
        with self.assertRaises(a.CatalogError):a.validate(d,self.providers)
    def test_untrusted_url(self):
        for u in ('http://example.test/x','https://user:pass@example.test/x','file:///tmp/x','javascript:evil'):
            self.assertFalse(a.https_url(u))
    def test_disallowed_cdn(self):
        d=copy.deepcopy(self.db);r=next(x for x in d['assets'] if x['file_options']);r['file_options'][0]['files'][0]['url']='https://unverified.example/x'
        with self.assertRaises(a.CatalogError):a.validate(d,self.providers)
    def test_size_mismatch(self):
        d=copy.deepcopy(self.db);r=next(x for x in d['assets'] if x['file_options']);r['file_options'][0]['total_bytes']+=1
        with self.assertRaises(a.CatalogError):a.validate(d,self.providers)
    def test_stale_metadata(self):
        old=(dt.date.fromisoformat(self.base['verified_on'])-dt.timedelta(days=91)).isoformat()
        self.assertEqual(a.disposition({**self.base,'verified_on':old},'cpu-youtube'),'metadata_recheck_required')
    def test_malformed_urls(self):
        for u in ('https://127.0.0.1/x','https://localhost/x','https://[::1]/','https://example.test:99999/','https://[::1','https://polyhaven.com\\foo'):
            self.assertFalse(a.https_url(u))
        d=copy.deepcopy(self.db);d['assets'][0]['source_url']='https://evil.example/x'
        with self.assertRaises(a.CatalogError):a.validate(d,self.providers)
    def test_path_aliases_and_windows(self):
        for name in ('C:/file.gltf','foo/CON.gltf','foo/gltf:stream.gltf','foo/./bar.gltf','foo//bar.gltf','foo/../bar.gltf','foo\\bar.gltf','./x.bin','/x.bin','script.py'):
            self.assertFalse(a.safe_path(name))
    def test_coherent_license(self):
        d=copy.deepcopy(self.db);d['assets'][0]['license_url']='https://creativecommons.org/licenses/by/4.0/'
        with self.assertRaises(a.CatalogError):a.validate(d,self.providers)
        for x in (None,'WHAT',True,{}):
            d=copy.deepcopy(self.db);d['assets'][0]['commercial_license']=x
            with self.assertRaises(a.CatalogError):a.validate(d,self.providers)
    def test_schema_exact_types(self):
        for field,value in [('schema_version',True),('assets',{}),('assets',None),('assets',[1])]:
            d=copy.deepcopy(self.db);d[field]=value
            with self.assertRaises(a.CatalogError):a.validate(d,self.providers)
        for field,value in [('category',None),('category',{}),('verified_on','2099-01-01'),('local_sha256','a'*64),('third_party_rights','cleared'),('security_review',True),('unknown',float('inf'))]:
            d=copy.deepcopy(self.db);d['assets'][0][field]=value
            with self.assertRaises(a.CatalogError):a.validate(d,self.providers)
    def test_package_bytes_boolean(self):
        d=copy.deepcopy(self.db);r=next(x for x in d['assets'] if x['file_options']);r['file_options'][0]['total_bytes']=True
        with self.assertRaises(a.CatalogError):a.validate(d,self.providers)
    def test_fake_acceptance(self):
        d=copy.deepcopy(self.db);r=next(x for x in d['assets'] if x['license_id']=='FAB-STANDARD');r['eula_acceptance_record']=True
        with self.assertRaises(a.CatalogError):a.validate(d,self.providers)
    def test_bypass_raw_rights(self):
        d=copy.deepcopy(self.db);r=next(x for x in d['assets'] if x['license_id']=='FAB-STANDARD');r['raw_redistribution_license']='allowed_on_copyright_terms'
        with self.assertRaises(a.CatalogError):a.validate(d,self.providers)
    def test_pinned_nc_swap(self):
        d=copy.deepcopy(self.db)
        r=next(x for x in d["assets"] if x["provider"]=="smithsonian")
        r["source_url"]=r["license_evidence"]="https://3d.si.edu/object/3d/a5ff50ac-5914-4816-a63e-c9b13123eeb1"
        with self.assertRaises(a.CatalogError):a.validate(d,self.providers)
    def test_fab_cc0_swap(self):
        d=copy.deepcopy(self.db);r=next(x for x in d["assets"] if x["provider"]=="fab-quixel")
        r.update(license_id="CC0-1.0",license_url="https://creativecommons.org/publicdomain/zero/1.0/",commercial_license="allowed",raw_redistribution_license="allowed_on_copyright_terms",requires_user_eula_acceptance=False)
        with self.assertRaises(a.CatalogError):a.validate(d,self.providers)
    def test_pinned_source_mismatch(self):
        d=copy.deepcopy(self.db);r=next(x for x in d["assets"] if x["provider"]=="nabunken")
        r["source_url"]="https://sketchfab.com/nabunken"
        with self.assertRaises(a.CatalogError):a.validate(d,self.providers)
    def test_unsafe_cdn_path_and_query(self):
        for url in ("https://dl.polyhaven.org/file/ph-assets/Models/evil.bin","https://dl.polyhaven.org/file/ph-assets/Models/gltf/1k/ceramic_pot/abc.gltf?token=bad","https://dl.polyhaven.org/file/ph-assets/Models/gltf/1k/ceramic_pot/%0a.gltf"):
            d=copy.deepcopy(self.db);r=next(x for x in d["assets"] if x["id"]=="polyhaven:ceramic_pot");r["file_options"][0]["files"][0]["url"]=url
            with self.assertRaises(a.CatalogError):a.validate(d,self.providers)
    def test_duplicate_options(self):
        d=copy.deepcopy(self.db);r=next(x for x in d["assets"] if x["id"]=="polyhaven:ceramic_pot");r["file_options"].append(copy.deepcopy(r["file_options"][0]))
        with self.assertRaises(a.CatalogError):a.validate(d,self.providers)
    def test_component_size_limit(self):
        self.assertFalse(a.safe_path("a"*250+".gltf"))
    def test_pinned_reviewed_snapshot(self):
        from tempfile import TemporaryDirectory
        self.assertEqual(a.load_json(HERE/'curated-assets.json',a.CATALOG_SHA256),self.db)
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/'changed.json'
            p.write_bytes((HERE/'curated-assets.json').read_bytes()+b' ')
            with self.assertRaises(a.CatalogError):a.load_json(p,a.CATALOG_SHA256)
    def test_wrong_providers_digest(self):
        with self.assertRaises(a.CatalogError):a.load_json(HERE/'curated-assets.json',a.PROVIDERS_SHA256)
if __name__=='__main__':unittest.main()
