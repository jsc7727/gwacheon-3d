"""Street elevations identified by both a sign and the mapped building.

Wall frames use the end of the negative-x return as the left edge viewed
from the street. Distances and recesses are visual estimates in metres.
"""
from architecture import block
from fieldwork import lettering


def facade(key,component,wall,width,h,floors,normal,mid):
    skin,trim=component('Facade'),component('Trim')
    half=width/2
    def face(mat,x0,x1,z0,z1,depth=.045):
        skin(mat,[wall(x-half,-depth,z) for x,z in ((x0,z0),(x1,z0),(x1,z1),(x0,z1))])
    def piece(mat,x0,x1,z0,z1,a,b):
        block(trim,mat,wall,x0-half,x1-half,-b,-a,z0,z1)
    def text(label,mat,x,z,d,w,ht):
        lettering(component('Sign'),wall,label,mat,x-half,z,d,w,ht)
    def sash(x0,x1,z0,z1,panes=1,cross=False,corner=False):
        face('Shade',x0,x1,z0,z1,.116)
        piece('Alu',x0-.025,x1+.025,z0-.048,z0+.025,.123,.219)
        piece('Frame',x0,x1,z1-.045,z1,.123,.175)
        for j in range(panes+1):
            x=x0+(x1-x0)*j/panes
            piece('Frame',x-.025,x+.025,z0,z1,.123,.179)
            if j==panes:break
            end=x+(x1-x0)/panes
            face('Pane3' if not corner else 'Smoked',x+.027,end-.027,z0+.03,z1-.052,.127)
        if cross:
            z=z0+.37*(z1-z0)
            piece('Frame',x0,x1,z,z+.047,.133,.18)
    if key=='B_13673':
        # The small arcs in the GIS are individual edges, some <20cm.
        # Use the GIS as the curve itself, including the return into the notch.
        if mid.x>4 and mid.y>-.3 and width<3:
            face('Brick',0,width,0,h,.045)
            if .32<width<.40 and normal.x>.98:
                for j in range(9):
                    z=1.35+j*1.53
                    sash(.065,width-.065,z,z+.23,corner=True)
            return True
        if normal.x>.82 and normal.y<-.36 and width>2:
            # Two collinear edges make up the east side. Keep the brickwork
            # on the short one continuous with the round stair tower.
            storefront=width>7
            edge=4.05 if storefront else 0
            face('Brick',edge,width,0,h,.047)
            for n in range(round((width-edge)/.117)):
                x=edge+.023+n*.117
                face('Earth',x,x+.018,0,h,.055)
            if not storefront:
                for j in range(8):
                    z=1.9+1.55*j
                    sash(width*.65,width*.65+.226,z,z+.23,corner=True)
                return True
            face('WhiteBrick',0,edge,0,h,.045)
            face('Frame',0,.91,0,3.85,.087)
            sash(.94,edge-.12,.08,3.62,3)
            piece('Steel',edge-.64,edge-.61,1.06,1.67,.18,.241)
            text('A E','PearlWhite',.44,3.07,.13,.56,.26)
            text('H O','PearlWhite',.44,2.72,.13,.56,.26)
            for floor in range(1,4):
                lo=h*floor/4+.92
                sash(.02,2.08,lo,lo+1.94,2)
                sash(2.97,3.62,lo,lo+1.94)
                face('Sand',.04,.61,lo+.03,lo+1.88,.159)
                piece('Frame',1.1,2.08,lo+.63,lo+.684,.159,.188)
            sash(5.66,6.91,.04,3.46)
            piece('Steel',6.72,6.75,1.07,1.7,.19,.28)
            piece('Obsidian',5.04,5.48,1.42,2.06,.1,.15)
            piece('Stone',7.01,7.33,2.2,2.43,.1,.14)
            text('26','Frame',7.17,2.31,.16,.23,.14)
            # Mortar bed and raised pads catch different reflections per unit.
            face('Alu',5.47,7.1,4.42,h-.53,.091)
            for i in range(8):
                for j in range(57):
                    x=5.49+i*.199
                    z=4.45+j*.2
                    piece('Wave' if (i+2*j)%5 else 'Pane2',x,x+.178,z,z+.18,.109,.14)
                    face('Pane1',x+.014,x+.16,z+.018,z+.163,.148)
            piece('Frame',0,width,3.72,3.80,.061,.13)
            return True
        if normal.y>.82 and width>8:
            face('WhiteBrick',0,width,3.63,h,.081)
            face('Shade',0,width,.02,3.63,.036)
            for x,w in ((.2,.56),(1.93,1.53),(width-.34,.28)):
                piece('Frame',x,x+w,0,3.68,.055,.36)
            for j in range(1,4):
                z=h*j/4+.89
                sash(.58,1.06,z,z+1.74,cross=True)
                if j<3:sash(2.16,3.92,z,z+1.74,2,True)
                sash(4.73,5.44,z,z+1.74,cross=True)
                if j==1:
                    face('Frame',6,7.21,z,z+1.8,.115)
                    sash(7.23,width-.025,z,z+1.8)
                elif j==2:sash(6.06,7.23,z,z+1.74,cross=True)
            return True
    elif key=='B_3114':
        # Two perpendicular walls are visible from the opposite kerb.
        if normal.x>.8 and 13<width<15:
            face('Stone',0,width,0,h,.048)
            for n in range(1,14):
                face('Graphite',width*n/14,width*n/14+.025,0,h,.061)
            for j in range(1,9):
                z=h*j/9
                face('Graphite',0,width,z,z+.028,.068)
            for j in range(2):
                z=3.43+j*2.68
                sash(.81,width*.48,z,z+1.72,3)
                sash(width*.54,width-.72,z,z+1.72,3)
            sash(.44,width-.44,.12,2.99,8)
            piece('Obsidian',-.12,width+.12,3.0,3.22,.09,1.15)
            piece('Crimson',.12,width-.12,8.12,9.71,.09,.36)
            piece('Zinc',0,width,9.71,9.83,.048,.43)
            text('만 보 성','PearlWhite',width*.51,8.96,.398,width*.71,1.22)
            text('만보성','Crimson',width*.49,2.56,.265,3.57,.58)
            return True
        if normal.y<-.8 and width>25:
            face('Concrete',0,width,0,h,.054)
            for j in range(15):
                z=h*j/15
                face('Stone',0,width,z,z+.017,.068)
            for j in range(1,18):
                x=width*j/18
                face('Stone',x,x+.017,0,h,.068)
            for i in range(3):
                z=i*3.15+.88
                for u,w in ((.15,.15),(.43,.039),(.55,.046),(.68,.089),(.86,.084)):
                    sash(width*u,width*(u+w),z,z+1.52,2 if w>.065 else 1)
            piece('Frame',0,width,h-.18,h,.075,.28)
            return True
    return False


def inferred(component,wall,width,h,count,material):
    """Secondary openings on the unobserved returns, never duplicate signs."""
    if width<1.5:return
    left=-width*.5
    span=width/max(1,round(width/3.7))
    skin=component('Facade')
    skin(material,[wall(x,-.034,z) for x,z in
                  ((left,0),(-left,0),(-left,h),(left,h))])
    for n in range(count):
        low=h*(n+.31)/count
        top=h*(n+.79)/count
        for j in range(round(width/span)):
            a=left+(j+.25)*span
            b=left+(j+.73)*span
            skin('Pane1',[wall(x,-.067,z) for x,z in ((a,low),(b,low),(b,top),(a,top))])
            block(component('Trim'),'Alu',wall,a-.05,b+.05,-.18,-.061,low-.056,low)
