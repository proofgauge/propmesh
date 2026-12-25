from pathlib import Path
import sys,hashlib,json,time
p=Path(__file__).resolve().parent;h=p.parent/'propmesh-earthenware-lower-form-research/exact_shell_proof.py';assert hashlib.sha256(h.read_bytes()).hexdigest()=='fce413d89b56903421fbc9bf312355c3988a61133b61fea32758e5fa2e476e3e'
sys.path.insert(0,str(h.parent));import exact_shell_proof as E
r=json.loads((p/'build-evidence.json').read_text());assert r['gates']['preliminary_geometry'] and r['gates']['actual_source_phase'];assert json.loads((p/'projection-evidence.json').read_text())['pass_all'];assert hashlib.sha256((p/'phase.glb').read_bytes()).hexdigest()==r['candidate_sha256'];E.units();E.broad_units();E.thickness_units();v,f,d=E.rd(p/'phase.glb');assert len(v)==39682 and len(f)==79360;E.link_check(v,f);assert E.check_mesh(v,f,d);assert E.thickness(v,f,d);print('EXACT_PASS',d,flush=True)
