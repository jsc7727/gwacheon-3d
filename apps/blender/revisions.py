"""Local revisions, run after the common seeded facade and glazing pass.

Keep all unrelated buildings identical. Only remove the old batch on a
reviewed building; the parent, origin and register record stay in place.
"""
from math import hypot
import json
import bpy
import campus
import library_facade
import shopfronts


def records(gis):
    return {group:json.loads((gis/(group+'-review.json')).read_text())
            for group in ('campus','shop','library')}


def describe(groups,meta,detail):
    for group,records in groups.items():
        for key,source in records.items():
            assert key not in detail,key
            info=meta['buildings'][key]
            note=dict(note=source['note'],otherViews=list(source.get('otherViews',[])))
            if source.get('sign'):note['sign']=source['sign']
            if source.get('addressSource'):note['addressSource']=source['addressSource']
            if group=='campus':
                info['sideEvidence']={k:source[k] for k in ('view','scope','date','url','note','limits')}
                note['otherViews'].append([source['view'],source['date'],source['url']])
                for item in source.get('sources',[]):
                    if item.get('url') and item['url']!=source['url']:
                        note['otherViews'].append([item['title'],item.get('published','촬영월 미상'),item['url']])
                note['note']+=' '+source['limits']
            if group=='library':
                info['documentReview']=dict(url=source['url'],view=source['view'],date=source['date'],
                      estimatesM=source['estimatesM'],limits=source['limits'])
                note['addressSource']=source['url']
            detail[key]=note


def apply(groups,meta,observations,batches,add):
    for group,records in groups.items():
        for key,record in records.items():
            obj=bpy.data.objects[key]
            b=meta['buildings'][key]
            h=b['height']
            def component(layer):
                return lambda mat,vertices,faces=None:add(layer,mat,vertices,faces,key)
            # Keep roof groups, except for the library's stepped roof, which
            # has its own mesh and split levels following the published section.
            for name in list(batches):
                owner,layer,mat=name
                if owner==key and (group=='library' or layer in {'Facade','Trim','Glazing','Entry'}):
                    del batches[name]
            obj['profile']='observed_'+group
            obj['observation']=record['note']
            if 'limits' in record:obj['observation_limits']=record['limits']
            if 'sign' in record:obj['observed_sign']=record['sign']
            if group=='library':
                obj['reference']=record['url']
                obj['roof_naver']=b['maps']['naver']
                obj['roof_kakao']=b['maps']['kakao']
                library_facade.build(obj,component,h)
                continue
            if group=='campus':
                obj['extra_scope']=record['scope']
                obj['extra_view']=record['url']
                build=campus.facade
            else:
                build=shopfronts.facade
                obs=observations[key]
                obj['street_bearing']=obs['bearing']
                obj['street_observation']=obs['noteText']
                obj['street_status']=obs['status']
                obj['street_naver']=obs['naver']
                obj['street_kakao']=obs['kakao']
                obj['street_sources']=' / '.join([obs['n'],obs['k']])
            matched=0
            for f in obj.data.polygons:
                if len(f.vertices)!=4 or abs(f.normal.z)>.01:continue
                a,end=(obj.matrix_world@obj.data.vertices[j].co for j in f.vertices[:2])
                width=hypot(end.x-a.x,end.y-a.y)
                if width<(.01 if group=='shop' else 1.25):continue
                dx,dy=(end.x-a.x)/width,(end.y-a.y)/width
                def wall(x,y,z):
                    x+=width/2
                    return a.x+dx*x-dy*y,a.y+dy*x+dx*y,z
                if build(key,component,wall,width,h,b['floors'],f.normal.copy(),(a+end)/2-obj.location):
                    matched+=1
                elif group=='shop':
                    shopfronts.inferred(component,wall,width,h,b['floors'],'WhiteBrick' if key=='B_13673' else 'Concrete')
            assert matched>0,key
            obj['extra_walls' if group=='campus' else 'street_walls']=matched
            print('Revised elevation',key,matched)
