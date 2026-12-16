"""Execute the unmodified Title51 native guard in its exact archived scope."""
from pathlib import Path,PurePosixPath
from datetime import datetime,timezone
import base64,hashlib,json,os,shutil,subprocess,sys,tempfile
def sha(b):return hashlib.sha256(b).hexdigest()
def run_previous_public_assertions(root,release,archivepaths):
 root=Path(root).resolve();raws={k:(root/release[k+'Path']).read_bytes() for k in ['previousFullManifest','previousMutableSnapshot','protectedManifest']}
 for key,raw in raws.items():assert sha(raw)==release[key+'Sha256']
 files=json.loads(raws['previousFullManifest'])['files'];snapshot=json.loads(raws['previousMutableSnapshot']);protected=json.loads(raws['protectedManifest'])['files'];assert len(files)==5065 and len(protected)==5047 and snapshot['previousCommit']==release['previousRepositoryCommit']
 documents=sum((json.loads((root/n).read_bytes())['documents'] for n in snapshot['registryCatalogParts']),[]);obj={k:(documents if k=='documents' else snapshot['registryMetadata'][k]) for k in snapshot['registryKeyOrder']};registry=(json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n').encode();assert sha(registry)==snapshot['registryExactBytesSHA256']
 tempbase=Path(tempfile.gettempdir()).resolve();scope=Path(tempfile.mkdtemp(prefix='NANA-law-us09-title51-previous-',dir=tempbase)).resolve();assert scope.parent==tempbase and not scope.is_symlink()
 try:
  for name,v in files.items():
   rel=PurePosixPath(name);assert not rel.is_absolute() and '..' not in rel.parts and '\\' not in name
   if name in snapshot['filesBase64']:raw=base64.b64decode(snapshot['filesBase64'][name],validate=True)
   elif name in snapshot['registryAliases']:raw=registry
   else:assert name in protected;raw=(root/name).read_bytes()
   assert sha(raw)==v['sha256'] and len(raw)==v['bytes'],name
   out=scope/name;assert out.resolve().is_relative_to(scope);out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(raw)
  args=[sys.executable,'-B','-X','utf8',str(scope/'scripts/validate_site.py')]
  if archivepaths is not None:assert len(archivepaths)==3;args.extend(str(Path(x).resolve()) for x in archivepaths)
  rtk=os.environ.get('NANA_RTK_EXECUTABLE');assert rtk;args=[rtk,'bypass',*args]
  start=datetime.now(timezone.utc).isoformat();p=subprocess.run(args,cwd=scope,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,text=True,encoding='utf-8');assert p.returncode==0,('Unmodified predecessor native guard failed',p.returncode,p.stdout,p.stderr)
  result=json.loads(p.stdout);assert result['passed'] and result['htmlPages']==2518 and result['sourceSnapshots']==2497 and result['localLinks']==40198
  if archivepaths is not None:assert result['rawOfficialSourcesReprojected']==2497 and result['retainedLeaves']==208443 and result['omissions']==5187 and result['actualPublicBodyCorruptionsRejected']==48
  result.update(originalGuardUnmodified=True,predecessorNativeExecutionUnmodified=True,replayedFromExactArchivedScope=True,archivedFilesReconstructed=5065,scratchProtectedHardlinks=0,scratchCopiedFiles=5065,previousCommit=release['previousRepositoryCommit'],nativeExitCode=p.returncode,startedAt=start,finishedAt=datetime.now(timezone.utc).isoformat());return result
 finally:
  assert scope.parent==tempbase and scope.name.startswith('NANA-law-us09-title51-previous-') and not scope.is_symlink() and scope!=tempbase;shutil.rmtree(scope)
