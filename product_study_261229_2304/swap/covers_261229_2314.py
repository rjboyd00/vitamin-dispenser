"""Separate guided covers for the inert mock-up. CAD relief at the housing is 0.25 mm."""
from swap_261229_2314 import (cq, Fixture, verify, one, clear, check_pairs, ROOT, PROFILES, R, HALF,
                             rod, datetime, json, csv, TEAL, NIGHT)

class PlateSet(Fixture):
    def export_covers(self):
        tag = datetime.now().strftime('%y%m%d_%H%M')
        root = ROOT/f'covers_{tag}'
        root.mkdir()
        # Erode the constant XZ passage so that each taper clears both walls.
        loop = [tuple(x) for x in self.base['left']+list(reversed(self.base['right']))]
        passage = cq.Workplane('XZ', origin=(0,17,0)).polyline(loop).close().offset2D(-.25,kind='arc').extrude(34)
        self.passage = one(passage.val(),'Inward offset')
        report,rows = {},[]
        sweep = rod(R,-72,72)
        for (pill,mode),c in self.config.items():
            if not c['guide']:continue
            ident = mode+'_'+pill
            slot = ('edge_' if mode=='edge' else 'rotor_')+pill
            pair = self.guide_pair(c)
            plates = {}
            report[ident] = rec = {}
            for end in ('front','rear'):
                wedge = pair[end+'_guide']
                # The walls span the constant XZ profile, so translating a fixed
                # guide away from the barrel never decreases the XZ separation.
                wall_gap = min(clear(wedge,self.shared[k],.2499,k) for k in ['left','right'])
                drum_gap = clear(wedge,sweep,.60,ident)
                plate = one(self.shared[end].fuse(wedge).clean(),end)
                verify(abs(plate.Volume()-self.shared[end].Volume()-wedge.Volume())<.001,end)
                plates[end] = plate
                pin_gap=min(clear(plate,pin,.05,k) for k,pin in self.pins.items() if end in k)
                bed = plate.rotate((0,0,0),(1,0,0),180) if end=='front' else plate
                mesh = self.mesh(root/f'{ident}_{end}_{tag}.stl',bed)
                rec[end] = dict(pin_gap_mm=pin_gap,min_wall_gap_mm=wall_gap,min_swept_gap_mm=drum_gap,**mesh)
            lane = clear(plates['front'],plates['rear'],c['lane']-.0001,ident)
            verify(abs(lane-c['lane'])<.0001, 'Wrong inlet width')
            rec['inlet_mm'] = lane
            rec['drum'] = slot
            rows.append(dict(variant=ident,drum=slot,lane_mm=lane,
                front=f'{ident}_front_{tag}.stl',rear=f'{ident}_rear_{tag}.stl'))
            if ident=='guided_far10':
                assembly={**self.shared,**self.pins,**plates,slot:self.swapped[slot]}
                check_pairs(assembly)
                installed = {k:(s,self.colors.get(k,TEAL)) for k,s in assembly.items()}
                self.step(root/f'guided_example_{tag}.step',installed)
                # Include one cover pair in global position for inspecting the
                # inlet without the frame. A joined cover prints in one piece.
                self.step(root/f'guide_pair_{tag}.step',{k:(p,NIGHT) for k,p in plates.items()})
        verify(len(report)==16,'Number of guided pairs')
        (root/f'checks_{tag}.json').write_text(json.dumps(report,indent=2))
        with (root/f'index_{tag}.csv').open('x',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        print(root,len(report),flush=True)

if __name__=='__main__':
    PlateSet(json.loads(PROFILES.read_text())).export_covers()
