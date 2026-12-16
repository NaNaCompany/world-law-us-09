"""Execute the unmodified Title49 native guard in its exact archived scope."""
from pathlib import Path,PurePosixPath
from datetime import datetime,timezone
import base64,hashlib,json,os,shutil,subprocess,sys,tempfile
def sha(b):return hashlib.sha256(b).hexdigest()
def run_previous_public_assertions(root,release,archivepaths):
 root=Path(root).resolve();raws={k:(root/release[k+'Path']).read_bytes() for k in ['previousFullManifest','previousMutableSnapshot','protectedManifest']}
 for key,raw in raws.items():assert sha(raw)==release[key+'Sha256']
 files=json.loads(raws['previousFullManifest'])['files'];snapshot=json.loads(raws['previousMutableSnapshot']);protected=json.loads(raws['protectedManifest'])['files'];assert len(files)==2659 and len(protected)==2641 and snapshot['previousCommit']==release['previousRepositoryCommit']
 registry=(root/snapshot['registryCatalogPath']).read_bytes();assert sha(registry)==snapshot['registryExactBytesSHA256']
 tempbase=Path(tempfile.gettempdir()).resolve();scope=Path(tempfile.mkdtemp(prefix='NANA-law-us09-title49-previous-',dir=tempbase)).resolve();assert scope.parent==tempbase and not scope.is_symlink()
 try:
  for name,v in files.items():
   rel=PurePosixPath(name);assert not rel.is_absolute() and '..' not in rel.parts and '\\' not in name
   if name in snapshot['filesBase64']:raw=base64.b64decode(snapshot['filesBase64'][name],validate=True)
   elif name in snapshot['registryAliases']:raw=registry
   else:assert name in protected;raw=(root/name).read_bytes()
   assert sha(raw)==v['sha256'] and len(raw)==v['bytes'],name
   out=scope/name;assert out.resolve().is_relative_to(scope);out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(raw)
  args=[sys.executable,'-B','-X','utf8',str(scope/'scripts/validate_site.py')]
  if archivepaths is not None:assert len(archivepaths)==1;args.append(str(Path(archivepaths[0]).resolve()))
  rtk=os.environ.get('NANA_RTK_EXECUTABLE');assert rtk;args=[rtk,'bypass',*args]
  start=datetime.now(timezone.utc).isoformat();p=subprocess.run(args,cwd=scope,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,text=True,encoding='utf-8');assert p.returncode==0,('Unmodified predecessor native guard failed',p.returncode,p.stdout,p.stderr)
  result=json.loads(p.stdout);assert result['passed'] and result['htmlPages']==1322 and result['sourceSnapshots']==1311 and result['localLinks']==21102
  if archivepaths is not None:assert result['rawOfficialSourcesReprojected']==1311 and result['retainedLeaves']==131456 and result['omissions']==2736 and result['actualPublicBodyCorruptionsRejected']==16
  result.update(originalGuardUnmodified=True,predecessorNativeExecutionUnmodified=True,replayedFromExactArchivedScope=True,archivedFilesReconstructed=2659,scratchProtectedHardlinks=0,scratchCopiedFiles=2659,previousCommit=release['previousRepositoryCommit'],nativeExitCode=p.returncode,startedAt=start,finishedAt=datetime.now(timezone.utc).isoformat());return result
 finally:
  assert scope.parent==tempbase and scope.name.startswith('NANA-law-us09-title49-previous-') and not scope.is_symlink() and scope!=tempbase;shutil.rmtree(scope)
