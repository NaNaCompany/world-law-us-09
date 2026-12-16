"""Rebuild reviewed original releases while preserving every earlier immutable file."""
from pathlib import Path
from html import escape
import hashlib,json,base64
R=Path(__file__).resolve().parents[1]
def load(n):return json.loads((R/n).read_text(encoding='utf-8-sig'))
def sha(b):return hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()
def put(n,b):
 p=R/n;p.parent.mkdir(parents=True,exist_ok=True)
 if not p.exists() or p.read_bytes()!=b:p.write_bytes(b)
def save(n,d):put(n,(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
r=load('content/release.json');BASE=r['baseURL'];protected=load(r['protectedManifestPath'])['files'];assert len(protected)==7387
for n,v in protected.items():assert sha((R/n).read_bytes())==v['sha256'] and (R/n).stat().st_size==v['bytes']
for n,h in r['sourceTemplateHashes'].items():assert sha((R/n).read_bytes())==h
prefix=(R/'templates/page-prefix.tpl').read_text();suffix=(R/'templates/page-suffix.tpl').read_text()
def page(title,url,lang,body):return prefix.replace('__TITLE__',escape(title)).replace('__CANONICAL__',escape(url)).replace('__LANG__',lang)+'<main>'+body+'</main>'+suffix
snapshot=load(r['previousMutableSnapshotPath']);oldmanifest=json.loads(base64.b64decode(snapshot['filesBase64']['site-manifest.json']));assert len(oldmanifest['pages'])==3674
mutableHTML={'index.html','en/index.html','zh/index.html','es/index.html','license/index.html'}
pages={n:(R/n).read_text(encoding='utf-8') for n in oldmanifest['pages'] if n not in mutableHTML};assert len(pages)==3669
languages={'ko':('','미국 법령'),'en':('en/','United States legal texts'),'zh':('zh/','美国法律资料'),'es':('es/','Textos jurídicos de Estados Unidos')}
notice='Original English statutory snapshots. Menu languages do not translate legal bodies. Titles49,51 and54 have positive-law metadata; Titles42,50 and52 are non-positive-law compilations. Source credits, XML creation, release, retrieval and individual commencement dates remain separate. Notes, figures, tables and formulas are omitted at source positions. Individual present legal force is not independently certified.'
directories=list(r['previousPublication']['immutableReleaseDirectories']);releaseScopes=list(r['previousPublication']['sourceReleaseScopes']) if 'sourceReleaseScopes' in r['previousPublication'] else [{'base':r['previousPublication']['immutableReleaseDirectories'][0]['base'],'scope':r['previousSourceRelease']['sourceReuseScope']}]
def sitemap(urls):return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join('<url><loc>'+escape(u)+'</loc></url>\n' for u in urls)+'</urlset>\n').encode()
for rel in r['newSourceReleases']:
 REL=rel['sourceReleasePath'];cat=load(rel['catalogPath']);docs=cat['documents'];assert len(docs)==rel['sourceSnapshots'] and sha((R/rel['catalogPath']).read_bytes())==rel['catalogSha256']
 for d in docs:
  body=load('content/bodies/'+d['id']+'.json')['html'];assert sha(body)==d['structuredRendering']['htmlSha256']
  nav='<nav><a href="'+BASE+'">United States legal texts</a> · <a href="'+BASE+REL+'">Fixed source release</a> · <a href="https://nanalab.kr/world-law-portal/">World law portal</a></nav>'
  metadata='<dl><dt>Original Code identity</dt><dd>'+escape(d['sourceIdentifier'])+'</dd><dt>Edition</dt><dd>'+escape(d['revisionIdentifier'])+'</dd><dt>XML creation metadata</dt><dd>'+escape(d['sourceXMLCreatedMetadata'])+'</dd><dt>Own legislative source credit</dt><dd>'+escape(d['sourceCredit'])+'</dd></dl>'
  context='<details><summary>Original source context</summary><ol>'+''.join('<li>'+escape((x.get('number') or '')+(x.get('heading') or '')+' · '+(x.get('sourceIdentifier') or ''))+'</li>' for x in d['sourceContext'])+'</ol></details>'
  if d['officialIndexAddressAlias']:context+='<p>The official link uses its observed URL spelling. Original Code identifiers,numbers and wording remain unchanged.</p>'
  reserved=d.get('sourceReservedPlaceholderReview')
  if reserved:
   assert d['sourceIdentifier']=='/us/usc/t42/s1397ee' and reserved['placeholderIdentifier']=='/us/usc/t42/s1397ee/a/1/B' and reserved['originalXMLMarkerAndRenderedBodyRetained'] and not reserved['noteTextImportedIntoPublicRendering']
   context+='<p data-source-reserved-placeholder="true">Processing note:the official XML includes the number(B) at1397ee(a)(1)(B),which the official HTML does not display. The XML number is retained;the associated note is excluded at its marked position. No missing wording is reconstructed.</p>'
  if d['sourcePreexistingOmission']:context+='<p data-source-owned-omission="true">The official Code already marks provisions Omitted or omitted. Original capitalization andgrouped ranges are retained;they are not additional portal omissions. No missing wording is reconstructed. No current-force or whole-section repeal inference is made.</p>'
  if d['crossExistingSameWordingDifferentContext']:
   context+='<details data-same-wording-distinct-context="true"><summary>Previously recorded wording;distinct legislative context</summary><p>Identical wording appears in other legal provisions. This supplied enactment and chapter or subchapter scope are distinct. This record is not counted as new legal wording.</p><pre>'+escape(json.dumps(d['crossExistingSameWordingDifferentContext'],ensure_ascii=False,indent=2))+'</pre></details>'
  if d['sameWordingDifferentContext']:
   group=d['sameWordingDifferentContext'];assert group['wordingCountedOnce'] and len(group['members'])==2
   related=[x for x in group['members'] if x['sourceIdentifier']!=d['sourceIdentifier']];assert len(related)==1
   context+='<details data-same-wording-source-context="true"><summary>Same wording in a different source provision</summary><p>'+escape(group['specificReview'])+'</p><ul>'+''.join('<li><a href="'+escape(x['canonicalURL'])+'">'+escape(x['title'])+'</a><p>'+escape(x['ownSourceCredit'])+'</p></li>' for x in related)+'</ul><p>Both Code contexts are retained;their within-batch wording hash is counted once. Previously recorded wording is not counted as new.</p></details>'
  if d.get('sourceHeadingInlineMarkupReview'):
   assert d['sourceHeadingInlineMarkupReview']['originalInlineHeadingTextAndMarkupPreserved'] and not d['sourceHeadingInlineMarkupReview']['editorialFootnoteRemovalApplied']
  if d.get('sourceNormativeMediaOmissionReview'):
   context+='<p data-source-partial-text="true">Partial text:complete normative tables andtheir own table footnotes areexcluded atmarked original positions. Refer to theofficial source for thefull section.</p>'
  footer='<footer><p>Source: <a href="'+escape(d['sourcePage'])+'">Office of the Law Revision Counsel,U.S. House of Representatives</a>. <a href="'+escape(d['sourceData'])+'">Official source archive</a>.</p><p>Original English. Processed text-only reproduction. Notes and media are omitted at marked source positions. No missing wording is reconstructed. No government endorsement.</p><p><a href="'+BASE+REL+'license/">Source and reuse</a> · <a href="'+BASE+'privacy/">Privacy</a></p></footer>'
  pages[d['localPath']]=page(d['title'],d['canonicalUrl'],'en',nav+'<article lang="en" data-source-identifier="'+escape(d['sourceIdentifier'])+'"><h1>'+escape(d['title'])+'</h1><p class="edition">'+escape(d['versionLabel'])+'</p>'+metadata+context+body+'</article>'+footer)
 items=''.join('<li><div class="document"><a class="document-link" lang="en" href="'+escape(d['canonicalUrl'])+'">'+escape(d['title'])+'</a><p class="edition">Original English · Online@119-154</p><a href="'+escape(d['sourcePage'])+'">Official source</a></div></li>' for d in docs)
 aliasItems=''
 for a in rel['navigationAliases']:
  assert not a['newFullBodyPageRequired'] and not a['newLegalWordingCounted'];aliasItems+='<li data-navigation-alias="'+escape(a['sourceIdentifier'])+'"><a href="'+escape(a['targetCanonicalURL'])+'">'+escape(a['title'])+'</a><p>'+escape(a['navigationLabel'])+' <a href="'+escape(a['sourcePage'])+'">Official cross-classification</a>.</p></li>'
 for lang,(path,label) in languages.items():
  title=label+' · Title'+str(rel['codeTitle'])+' · Online@119-154'
  fixed='<section data-immutable-source-release="'+rel['label']+'"><h1>'+escape(title)+'</h1><p class="scope">'+str(len(docs))+' verified original English Code contexts. '+notice+'</p><p>'+escape(rel['sourceReuseScope'])+'</p><p><a href="'+BASE+'">Current source directory</a> · <a href="'+BASE+REL+'sitemap.xml">Release sitemap</a> · <a href="'+BASE+REL+'license/">Source and reuse</a></p><ol>'+items+'</ol>'
  if aliasItems:fixed+='<h2>Cross-classified provision</h2><p>Existing full text is linked once;no duplicate body page is added.</p><ol>'+aliasItems+'</ol>'
  pages[REL+path+'index.html']=page(title,BASE+REL+path,lang,fixed+'</section>')
 license='<article><h1>Source and reuse</h1><p>'+escape(rel['sourceReuseScope'])+'</p><p><a href="https://uscode.house.gov/us/usc/119-154/t17/s105/">17 U.S.C. §105</a> · <a href="https://uscode.house.gov/us/usc/119-154/t1/s204/">1 U.S.C. §204</a> · <a href="https://uscode.house.gov/detailed_guide.html">OLRC source guide</a> · <a href="https://www.govinfo.gov/about/policies">Government publication policies</a>.</p><p><a href="'+escape(rel['sourceArchiveURL'])+'">Official unmodified source ZIP</a>. Raw complete ZIP/XML are not copied here. Reuse covers the verified retained federal wording and factual source identification;outside private works,standards,datasets and omitted/unreviewed material are excluded.</p><p>Archive SHA-256:<code>'+rel['sourceArchiveSha256']+'</code>. XML SHA-256:<code>'+rel['sourceXMLSha256']+'</code>.</p><p><a href="'+BASE+REL+'source-review.json">Source verification summary</a> · <a href="'+BASE+REL+'">Fixed source directory</a> · <a href="'+BASE+'">Current source directory</a></p></article>'
 pages[REL+'license/index.html']=page('Source and reuse · Title'+str(rel['codeTitle']),BASE+REL+'license/','en',license)
 fixed=[d['canonicalUrl'] for d in docs]+[BASE+REL+path for path,_ in languages.values()]+[BASE+REL+'license/'];assert len(fixed)==len(set(fixed))==len(docs)+5;put(REL+'sitemap.xml',sitemap(fixed))
 directories.append({'base':BASE+REL,'sitemapURL':BASE+REL+'sitemap.xml','directoryHTMLPaths':{k:REL+p+'index.html' for k,(p,_) in languages.items()},'sourceSnapshots':len(docs),'codeSectionSnapshots':len(docs),'compiledActSections':0,'federalCourtRules':0,'sitemapURLs':len(fixed)})
 releaseScopes.append({'base':BASE+REL,'scope':rel['sourceReuseScope']})
for lang,(path,label) in languages.items():
 current='<h1>'+escape(label)+'</h1><p class="scope">3878 original English Code contexts from Titles42,49,50,51,52 and54. '+notice+'</p><ol>'
 for entry in directories:current+='<li><a href="'+BASE+entry['directoryHTMLPaths'][lang].removesuffix('index.html')+'">'+escape(entry['base'].removeprefix(BASE).strip('/'))+' · '+str(entry['sourceSnapshots'])+' contexts</a></li>'
 current+='</ol><p><a href="https://nanalab.kr/world-law-portal/">World law portal</a> · <a href="'+BASE+'sitemap.xml">Sitemap</a> · <a href="'+BASE+'license/">Source and reuse</a> · <a href="'+BASE+'privacy/">Privacy</a></p>'
 pages[path+'index.html']=page(label+' · Titles42/49/50/51/52/54',BASE+path,lang,current)
policy='<article><h1>Source and reuse</h1><p>'+notice+' Forty source sections arepartial text-only reproductions with96 normative tables omitted at their actual positions. Eighty-nine documents retain100 original Omitted labels andtheir grouped range syntax. Eighteen sources retain nine pairs of identical wording in distinct supplied scopes;twelve sources repeat wording found inother Acts,including two thatalso belong toone within-batch pair. Count distinct source contexts once. Wording counts remain separate from source-context counts.</p><ul>'+''.join('<li><a href="'+e['base']+'license/">'+escape(e['base'].removeprefix(BASE).strip('/'))+'</a></li>' for e in directories)+'</ul><p><a href="'+BASE+'">Source directory</a> · <a href="'+BASE+'privacy/">Privacy</a></p></article>'
pages['license/index.html']=page('Source and reuse · Titles42/49/50/51/52/54',BASE+'license/','en',policy)
for n,h in pages.items():put(n,h.encode())
def canonical(n):return BASE+('' if n=='index.html' else n[:-10] if n.endswith('/index.html') else n)
urls=[canonical(n) for n in pages];assert len(urls)==len(set(urls))==3924;put('sitemap.xml',sitemap(urls))
counts={**r['previousPublication']['counts'],**{'distinctCodeSections': 3878, 'distinctSourceIdentifiers': 3878, 'sourceSnapshotRecords': 3878, 'distinctRetainedBodyHashes': 3869, 'sourceTitlePackages': 6, 'codeTitlePackages': 6, 'sourceBatchPackages': 8, 'localNormativeBodyDocuments': 3838, 'sourceExcerptDocuments': 40, 'tableExcerptDocuments': 40, 'figureExcerptDocuments': 0, 'localLawDocuments': 3878, 'localHtmlPages': 3924, 'sitemapUrls': 3924, 'immutableReleaseSitemapURLs': 3918, 'sourcePositionOmissions': 8827, 'normativeTablesOmittedAtSourcePositions': 96, 'sourceOwnedOmissionDocuments': 89, 'sourceOwnedOmittedMarkers': 100, 'sameWordingDistinctContexts': 28, 'sameWordingAdditionalContextsBeyondUniqueHashes': 9, 'crossExistingSameWordingContextDocuments': 12, 'crossClassificationNavigationAliases': 0}}
pub={**r['previousPublication'],'asOf':r['asOf'],'counts':counts,'immutableReleaseDirectories':directories,'sourceFamily':'OLRC-USLM-Code-sections','sourceScope':notice,'sourceReleaseScopes':releaseScopes}
for n in ['publication.json','publisher-status.json','collection-scope.json']:save(n,pub)
save('site-manifest.json',{'repository':'world-law-us-09','pages':{n:sha(h) for n,h in pages.items()},'counts':counts})
files=[p for p in R.rglob('*') if p.is_file() and '.git' not in p.parts];sizes=[p.stat().st_size for p in files];assert sum(sizes)<700000000 and max(sizes)<95000000
for n,v in protected.items():assert sha((R/n).read_bytes())==v['sha256'],'Previous immutable file changed:'+n
print(json.dumps({'builtHTML':3924,'sourceSnapshots':3878,'newSourceSnapshots':245,'newUniqueWordings':236,'navigationAliases':0,'candidateBytes':sum(sizes),'largestFileBytes':max(sizes),'oldImmutableFilesProtected':7387,'oldImmutableHTMLProtected':3669,'machineTranslatedBodies':0}),flush=True)
