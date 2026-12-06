"""Skyrim PEX reader and mocked execution support."""
import struct
ARGC = [0,3,3,3,3,3,3,3,3,3,2,2,2,2,2,3,3,3,3,3,1,2,2,3,2,3,1,3,3,3,2,2,3,3,4,4]
def u16(n): return struct.pack('>H', n)

def u32(n): return struct.pack('>I', n)

class Pex:
    def __init__(self, data):
        self.data, self.p = data, 0
        assert data[:4] == bytes.fromhex('FA57C0DE')
        self.take(16)
        for _ in range(3): self.string()
        self.strings=[]
        for _ in range(self.word()): self.string()
        self.debug_start = self.p
        if self.byte():
            self.take(8)
            for _ in range(self.word()):
                self.take(7)
                self.take(self.word()*2)
        self.debug_end = self.p
        self.take(self.word()*3)
        assert self.word() == 1
        self.take(2)
        self.size_pos = self.p
        self.object_size = self.dword()
        self.take(10)
        for _ in range(self.word()):
            self.take(8); self.value()
        for _ in range(self.word()):
            self.take(10)
            flags = self.byte()
            if flags & 4: self.take(2)
            else:
                if flags & 1: self.function()
                if flags & 2: self.function()
        self.states = []
        for _ in range(self.word()):
            name = self.word(); countpos = self.p; count = self.word()
            funcs = []
            for _ in range(count):
                start = self.p; fname = self.word(); f = self.function()
                f.update(start=start, name=fname)
                funcs.append(f)
            self.states.append(dict(name=name,countpos=countpos,end=self.p,funcs=funcs))
        assert self.p == len(data), (self.p, len(data))

    def take(self,n):
        result=self.data[self.p:self.p+n]; assert len(result)==n
        self.p+=n; return result
    def byte(self): return self.take(1)[0]
    def word(self): return struct.unpack('>H',self.take(2))[0]
    def dword(self): return struct.unpack('>I',self.take(4))[0]
    def string(self):
        if not hasattr(self,'strings'): self.strings=[]
        self.strings.append(self.take(self.word()).decode('utf-8'))
    def value(self):
        start=self.p; t=self.byte()
        assert t <= 5
        self.take([0,2,2,4,4,1][t])
        return self.data[start:self.p]
    def function(self):
        body=self.p; self.take(9)
        self.take(self.word()*4)
        self.take(self.word()*4)
        countpos=self.p; count=self.word(); code=[]
        for _ in range(count):
            start=self.p; op=self.byte(); assert op<len(ARGC)
            args=[self.value() for _ in range(ARGC[op])]
            if op in (23,24,25):
                n=self.value(); assert n[0]==3
                args += [self.value() for _ in range(struct.unpack('>i',n[1:])[0])]
            code.append(self.data[start:self.p])
        return dict(body=body,countpos=countpos,end=self.p,code=code)
    def idx(self,s):
        return next(i for i,v in enumerate(self.strings) if v.lower()==s.lower())
    def ident(self,s): return b'\x01'+u16(self.idx(s))
    def method(self,name,flag):
        return b'\x17'+self.ident(name)+self.ident('self')+self.ident('::nonevar')+b'\x03'+u32(1)+b'\x05'+bytes([flag])
    def find(self,state,function):
        st=next(s for s in self.states if self.strings[s['name']].lower()==state.lower())
        f=next(f for f in st['funcs'] if self.strings[f['name']].lower()==function.lower())
        return st,f
    def write(self,edits,path):
        # Debug line maps are removed since instruction counts changed.
        edits=edits+[(self.debug_start,self.debug_end,b'\x00')]
        delta=sum(len(v)-(b-a) for a,b,v in edits if a>self.size_pos)
        edits.append((self.size_pos,self.size_pos+4,u32(self.object_size+delta)))
        result=self.data
        for a,b,v in sorted(edits,reverse=True): result=result[:a]+v+result[b:]
        patched=Pex(result)  # Parse every instruction and consume the whole output.
        # Verify that no other state function changed, including defeat narratives.
        changed=set()
        for st in self.states:
            state=self.strings[st['name']]
            for old in st['funcs']:
                name=self.strings[old['name']]
                _,new=patched.find(state,name)
                if self.data[old['start']:old['end']] != result[new['start']:new['end']]:
                    changed.add((state.lower(),name.lower()))
        expected=({('bleedingout','onbeginstate')} if path.name=='daymoyl_monitorscript.pex'
                  else {('daymoylactive_bleedoutmethod','updatebleedoutanim')})
        assert changed==expected, changed
        if path.name=='daymoyl_monitorscript.pex':
            _,begin=patched.find('bleedingout','onBeginState')
            _,end=patched.find('bleedingout','onEndState')
            assert begin['code'][-1]==patched.method('SetPlayerControl',1)
            assert end['code']==[patched.method('SetPlayerControl',0)]
        else:
            _,update=patched.find('daymoylactive_bleedoutmethod','UpdateBleedoutAnim')
            assert update['code']==[]
        path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(result)
def value(p, raw):
    kind = raw[0]
    if kind in (1, 2):
        result = p.strings[struct.unpack('>H', raw[1:])[0]]
        return (kind, result.lower() if kind == 1 else result)
    if kind == 3: return kind, struct.unpack('>i', raw[1:])[0]
    if kind == 4: return kind, struct.unpack('>f', raw[1:])[0]
    if kind == 5: return kind, bool(raw[1])
    return kind, None

def instructions(p, fun):
    result = []
    for raw in fun['code']:
        args, pos = [], 1
        while pos < len(raw):
            length = [1,3,3,5,5,2][raw[pos]]
            args.append(value(p, raw[pos:pos+length]))
            pos += length
        result.append((raw[0], args))
    return result

def signature(p, f):
    pos = f['body']
    name = lambda off: p.strings[struct.unpack_from('>H',p.data,off)[0]].lower()
    ret = name(pos)
    count, = struct.unpack_from('>H',p.data,pos+9)
    params = [(name(pos+11+i*4),name(pos+13+i*4)) for i in range(count)]
    return ret, params

class Native:
    def __init__(self, **fields): self.__dict__.update(fields)

class VM:
    def __init__(self, p, state='bleedingout', active=False, external=False, dead=False, spell=True, deferred=False, phases=4):
        self.p = p
        self.external, self.dead, self.spell, self.deferred = external, dead, spell, deferred
        self.face = Native(enabled=True)
        self.player = Native()
        self.sm = Native(painexpr=self.face, condiexp_fatigue1=Native())
        self.sm.pctracking = self
        self.config = Native(go=self.sm, currentexpression='Random')
        self.monitor = Native(state=state)
        self.globalvar = Native(value=int(active))
        self.vars = {'self':self, '::playerref_var':self.player, '::sm_var':self.sm,
                     'damonitor':self.monitor, '::dapainactive_var':active,
                     'dapainphase':2 if active else 0, '::condiexp_modsuspended_var':self.globalvar,
                     '::pctracking_var':self, 'daconfig':self.config,
                     'dalaststatus':'', '::condiexp_verbose_var':Native(value=0),
                     '::config_var':self.config, 'playing':True}
        self.applied, self.scheduled, self.cleanup, self.updates = [], [], 0, 0
        self.logs = []
        self.phases = phases

    @property
    def dapainactive(self): return self.vars['::dapainactive_var']

    def method(self, obj, method, args):
        if obj is self:
            if method == 'registerforsingleupdate': self.scheduled.append(args[0]); return
            if method == 'checkmouthwearable': return False
            if method == 'checksuspendexternal': return self.external
            return self.run(method, args)
        if obj is self.player:
            if method == 'isdead': return self.dead
            if method == 'hasspell': return self.spell
        if obj is self.monitor:
            if method == 'isrunning': return True
            if method == 'getstate': return obj.state
        if obj is self.sm:
            if method == 'checksuspendexternal': return self.external
            if method == 'onupdateexecute':
                self.updates += 1
                self.globalvar.value = int(self.dapainactive or self.external)
                return
        if obj is self.face:
            if method == 'phasesforactor': return self.phases
            if method == 'apply': self.applied.append(args); return
        if isinstance(obj,Native) and method == 'getvalueint': return obj.value
        raise AssertionError(('unmocked method', obj, method, args))

    def static(self, cls, method, args):
        if method == 'log': self.logs.append(args[0]); return
        if method in ('trace','trace_line'): return
        if method == 'getmodbyname': return 255
        if method == 'shoulddeferpollingplayer3d': return self.deferred
        if method == 'getplayerspeechtarget': return None
        if method in ('ismouthbusymfg', 'isindialoguemfg'): return False
        if method == 'randomint': return args[0]
        if method == 'mfgcleanup': self.cleanup += 1; return
        raise AssertionError(('unmocked static',cls,method,args))

    def run(self, method, args=()):
        _, fun = self.p.find('', method)
        assert fun['code'], f'{method} is empty/native, not an implementation'
        _, params = signature(self.p, fun)
        env = dict(zip((n for n,t in params), args))
        types = dict(params)
        pos = fun['body']+11+4*len(params)
        count, = struct.unpack_from('>H',self.p.data,pos)
        for i in range(count):
            n,t = struct.unpack_from('>HH',self.p.data,pos+2+i*4)
            types[self.p.strings[n].lower()] = self.p.strings[t].lower()
        def get(v): return env.get(v[1],self.vars.get(v[1])) if v[0] == 1 else v[1]
        def put(v,x):
            if v[1] in self.vars: self.vars[v[1]] = x
            else: env[v[1]] = x
        ops = instructions(self.p, fun)
        pc, steps = 0, 0
        while pc < len(ops):
            steps += 1
            assert steps < 2000
            op,a = ops[pc]
            if op == 10: put(a[0],not get(a[1]))
            elif op == 13: put(a[0],get(a[1]))
            elif op == 14:
                typ=types.get(a[0][1]); raw=get(a[1])
                put(a[0],bool(raw) if typ=='bool' else str(raw) if typ=='string' else raw)
            elif op in (15,16,17,18,19):
                left,right = get(a[1]),get(a[2])
                if isinstance(left,str) and isinstance(right,str): left,right = left.lower(),right.lower()
                put(a[0],{15:lambda:left==right,16:lambda:left<right,17:lambda:left<=right,18:lambda:left>right,19:lambda:left>=right}[op]())
            elif op == 20: pc += get(a[0]); continue
            elif op in (21,22):
                if bool(get(a[0])) == (op == 21): pc += get(a[1]); continue
            elif op == 23: put(a[2],self.method(get(a[1]),a[0][1],[get(x) for x in a[4:]]))
            elif op == 25: put(a[2],self.static(a[0][1],a[1][1],[get(x) for x in a[4:]]))
            elif op == 26: return get(a[0])
            elif op in (1, 2, 27): put(a[0],get(a[1])+get(a[2]))
            elif op in (3, 4): put(a[0],get(a[1])-get(a[2]))
            elif op in (5, 6): put(a[0],get(a[1])*get(a[2]))
            elif op == 28: put(a[2],getattr(get(a[1]),a[0][1]))
            elif op == 29: setattr(get(a[1]),a[0][1],get(a[2]))
            else: raise AssertionError(('unsupported opcode',op))
            pc += 1
