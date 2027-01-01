    def sixth(self):
        self.c.showPage()
        self.header('The taper cleared two bridges. One jam moved.','Follow-up run after inspecting the 24 additional layouts. Only the neck insert changed on the 12 mm demand V.',6)
        self.note(30,111,460,143,'Layout BI1  /  seed 155510',
            'Seven of sixteen capsules had passed below the cylindrical neck at the first closure. With the taper all sixteen passed. The first capsule seated and all eight commands then completed cleanly.')
        self.note(510,111,480,143,'Layout BK1  /  seed 155509',
            'Nine passed under the cylindrical neck. All sixteen passed with the taper, but the drum stalled immediately. At closure the leading tip was 18.3 mm past the lip and angled 35.8° from horizontal. No capsule was seated.',True)
        self.text(30,295,'The two demand V designs on all 72 layouts',17,navy,True)
        self.para(30,320,'The first 48 layouts were part of the primary comparison. The last 24 tapered runs were added after the straight neck showed two isolated bridges. Treat the combined numbers as descriptive. The two layouts above were the only two isolated neck flags among these 72 straight-neck demand runs.',954,3,12.4)
        data={r['design']:r for r in overall([x for tag in ('held','extras','passive','latecone') for x in read(tag) if x['design'] in (SLIM,NARROW)])}
        self.grid(378,[230,115,119,91,100,101,99,105],['12 mm demand V','Neck clear','8 singles','8 clean','Target','Strict','Warning','Stall'],
          [[n]+[data[a][k] for k in 'allclear raw passed metered strict7 press stop'.split()] for a,n in ((SLIM,'Short shoulder, 30 mm'),(NARROW,'Long taper, 30 mm'))],[],30)
        self.text(30,509,'What I would build for a bench test',17,navy,True)
        self.para(30,535,'Keep the two centered wings interchangeable with a single side shelf. Use the same 12 mm opening and a removable neck insert. A long taper requires compatible bottle geometry. It cannot enlarge a smaller bottle opening. Pulse the shelf only on demand and compare with an unpowered shelf before testing automatic indexing.',945,4,13)
        self.note(30,611,960,86,'What the design still lacks',
         'The simulation assumes a perfect count, a lossless motion coupling, and prescribed motion under load. The side shelf did better in some sensitivity checks. No configuration has demonstrated reliable dispensing. Keep the neck and the lower shelf visible in the physical test.')
        self.footer('116 configurations including controls   /   1,956 starts   /   12,252 attempted commands   /   No double exit observed   /   No hardware tests')
