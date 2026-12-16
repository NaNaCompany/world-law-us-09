from pathlib import Path,PurePosixPath
from collections import Counter
import hashlib,json,re,zipfile,xml.etree.ElementTree as ET
R=Path(__file__).resolve().parents[1]
def load(n):return json.loads((R/n).read_text(encoding="utf-8-sig"))
def sha(b):return hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()
def verify_raw_release(rel,docs,p,archivepath):
 rawprojected=retained=omitted=negative=0;aliasesSeen=set()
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
     heading=n.find('{'+p.NAMESPACE+'}heading');inline=d['headingInlineReferenceReview'];assert heading is not None
     if inline:
      assert sha(ET.tostring(heading,encoding='utf-8'))==inline['headingXMLSHA256'] and len(list(heading))==2
      ref,note=list(heading);assert ref.tag=='{'+p.NAMESPACE+'}ref' and ref.attrib==inline['referenceAttributes'] and ref.text=='1'
      assert note.tag=='{'+p.NAMESPACE+'}note' and note.attrib==inline['noteAttributes'] and sha(ET.tostring(note,encoding='utf-8'))==inline['noteSubtreeSHA256']
      display=((heading.text or '')+(ref.tail or '')+(note.tail or '')).strip();assert display==inline['displayHeading'] and not inline['editorialCorrectionAppliedToOriginalWording'] and not inline['noteTextReproducedInPublicMetadata']
     else:assert not list(heading);display=(heading.text or '').strip()
     assert d['title']=='42 U.S.C. §'+d['sectionNumber']+' — '+display and 'So in original.' not in d['title']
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
     reserved=d['sourceReservedPlaceholderReview']
     if reserved:
      assert d['sourceIdentifier']=='/us/usc/t42/s1397ee' and reserved['sourceIdentifier']==d['sourceIdentifier'] and reserved['originalBodySHA256']==sha(body)
      assert reserved['originalXMLMarkerAndRenderedBodyRetained'] and not reserved['sourceOrRenderedBodyNormalizationAllowed'] and not reserved['noteTextImportedIntoPublicRendering']
      found=[x for x in n.iter() if x.get('identifier')==reserved['placeholderIdentifier']];assert len(found)==1
      placeholder=found[0];num,note=list(placeholder)
      assert sha(ET.tostring(placeholder,encoding='utf-8'))==reserved['placeholderXMLSHA256'] and dict(placeholder.attrib)==reserved['placeholderAttributes']
      assert p.local(placeholder.tag)=='subparagraph' and p.local(num.tag)=='num' and num.attrib==reserved['numberAttributes'] and num.text==reserved['originalNumberText']=='(B)'
      assert p.local(note.tag)=='note' and note.attrib==reserved['noteAttributes'] and sha(ET.tostring(note,encoding='utf-8'))==reserved['noteXMLSHA256']
      assert 'data-source-reserved-placeholder="true"' in (R/d['localPath']).read_text(encoding='utf-8')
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
 return {'sources':rawprojected,'retainedLeaves':retained,'omissions':omitted,'actualPublicCorruptionsRejected':negative}
