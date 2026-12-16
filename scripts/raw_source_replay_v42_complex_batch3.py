from pathlib import Path,PurePosixPath
from collections import Counter
import hashlib,json,re,zipfile,xml.etree.ElementTree as ET
R=Path(__file__).resolve().parents[1]
def load(n):return json.loads((R/n).read_text(encoding="utf-8-sig"))
def sha(b):return hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()
def verify_raw_release(rel,docs,p,archivepath):
 rawprojected=retained=omitted=negative=0;tableBindings=footerParagraphBindings=labelBindings=inlineHeadingBindings=0;aliasesSeen=set()
 bound=load(rel['sourceReleasePath']+'source-review.json')
 archivepath=archivepath;assert sha(archivepath.read_bytes())==rel['sourceArchiveSha256'];wanted={d['sourceXPath']:d for d in docs};seen=set();stack=[]
 class CheckedStream:
  def __init__(self,s):self.s=s;self.h=hashlib.sha256();self.size=0;self.tail=b''
  def read(self,n=-1):
   b=self.s.read(n);self.h.update(b);self.size+=len(b);v=self.tail+b;assert b'<!ENTITY' not in v and b'<!DOCTYPE' not in v;self.tail=v[-16:];assert self.size<=bound['sourceXMLBytes'];return b
 with zipfile.ZipFile(archivepath) as archive:
  for member in archive.infolist():
   n=PurePosixPath(member.filename);assert not n.is_absolute() and '..' not in n.parts and '\\' not in member.filename and not(member.flag_bits&1)
  assert archive.getinfo(rel['sourceXMLMember']).file_size==bound['sourceXMLBytes']
  with archive.open(rel['sourceXMLMember']) as file:
   checked=CheckedStream(file)
   for event,n in ET.iterparse(checked,events=('start','end')):
    tag=p.local(n.tag)
    if event=='start':
     if stack:stack[-1]['counts'][tag]+=1;path=stack[-1]['path']+'/'+tag+'['+str(stack[-1]['counts'][tag])+']'
     else:path='/uscDoc[1]';assert n.get('identifier')=='/us/usc/t'+str(rel['codeTitle'])
     stack.append({'node':n,'tag':tag,'path':path,'counts':Counter()});continue
    frame=stack[-1];ancestors=[x['tag'] for x in stack[:-1]]
    for alias in rel['navigationAliases']:
     if tag=='section' and frame['path']==alias['sourceXPath']:
      assert n.get('identifier')==alias['sourceIdentifier'] and sha(ET.tostring(n,encoding='utf-8'))==alias['sourceSubtreeXMLSha256']
      representative=next(d for d in docs if d['sourceIdentifier']==alias['representativeSourceIdentifier'])
      assert sha(p.normative_body(n))==representative['retainedStatutoryBodySha256'] and ''.join(n.find('{'+p.NAMESPACE+'}sourceCredit').itertext())==alias['ownSourceCredit']==representative['sourceCredit']
      assert ''.join(n.find('{'+p.NAMESPACE+'}heading').itertext())==alias['ownHeading'];aliasesSeen.add(alias['sourceIdentifier'])
    if tag=='section' and frame['path'] in wanted:
     d=wanted[frame['path']];assert not any(x in ['note','notes'] for x in ancestors) and n.get('identifier')==d['sourceIdentifier'] and n.get('id')==d['sourceNodeID'] and not n.get('status')
     assert sha(ET.tostring(n,encoding='utf-8'))==d['sourceSectionXMLSha256']
     tree=p.xml_tree(n);html,text,structure,omissions=p.render(tree,d['sourcePage']);assert html==load('content/bodies/'+d['id']+'.json')['html'] and structure==d['structuredRendering'] and omissions==d['omissions'];proof=p.verify_projection(tree,html);assert proof==d['projection']
     body=p.normative_body(n);assert sha(body)==d['retainedStatutoryBodySha256'] and len(''.join(body.split()))==d['retainedStatutoryBodyNonWhitespaceCharacters'];assert ''.join(n.find('{'+p.NAMESPACE+'}sourceCredit').itertext())==d['sourceCredit']
     heading=n.find('{'+p.NAMESPACE+'}heading');assert heading is not None and d['headingInlineReferenceReview'] is None
     headingReview=d['sourceHeadingInlineMarkupReview']
     if headingReview:
      assert sha(ET.tostring(heading,encoding='utf-8'))==headingReview['headingXMLSHA256'] and heading.attrib==headingReview['headingAttributes'] and heading.tag==headingReview['headingQualifiedTag']
      assert headingReview['sourceIdentifier']==d['sourceIdentifier'] and headingReview['bodySHA256']==sha(body) and headingReview['originalInlineHeadingTextAndMarkupPreserved'] and not headingReview['editorialFootnoteRemovalApplied']
      assert len(list(heading))==len(headingReview['inlineChildren'])
      for child,pin in zip(heading,headingReview['inlineChildren']):
       assert p.local(child.tag) in ['ref','date','sub'] and child.tag==pin['qualifiedTag'] and child.attrib==pin['attributes'] and ''.join(child.itertext())==pin['originalText'] and sha(ET.tostring(child,encoding='utf-8'))==pin['subtreeXMLSHA256']
      display=''.join(heading.itertext()).strip();assert display==headingReview['displayHeading'];inlineHeadingBindings+=1
     else:assert not list(heading);display=(heading.text or '').strip()
     assert d['title']=='42 U.S.C. §'+d['sectionNumber']+' — '+display
     references={}
     def bind_reference(x,path):
      if p.local(x.tag) in p.EXCLUDE:return
      if p.local(x.tag)=='ref':references[path]=x
      counts=Counter()
      for child in x:
       tag=p.local(child.tag);counts[tag]+=1;bind_reference(child,path+'/'+tag+'['+str(counts[tag])+']')
     bind_reference(n,frame['path'])
     for mapping in d['sourceBoundBodyCitationPresentationMappings']:
      assert mapping['sourceIdentifier']==d['sourceIdentifier'] and mapping['originalBodySHA256']==sha(body) and mapping['sourceOrRenderedBodyNormalizationAllowed'] is False
      assert body.count(mapping['originalToken'])==mapping['occurrences']==len(mapping['sourceBodyCitationReferences']) and mapping['actualHTMLToken']==mapping['originalToken'].replace('–','-')
      for ref in mapping['sourceBodyCitationReferences']:
       x=references[ref['sourceXPath']];assert x.attrib==ref['attributes'] and ''.join(x.itertext())==ref['originalText'] and sha(ET.tostring(x,encoding='utf-8'))==ref['referenceXMLSHA256']
     assert d['sourceReservedPlaceholderReview'] is None
     rawNodes={}
     def raw_nodes(node,path):
      rawNodes[path]=node;counts=Counter()
      for child in node:
       key=p.local(child.tag);counts[key]+=1;raw_nodes(child,path+'/'+key+'['+str(counts[key])+']')
     raw_nodes(n,frame['path'])
     labels=d['sourcePreexistingOmission']
     if labels:
      assert labels['sourceIdentifier']==d['sourceIdentifier'] and labels['bodySHA256']==sha(body) and not labels['missingTextReconstructed'] and not labels['wholeSectionRepealOrPresentForceInferred']
      assert sum(v['sourceOwnedMarkers'] for v in labels['sourceOwnedLabelPositions'])==labels['sourceOwnedMarkers']==len(re.findall(r'\bOmitted\b',body))
      for marker in labels['sourceOwnedLabelPositions']:
       node=rawNodes[marker['sourceXPath']]
       assert p.local(node.tag) in ['heading','content'] and node.tag==marker['qualifiedTag'] and node.attrib==marker['attributes'] and node.text==marker['originalText'] and sha(ET.tostring(node,encoding='utf-8'))==marker['subtreeXMLSHA256']
       assert marker['sourceOwnedMarkers']==len(re.findall(r'\bOmitted\b',node.text or ''));labelBindings+=marker['sourceOwnedMarkers']
     mediaReview=d['sourceNormativeMediaOmissionReview']
     if mediaReview:
      assert d['officialSourceExcerpt'] and d['sourceExcerptMediaReasons']==['table'] and mediaReview['sourceIdentifier']==d['sourceIdentifier'] and mediaReview['originalBodySHA256']==sha(body)
      assert mediaReview['sourceTableOmissions']==len(mediaReview['tableBindings'])==len([v for v in omissions if v['reason']=='table']) and not mediaReview['excludedTableOrFootnoteTextCopiedIntoPublicMetadata'] and not mediaReview['sourceOrRenderedBodyNormalizationAllowed']
      expectedOmissions={v['sourceNode']:v['subtreeSha256'] for v in omissions if v['reason']=='table'};boundTablePositions=set();rawNodeIndices={id(node):index for index,node in enumerate(n.iter())}
      comparison=lambda value:''.join(value.split()).replace('\u2060','')
      for mapping in mediaReview['tableBindings']:
       table=rawNodes[mapping['sourceTableXPath']]
       assert p.local(table.tag)=='table' and table.tag==mapping['sourceTableQualifiedTag'] and sha(ET.tostring(table,encoding='utf-8'))==mapping['sourceTableXMLSHA256']
       subtree=sha(p.js(p.xml_tree(table)));sourceNodeIndex=rawNodeIndices[id(table)];assert sourceNodeIndex in expectedOmissions and expectedOmissions[sourceNodeIndex]==subtree and sourceNodeIndex not in boundTablePositions;boundTablePositions.add(sourceNodeIndex)
       feet=mapping['sourceOwnedTableFootnotes'];expectedFeet=[child for child in table if p.local(child.tag)=='tfoot'];assert len(feet)==len(expectedFeet)
       paragraphHashes=[];footerText=''
       for pin,foot in zip(feet,expectedFeet):
        assert rawNodes[pin['sourceXPath']] is foot and foot.tag==pin['qualifiedTag'] and foot.attrib==pin['attributes'] and sha(ET.tostring(foot,encoding='utf-8'))==pin['subtreeXMLSHA256']
        text=''.join(foot.itertext());footerText+=text;assert sha(comparison(text))==pin['normalizedTextSHA256']
        paragraphHashes.extend(sha(comparison(''.join(paragraph.itertext()))) for paragraph in foot.iter() if paragraph.tag=='{http://www.w3.org/1999/xhtml}p')
       actualNotes=mapping['actualAdjacentHTMLFootnoteBlocks']
       assert paragraphHashes==[note['normalizedTextSHA256'] for note in actualNotes] and sha(comparison(footerText))==mapping['combinedSourceAndHTMLFootnoteNormalizedTextSHA256']
       assert all(note['tableOrdinal']==mapping['officialHTMLTableOrdinal'] and 'tableftnt' in note['attributes']['class'].split() and note['HTMLCharEnd']>note['HTMLCharStart'] for note in actualNotes)
       tableBindings+=1;footerParagraphBindings+=len(paragraphHashes)
      assert boundTablePositions==set(expectedOmissions)
     rawprojected+=1;retained+=proof['retainedLeaves'];omitted+=proof['omittedSubtrees'];seen.add(frame['path'])
     if negative<min(16,len(docs)):
      public=(R/d['localPath']).read_text(encoding='utf-8');assert html in public;bad,count=re.subn(r'(<span data-ul="\d+">)',r'\1CORRUPTED_PUBLIC_BODY',html,count=1);assert count==1
      try:p.verify_projection(tree,bad)
      except AssertionError:negative+=1
      else:raise AssertionError('Actual public-body corruption accepted')
    if 'section' not in ancestors:
     if len(stack)>1:stack[-2]['node'].remove(n)
     n.clear()
    stack.pop()
   assert checked.read(1)==b'' and not stack and checked.h.hexdigest()==rel['sourceXMLSha256'] and checked.size==bound['sourceXMLBytes']
 assert aliasesSeen=={a['sourceIdentifier'] for a in rel['navigationAliases']}
 assert seen==set(wanted) and rawprojected==rel['sourceSnapshots'] and retained==rel['retainedLeaves'] and omitted==rel['sourcePositionOmissions'] and negative==min(16,len(docs))
 return {'sources':rawprojected,'retainedLeaves':retained,'omissions':omitted,'actualPublicCorruptionsRejected':negative,'sourceNormativeTableBindings':tableBindings,'sourceOwnedTableFootnoteParagraphBindings':footerParagraphBindings,'sourceOwnedOmittedLabelBindings':labelBindings,'sourceHeadingInlineBindings':inlineHeadingBindings}
