"""Modular hand test fixture. Millimeter coordinates, front at negative Y."""
import csv
import json
from datetime import datetime
from itertools import combinations
from pathlib import Path
from math import sqrt
import cadquery as cq
import trimesh as tm

ROOT = Path(__file__).resolve().parent
PROFILES = ROOT.parent/'checks'/'profiles_261229_2304.json'
R, HALF, PLANE, END = 22., 14.8, 15.2, 19.2
TIES = [(s*27.,z) for s in (-1,1) for z in (-15.,37.)]
LOCATORS = [(x,z) for x in (-27.,27.) for z in (-8.,8.)]
PIN, SOCKET, RECEPTOR = 1.50, 1.52, 1.55
PIN_DEPTH, PIN_EXPOSED = 8.50, 3.50
SHAFT, FLAT, KEY_GAP = 5.50, 4.20, .15
JOURNAL, BEARING = 4., 4.10
TEAL, BONE, NIGHT, GOLD, CORAL = '0A9285','D9E5E6','21536A','F4AC36','F46A45'


def verify(test, detail):
    if not test:
        raise ValueError(detail)


def rod(radius, a, b, x=0., z=0.):
    return cq.Solid.makeCylinder(radius,b-a,(x,a,z),(0,1,0))


def profile(points, a, b):
    return cq.Workplane('XZ',origin=(0,b,0)).polyline([tuple(p) for p in points]).close().extrude(b-a).val()


def dshaft(a,b,gap=0.):
    trim = cq.Solid.makeBox(16,b-a+2,6,(-8,a-1,FLAT+gap))
    return rod(SHAFT+gap,a,b).cut(trim).clean()


def one(s,label):
    verify(s.isValid() and len(s.Solids())==1 and s.Volume()>0,label)
    return s.Solids()[0]


def clear(a,b,minimum,label):
    d = a.distance(b)
    verify(d>=minimum-1e-5, f'{label} gap only {d} mm')
    return round(d,5)


def check_pairs(parts):
    for k,j in combinations(parts,2):
        a,b = parts[k],parts[j]
        if a.distance(b)<1e-6:
            v = a.intersect(b).Volume()
            verify(v<1e-5,f'{k} and {j} intersect by {v} cubic mm')


class Fixture:
    def __init__(self,items):
        self.config = {(c['pill'],c['name']):c for c in items}
        verify(len(self.config)==len(items)==32,'Expected 32 product and setup pairs')
        self.pills = list(dict.fromkeys(c['pill'] for c in items))
        self.base = items[0]
        for c in items:
            verify(c['left']==self.base['left'] and c['right']==self.base['right'] and
                   c['flat'] and c['gap']==2*PLANE and c['body_width']==2*HALF, 'Working envelope changed')
        self.passage = profile(self.base['left']+list(reversed(self.base['right'])),-16.,16.)
        self.shared = dict(left=self.wall('left',-1),right=self.wall('right',1),
                           rear=self.plate(1),front=self.plate(-1),shaft=self.drive())
        self.pins = {f'pin_{end}_{i}':rod(PIN,*sorted((s*(PLANE-PIN_DEPTH),s*(PLANE+PIN_EXPOSED))),x,z)
                     for end,s in [('front',-1),('rear',1)] for i,(x,z) in enumerate(LOCATORS)}
        self.swapped = {}
        self.guides = {}
        self.tests = {}
        self.colors = dict(left=BONE,right=BONE,rear=NIGHT,front=NIGHT,shaft=GOLD)
        self.library = []
        self.make_variants()

    def wall(self,k,side):
        # Both sides of the 14 mm outlet continue up to the exact circular bore.
        pts = self.base[k] + [(side*30,52),(side*32,50),(side*32,-29),(side*30,-31),
                              (side*7,-31),(side*7,-10),(self.base[k][0][0],-10)]
        wall = profile(pts,-PLANE,PLANE).cut(rod(22.5,-16,16))
        for x,z in TIES:
            if x*side>0:
                for a,b in [(-16,-4.7),(4.7,16)]:
                    wall = wall.cut(rod(1.25,a,b,x,z))
        for x,z in LOCATORS:
            if x*side>0:
                for a,b in [(-16,-6.2),(6.2,16)]:
                    wall=wall.cut(rod(SOCKET,a,b,x,z))
        return one(wall.clean(),k)

    @staticmethod
    def plate(side):
        a,b = sorted((side*PLANE,side*END))
        p = profile([(-32,-29),(-30,-31),(30,-31),(32,-29),(32,50),(30,52),(-30,52),(-32,50)],a,b)
        for x,z in TIES:
            p = p.cut(rod(1.8,a-1,b+1,x,z))
        for x,z in LOCATORS:
            p = p.cut(rod(RECEPTOR,a-1,b+1,x,z))
        return one(p.cut(rod(BEARING,a-1,b+1)), 'Plate')

    @staticmethod
    def drive():
        # The 30 mm D section remains captured between the two plates.
        shaft = dshaft(-15,15).fuse(rod(JOURNAL,-20.7,35))
        grip_flat = cq.Solid.makeBox(12,13,4,(-6,24,3))
        return one(shaft.cut(grip_flat).clean(),'Shaft')

    @staticmethod
    def rotor(c):
        r,f,z,h,b = c['r'], c['flare'],c['seat'],c['flare_z'],c['span']/2
        verify(0<b<HALF and FLAT+KEY_GAP < z < h < sqrt(R**2-r**2), 'Invalid pocket')
        cut = profile([(-r,z),(r,z),(r,h),(r+f,23),(-r-f,23),(-r,h)],-b,b)
        drum = rod(R,-HALF,HALF).cut(dshaft(-16,16,KEY_GAP)).cut(cut)
        # Two short blind bores take temporary pull screws on the removal face only.
        for x in (-13,13):
            drum = drum.cut(rod(1.25,-16,-8.8,x))
        return one(drum.clean(),'Drum')

    def guide_pair(self,c):
        k = c['lane']/2
        verify(0<k<PLANE,'Guide half gap')
        pair = {}
        for name,s in [('front_guide',-1),('rear_guide',1)]:
            v = [(s*k,22.6),(s*k,26),(s*PLANE,45),(s*PLANE,22.6)]
            prism = cq.Workplane('YZ',origin=(-24,0,0)).polyline(v).close().extrude(48).val()
            pair[name] = one(prism.intersect(self.passage).clean(),name)
        return pair

    def make_variants(self):
        for (pill,mode),c in self.config.items():
            ident = 'common' if mode=='common' else ('edge_' if mode=='edge' else 'rotor_')+pill
            if ident not in self.swapped:
                self.swapped[ident] = self.rotor(c)
            else:
                k = next(row for row in self.library if row['drum']==ident)
                verify(all(k[s]==c[s] for s in ('r','span','seat','flare','flare_z')),'Two profiles mapped to different pockets')
            guide = f'{mode}_{pill}' if c['guide'] else ''
            if guide:
                self.guides[guide] = self.guide_pair(c)
            self.library.append(dict(product=c['label'],pill=pill,mode=mode,drum=ident,insert=guide,
                gap_y=c['lane'],span=c['span'],width_x=round(c['r']*2,4),depth=round(R-c['seat'],4),
                r=c['r'],seat=c['seat'],flare_z=c['flare_z'],flare=c['flare'],
                end_land=round(HALF-c['span']/2,4)))

    def inspect(self):
        verify(len(self.swapped)==17 and len(self.guides)==16,'Count of drum or guide variants')
        check_pairs({**self.shared,**self.pins})
        env = rod(R,-HALF,HALF)
        slide = rod(R,-HALF-52,HALF)
        self.tests['turn_clearance_mm'] = {k:clear(env,self.shared[k],.4,k) for k in ['left','right','front','rear']}
        self.tests['slide_clearance_mm'] = {k:clear(slide,self.shared[k],.4,k) for k in ['left','right','rear']}
        # A continuous annular bound covers both the installed and withdrawn drum.
        # A 4 mm journal fits through the D bore as it clears the shaft.
        ring = slide.cut(dshaft(-68,16,KEY_GAP))
        self.tests['axial_key_gap_mm'] = clear(ring,self.shared['shaft'],KEY_GAP,'D bore')
        self.tests['shoulder_stop_mm'] = {k:clear(dshaft(-15,15),self.shared[k],.20,k) for k in ['rear','front']}
        plate_path = rod(64,-114,-PLANE).cut(rod(BEARING,-115,-14))
        self.tests['cover_pull_path_clearance_mm'] = clear(plate_path,self.shared['shaft'],BEARING-JOURNAL,'Front journal envelope')
        self.tests['journal_radial_mm'] = round(BEARING-JOURNAL,5)
        # For any radial direction the retained arc of the D section contains
        # a radius-SHAFT point whose projection is at least FLAT. This point
        # must still fit inside the circular portion of the mating hole.
        # Dropping the hole's flat constraint gives a conservative upper bound.
        eccentricity = sqrt(FLAT**2+(SHAFT+KEY_GAP)**2-SHAFT**2)-FLAT
        offset = eccentricity+BEARING-JOURNAL
        enlarged = rod(R+offset,-HALF,HALF)
        residual = min(clear(enlarged,self.shared[k],.20,k) for k in ('left','right'))
        guide_residual = min(clear(enlarged,w,.30,'Off-axis guide')
                             for pair in self.guides.values() for w in pair.values())
        verify(abs(residual-(22.5-R-offset))<1.e-5,'Radial budget')
        self.tests['finish_fit'] = dict(shaft_radius_mm=SHAFT,shaft_flat_mm=FLAT,
            bore_radius_mm=SHAFT+KEY_GAP,bore_flat_mm=FLAT+KEY_GAP,
            upper_bound_D_center_offset_mm=round(eccentricity,8),
            upper_bound_combined_offset_mm=round(offset,8),
            residual_envelope_to_housing_mm=residual,residual_envelope_to_guide_mm=guide_residual,
            assumptions='Parallel axes, exact nominal dimensions, aligned journals, no tilt, flex, wear, plate shift, surface texture or runout. Bounds conservatively ignore the bore flat.')
        # The four centers are symmetric around the bearing. Their mean
        # tracks its center for every rigid in-plane translation or rotation.
        verify(sum(x for x,z in LOCATORS)==sum(z for x,z in LOCATORS)==0,'Locator centroid')
        errors=RECEPTOR+SOCKET-2*PIN
        enlarged=rod(R+offset+errors,-HALF,HALF)
        plate_travel=rod(64,-114,-PLANE)
        for x,z in LOCATORS:
            plate_travel=plate_travel.cut(rod(RECEPTOR,-115,-14,x,z))
        for label,pin in self.pins.items():
            end=label.split('_')[1]
            wall='left' if pin.Center().x<0 else 'right'
            clear(pin,self.shared[wall],SOCKET-PIN,label)
            clear(pin,self.shared[end],RECEPTOR-PIN,label)
            clear(pin,slide,4.,label)
            if end=='front':
                clear(pin,plate_travel,RECEPTOR-PIN,label)
            verify(abs(pin.Volume()-3.14159265358979*PIN**2*12)<1e-6,label)
        self.tests['locators']=dict(count=len(self.pins),locator_xz_mm=LOCATORS,
            pin_mm=[2*PIN,12],socket_mm=[2*SOCKET,9],receiving_diameter_mm=2*RECEPTOR,
            center_play_bound_mm=round(errors,5),withdrawal_pin_to_plate_mm=round(RECEPTOR-PIN,5),
            residual_to_walls_mm=min(clear(enlarged,self.shared[k],.135,k) for k in ('left','right')),
            assumptions='Fixed nominal frame, parallel pin axes, no additional machining or placement errors')
        self.tests['drums']={}
        for name,part in self.swapped.items():
            row = next(r for r in self.library if r['drum']==name)
            point = lambda x,y,z:part.isInside((x,y,z),1e-6)
            hz = (row['seat']+row['flare_z'])/2
            w = row['r']
            b = row['span']/2
            verify(point(0,0,row['seat']-.01) and not point(0,0,row['seat']+.01),name+' floor')
            for s in (-1,1):
                verify(point(s*(w+.01),0,hz) and not point(s*(w-.01),0,hz),name+' side')
                verify(point(0,s*(b+.01),hz) and not point(0,s*(b-.01),hz),name+' end')
            self.tests['drums'][name] = dict(key_clearance_mm=clear(part,self.shared['shaft'],KEY_GAP,name),
                end_land_mm=row['end_land'],pocket_probe_tolerance_mm=.01)
        self.tests['insert_path_mm']={}
        for name,pair in self.guides.items():
            check_pairs({**self.shared,**pair})
            self.tests['insert_path_mm'][name] = min(clear(p,slide,.6,name) for p in pair.values())
        check_pairs({**self.shared,'rotor':self.swapped['rotor_far10']})

    @staticmethod
    def step(path,parts):
        asm = cq.Assembly(name='Hand_fixture')
        for name,(part,rgb) in parts.items():
            asm.add(part,name=name,color=cq.Color(*(x/255 for x in bytes.fromhex(rgb))))
        asm.export(str(path))
        rebuilt = cq.Assembly.load(str(path))
        bodies = {name.split('/')[-1]:s.moved(loc) for s,name,loc,color in rebuilt}
        verify(set(parts)==set(bodies),str(path))
        for k,(s,col) in parts.items():
            b = one(bodies[k],k)
            verify(abs(b.Volume()-s.Volume())<.002 and (b.Center()-s.Center()).Length<.001,'STEP reload '+k)
        return len(bodies)

    @staticmethod
    def mesh(path,part):
        # Place the front face of the drum up and its flat rear face on the bed.
        item = part.rotate((0,0,0),(1,0,0),-90)
        b = item.BoundingBox()
        item = item.translate((-(b.xmin+b.xmax)/2,-(b.ymin+b.ymax)/2,-b.zmin))
        item.exportStl(str(path),tolerance=.018,angularTolerance=.065,relative=False)
        m = tm.load_mesh(path)
        verify(m.is_volume and m.is_watertight and m.body_count==1 and m.is_winding_consistent,path.name)
        verify(abs(float(m.volume)/part.Volume()-1)<.002 and abs(m.bounds[0,2])<.0001,path.name)
        return dict(bed_dimensions_mm=m.extents.round(4).tolist(),triangles=len(m.faces),watertight=bool(m.is_watertight),
                    valid_volume=bool(m.is_volume),connected_components=int(m.body_count))

    def save(self):
        self.inspect()
        stamp = datetime.now().strftime('%y%m%d_%H%M')
        out = ROOT/f'kit_{stamp}'
        out.mkdir()
        for folder in ['drums','shared','guide_geometry']:(out/folder).mkdir()
        # Millimetre drilling layout, read back to verify four pin centers.
        import ezdxf
        dxf=ezdxf.new('R2010',units=4)
        for layer in ['OUTLINE','M3_CLEARANCE','JOURNAL','PIN_CENTERS']:
            dxf.layers.add(layer)
        model=dxf.modelspace()
        model.add_lwpolyline([(-32,-29),(-30,-31),(30,-31),(32,-29),(32,50),(30,52),(-30,52),(-32,50)],
            close=True,dxfattribs={'layer':'OUTLINE'})
        for layer,pts,radius in [('M3_CLEARANCE',TIES,1.8),('JOURNAL',[(0,0)],BEARING),('PIN_CENTERS',LOCATORS,RECEPTOR)]:
            for pt in pts:model.add_circle(pt,radius,dxfattribs={'layer':layer})
        pattern=out/f'cover_drill_{stamp}.dxf'
        dxf.saveas(pattern)
        chk=ezdxf.readfile(pattern)
        drawn=[(e.dxf.center.x,e.dxf.center.y) for e in chk.modelspace() if e.dxf.layer=='PIN_CENTERS']
        verify(chk.units==4 and drawn==LOCATORS,'DXF pin pattern')
        self.tests['stl']={}
        for group,parts in [('shared',self.shared),('drums',self.swapped)]:
            for k,s in parts.items():
                self.tests['stl'][k] = self.mesh(out/group/f'{k}_{stamp}.stl',s)
        base = {k:(s,self.colors[k]) for k,s in self.shared.items()}
        base.update({k:(s,CORAL) for k,s in self.pins.items()})
        base['rotor_far10'] = self.swapped['rotor_far10'],TEAL
        demo = {k:(s.translate((0,-93 if k=='front' else -52 if k=='rotor_far10' else 0,0)),c)
                for k,(s,c) in base.items()}
        check_pairs({k:s for k,(s,c) in demo.items()})
        steplog = {}
        for k,parts in [('assembled',base),('exploded',demo)]:
            steplog[k]=self.step(out/f'{k}_{stamp}.step',parts)
        library = {name:(shape.translate(((i%5)*50,0,-(i//5)*50)),TEAL if name.startswith('rotor') else
                                      CORAL if name.startswith('edge') else GOLD)
                   for i,(name,shape) in enumerate(self.swapped.items())}
        steplog['library']=self.step(out/f'drum_library_{stamp}.step',library)
        for k,pair in self.guides.items():
            steplog[k]=self.step(out/'guide_geometry'/f'{k}_{stamp}.step',{name:(part,CORAL) for name,part in pair.items()})
        self.tests['step_reopened_solid_counts']=steplog
        self.tests['scope']='Nominal finish-to-fit solids. No physical or dispensing test. Guide STEP pairs are geometry references only. Use the integral cover set.'
        # A bare run reuses the edge rotor between the standard flat pair.
        bare = [dict(r,mode='bare',insert='',gap_y=2*PLANE) for r in self.library if r['mode']=='edge']
        with (out/f'key_{stamp}.csv').open('x',newline='') as handle:
            wr = csv.DictWriter(handle,fieldnames=list(self.library[0]))
            wr.writeheader()
            wr.writerows(self.library+bare)
        (out/f'checks_{stamp}.json').write_text(json.dumps(self.tests,indent=2))
        print(out,self.tests['turn_clearance_mm'],self.tests['slide_clearance_mm'],len(self.tests['stl']),flush=True)
        return out

if __name__=='__main__':
    Fixture(json.loads(PROFILES.read_text())).save()
