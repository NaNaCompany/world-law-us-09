"""Validate every source09 page and replay both exact original source editions."""
from pathlib import Path
from html.parser import HTMLParser
from html import escape
from urllib.parse import urljoin,urlsplit,unquote
import hashlib,importlib.util,json,re,sys,xml.etree.ElementTree as ET
from legacy_scope_replay_v50 import run_previous_public_assertions
from raw_source_replay_v50 import verify_raw_release
R=Path(__file__).resolve().parents[1]
def load(name):return json.loads((R/name).read_text(encoding='utf-8-sig'))
def sha(b):return hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()
def js(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'))
r=load('content/release.json');BASE=r['baseURL'];m=load('site-manifest.json');allDocs=load('content/documents.json')['documents'];assert BASE=='https://nanalab.kr/world-law-us-09/' and len(r['newSourceReleases'])==1
assert len(allDocs)==len({d['id'] for d in allDocs})==len({d['sourceIdentifier'] for d in allDocs})==2250 and len({d['retainedStatutoryBodySha256'] for d in allDocs})==2249
assert allDocs==sum((load(name)['documents'] for name in r['catalogParts']),[]) and sum(d['retainedStatutoryBodyNonWhitespaceCharacters'] for d in allDocs)==6338190
for name in ['additions-catalog.json','document-manifest.json']:assert (R/name).read_bytes()==(R/'content/documents.json').read_bytes()
protectedraw=(R/r['protectedManifestPath']).read_bytes();assert sha(protectedraw)==r['protectedManifestSha256'];protected=json.loads(protectedraw)['files'];assert len(protected)==2641
for name,v in protected.items():raw=(R/name).read_bytes();assert sha(raw)==v['sha256'] and len(raw)==v['bytes'],name
for name,digest in r['sourceTemplateHashes'].items():assert sha((R/name).read_bytes())==digest
class Page(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.links=[];self.canons=[];self.robots=[];self.refresh=[]
 def handle_starttag(self,t,a):
  a=dict(a)
  if t in ['a','link','script','img','iframe'] and (a.get('href') or a.get('src')):self.links.append(a.get('href') or a.get('src'))
  if t=='link' and a.get('rel')=='canonical':self.canons.append(a.get('href'))
  if t=='meta' and a.get('name','').lower()=='robots':self.robots.append(a.get('content',''))
  if t=='meta' and a.get('http-equiv','').lower()=='refresh':self.refresh.append(a.get('content'))
def canonical(name):return BASE+('' if name=='index.html' else name[:-10] if name.endswith('/index.html') else name)
assert set(m['pages'])=={p.relative_to(R).as_posix() for p in R.rglob('*.html')} and len(m['pages'])==2266
parsed={};links=0
for name,digest in m['pages'].items():
 raw=(R/name).read_bytes();assert sha(raw)==digest;text=raw.decode();page=Page();page.feed(text);page.close();parsed[name]=page
 assert page.canons==[canonical(name)] and not page.refresh and not any('noindex' in v.lower() for v in page.robots)
 for token in ['G-2ZYSF0173P','GTM-NV2WWQXB','9f3423bb0d034d91bbe1a12afeff2429','ca-pub-9767176956440077','https://nanalab.kr/src_cdn/banner/astra.js','https://nanalab.kr/apps/']:assert token in text,(name,token)
 assert re.search(r'<noscript\b[^>]*>\s*<iframe',text) and 'googletagmanager.com/ns.html?id=GTM-NV2WWQXB' in text and text.index('data-nana-local-guard')<text.index('src="') and "location.protocol==='file:'" in text
 assert all(token not in text for token in ['__TITLE__','__CANONICAL__','__LANG__'])
 for u in page.links:
  absolute=urljoin(canonical(name),u)
  if absolute.startswith(BASE):
   rel=unquote(urlsplit(absolute).path[len(urlsplit(BASE).path):]);rel+='index.html' if not rel or rel.endswith('/') else '';assert (R/rel).is_file(),(name,u);links+=1
for d in allDocs:
 assert d['country']=='US' and d['repository']=='world-law-us-09' and d['kind']=='statutory-code-section' and d['codeTitle'] in [49,50] and d['documentLanguage']=='en' and d['machineTranslation'] is False
 assert d['sourceIdentifier']=='/us/usc/t'+str(d['codeTitle'])+'/s'+d['sectionNumber'] and d['canonicalUrl']==BASE+d['localPath']
 assert d['effectiveDate'] is None and d['originalExecutionDate'] is None and not d['currentLegalForceCertified'] and not d['authoritativePromulgatedOriginal']
 body=load('content/bodies/'+d['id']+'.json')['html'];html=(R/d['localPath']).read_text(encoding='utf-8');assert sha(body)==d['structuredRendering']['htmlSha256'] and html.count(body)==1
 for token in ['<h1>'+escape(d['title'])+'</h1>',escape(d['sourceCredit']),escape(d['sourceIdentifier']),escape(d['sourcePage']),escape(d['versionLabel'])]:assert token in html,d['id']
assert len(sys.argv) in [1,3],'Supply exact official Title49 andTitle50 ZIPs,or none for structure-only verification'
previous=run_previous_public_assertions(R,r,[Path(sys.argv[1])] if len(sys.argv)==3 else None);assert previous['passed'] and previous['originalGuardUnmodified']
newDocs=[];rawResults=[]
for rel in r['newSourceReleases']:
 REL=rel['sourceReleasePath'];docs=load(rel['catalogPath'])['documents'];newDocs+=docs;assert len(docs)==939 and sha((R/rel['catalogPath']).read_bytes())==rel['catalogSha256'] and sha((R/(REL+'source-review.json')).read_bytes())==rel['sourceReviewSha256']
 assert rel['codeTitle']==50 and rel['positiveLawMetadata']=='no' and rel['sourceXMLCreatedMetadata']=='2026-09-24T08:58:04' and not rel['navigationAliases']
 assert sha((R/rel['rendererScript']).read_bytes())==rel['rendererSha256'] and sha((R/'scripts/source_projection_us_title50-pins.json').read_bytes())==rel['pinsSha256']
 spec=importlib.util.spec_from_file_location('pinned50',R/rel['rendererScript']);p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p);assert p.VERSION=='uslm-section-text-v50-title50'
 review=load(REL+'source-review.json');assert review['passed'] and review['privateSourcesProjected']==939 and review['negativeCasesRejected']==9390 and review['partialTextSources']==1 and review['normativeTablesOmittedAtSourcePositions']==1 and not review['rawArchiveCopied'] and not review['expandedXMLCopied']
 assert sum(d['retainedStatutoryBodyNonWhitespaceCharacters'] for d in docs)==2413323 and sum(d['projection']['retainedLeaves'] for d in docs)==65087 and sum(len(d['omissions']) for d in docs)==1951
 pins=load(rel['contextPinsPath']);assert sha((R/rel['contextPinsPath']).read_bytes())==rel['contextPinsSha256'] and len(pins)==939
 for d in docs:
  assert d['codeTitle']==50 and d['sourceSha256']==rel['sourceXMLSha256'] and d['archiveSha256']==rel['sourceArchiveSha256'] and d['sourceReleaseIdentifier']=='Online@119-154'
  assert not d['positiveLawTitleMetadataObserved'] and not d['titleEnactedAsWholeAsserted'] and d['sourceTitleCodificationReview']['nonPositiveCompilation'] and not d['sourceTitleCodificationReview']['positiveLawCodificationObserved']
  assert d['sourceXMLCreatedMetadata']==rel['sourceXMLCreatedMetadata'] and d['sourceCredit'] and not d['ownSourceCreditAbsent'] and not d['originalSourceCreditInventedOrRestored']
  assert d['sourceReuseReview']['policy']=='US-government-legislative-text-17USC105' and d['sourceReuseReview']['retainedBodyOnlyApproved'] and not d['sourceReuseReview']['privateWorksOrRawArchiveLicensed']
  assert d['structuredRendering']['sourceTreeSha256'] in p.APPROVED_TREES and p.APPROVED_TREES[d['structuredRendering']['sourceTreeSha256']]['officialURL']==d['sourcePage']
  fields={key:d.get(key) for key in ['sourceIdentifier','sourceCredit','sourceContext','sourcePreexistingOmission','crossExistingSameWordingDifferentContext','headingInlineReferenceReview','sourceBoundBodyCitationPresentationMappings','officialSourceExcerpt','sourceExcerptMediaReasons','globalNewWordingRepresentative']};assert sha(js(fields))==pins[d['sourceSnapshotIdentityKey']]
  html=(R/d['localPath']).read_text(encoding='utf-8');media=[x for x in d['omissions'] if x['reason'] in ['table','figure','formula']]
  if d['sourceIdentifier']=='/us/usc/t50/s2082':
   assert d['officialSourceExcerpt'] and d['sourceExcerptMediaReasons']==['table'] and len(media)==1 and media[0]['reason']=='table' and 'Partial text-only reproduction' in d['versionLabel'] and 'data-uo=' in html
  else:assert not d['officialSourceExcerpt'] and d['sourceExcerptMediaReasons']==[] and not media
  assert bool(d['sourcePreexistingOmission'])==('data-source-owned-omission="true"' in html) and bool(d['crossExistingSameWordingDifferentContext'])==('data-same-wording-distinct-context="true"' in html)
  cross=d['crossExistingSameWordingDifferentContext'];assert d['sameWordingDifferentContext'] is None and d['globalNewWording']==d['globalNewWordingRepresentative']==(not bool(cross)) and d['wordingPreviouslyPresentBeforeBatch']==bool(cross)
  if cross:assert cross['retainedBodySHA256']==d['retainedStatutoryBodySha256'] and not cross['newLegalWordingCounted'] and all(v['retainedStatutoryBodySha256']==d['retainedStatutoryBodySha256'] and v['sourceCredit']!=d['sourceCredit'] for v in cross['existingRecords'])
  alias=d['officialIndexAddressAlias']
  if alias:assert alias['originalSourceIdentifier']==d['sourceIdentifier'] and alias['originalPrintedNumber']==d['sectionNumber'] and alias['officialURL']==d['sourcePage']
  for path in [REL+x+'index.html' for x in ['','en/','zh/','es/']]:assert parsed[path].links.count(d['canonicalUrl'])==1
 fixed=[n.text for n in ET.parse(R/REL/'sitemap.xml').iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')];assert len(fixed)==len(set(fixed))==944 and set(fixed)=={d['canonicalUrl'] for d in docs}|{BASE+REL+x for x in ['','en/','zh/','es/','license/']}
 if len(sys.argv)==3:rawResults.append(verify_raw_release(rel,docs,p,Path(sys.argv[2])))
assert len(newDocs)==len({d['retainedStatutoryBodySha256'] for d in newDocs})==939 and sum(d['globalNewWordingRepresentative'] for d in newDocs)==936
assert sum(bool(d['sourcePreexistingOmission']) for d in newDocs)==17 and sum(d['sourcePreexistingOmission']['sourceOwnedMarkers'] for d in newDocs if d['sourcePreexistingOmission'])==18 and sum(bool(d['crossExistingSameWordingDifferentContext']) for d in newDocs)==3 and sum(bool(d['officialIndexAddressAlias']) for d in newDocs)==10
assert sum(bool(d['headingInlineReferenceReview']) for d in newDocs)==2 and sum(len(d['sourceBoundBodyCitationPresentationMappings']) for d in newDocs)==4
urls=[n.text for n in ET.parse(R/'sitemap.xml').iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')];assert len(urls)==len(set(urls))==2266 and set(urls)=={canonical(name) for name in m['pages']}
assert 'User-agent: *\nAllow: /' in (R/'robots.txt').read_text() and BASE+'sitemap.xml' in (R/'robots.txt').read_text()
for name in ['publication.json','publisher-status.json','collection-scope.json']:
 pub=load(name);assert pub['counts']==m['counts'] and pub['counts']['sourceSnapshotRecords']==2250 and pub['counts']['localHtmlPages']==2266 and pub['counts']['sourceExcerptDocuments']==1 and pub['counts']['normativeTablesOmittedAtSourcePositions']==1 and len(pub['immutableReleaseDirectories'])==2 and not pub['humanLegalReview'] and not pub['currentLegalForceCertified']
sizes=[p.stat().st_size for p in R.rglob('*') if p.is_file() and '.git' not in p.parts];files=len(sizes);assert sum(sizes)<700000000 and max(sizes)<95000000 and not list(R.rglob('*.zip'))
totals={key:sum(v[key] for v in rawResults) for key in ['sources','retainedLeaves','omissions','actualPublicCorruptionsRejected']}
if len(sys.argv)==3:assert totals=={'sources':939,'retainedLeaves':65087,'omissions':1951,'actualPublicCorruptionsRejected':16}
print(json.dumps({'passed':True,'htmlPages':2266,'localLinks':links,'sourceSnapshots':2250,'newSourceSnapshots':939,'newUniqueWordings':936,'distinctRetainedBodyHashes':2249,'bodyCharacters':6338190,'rawOfficialSourcesReprojected':previous['rawOfficialSourcesReprojected']+totals['sources'],'retainedLeaves':previous['retainedLeaves']+totals['retainedLeaves'],'omissions':previous['omissions']+totals['omissions'],'actualPublicBodyCorruptionsRejected':previous['actualPublicBodyCorruptionsRejected']+totals['actualPublicCorruptionsRejected'],'previousStrictReplay':previous,'oldImmutableFilesProtected':2641,'oldImmutableHTMLProtected':1317,'allPublisherIntegrationsAndNoscriptAndLocalGuardChecked':True,'capacity':{'files':files,'candidateBytes':sum(sizes),'largestFileBytes':max(sizes)}}),flush=True)
