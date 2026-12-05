from pathlib import Path
import importlib.util, struct, subprocess, json, hashlib, zipfile

ROOT = Path(__file__).resolve().parent
from tools import pex as bc, plugin as old
PACKAGE = ROOT/'package'

class VM(bc.VM):
    def __init__(self, p, health, enabled=True, dead=False, transition=None):
        class StateView:
            def __getattr__(self, key): return getattr(p,key)
            def find(self, state, name): return p.find('NotReacting' if name.lower()=='onhit' else state,name)
        self.p, self.health, self.enabled, self.dead = StateView(), health, enabled, dead
        self.transition = transition
        self.player = bc.Native()
        self.config = bc.Native(condiexp_globalpain=bc.Native(value=int(enabled)), currentexpression='Pain' if health < .5 else 'Angry')
        self.vars = {'self':self, '::playerref_var':self.player, '::config_var':self.config,
                     '::openmouth_var':False, '::vampire_var':bc.Native(),
                     '::condiexp_modsuspended_var':bc.Native(value=0),
                     '::condiexp_verbose_var':bc.Native(value=0),
                     '::condiexp_po3extenderinstalled_var':bc.Native(value=1)}
        self.writes, self.scheduled = [], []
    def method(self, obj, method, args):
        if obj is self:
            if method == 'registerforsingleupdate': self.scheduled.append(args[0]); return
            if method == 'gotostate': return
            return self.run(method, args)
        if obj is self.player:
            if method == 'getactorvaluepercentage': return self.health
            if method == 'isdead': return self.dead
            if method == 'isincombat': return True
            if method == 'haskeyword': return False
            if method == 'setexpressionoverride': self.writes.append((method,self.health,self.dead)); return
        if method in ('getvalue','getvalueint'): return obj.value
        raise AssertionError(('method',method))
    def static(self, cls, method, args):
        if method == 'canwriteface': return not self.dead
        if method == 'shoulddeferpollingplayer3d': return False
        if method in ('verbose','trace'): return
        if method == 'randomnumber': return 1
        if method == 'wait':
            if self.transition:
                self.health, self.dead = self.transition
            return
        if method in ('setphoneme','resetmfgsmooth'):
            # These calls use the byte-identical DX utility with death guards.
            self.writes.append((method,self.health,self.dead))
            return
        raise AssertionError(('static',method))

def main():
    before = list(old.records((ROOT/'baseline/Conditional Expressions.esp').read_bytes()))
    after = list(old.records((PACKAGE/'Conditional Expressions.esp').read_bytes()))
    assert len(before)==len(after)
    changed = [(a,b) for a,b in zip(before,after) if a!=b]
    assert len(changed)==1 and changed[0][0][:2]==(b'SPEL',0x03000D61)
    def effects(body):
        result={}; current=None
        for k,v in old.subrecords(body):
            if k==b'EFID': current=struct.unpack('<I',v)[0]; result[current]=[]
            if current is not None: result[current].append((k,v))
        return result
    a,b = [effects(x[2]) for x in changed[0]]
    for effect in a:
        if effect not in (0x03000810,0x03000811): assert a[effect]==b[effect]
    pain = [v for k,v in b[0x03000811] if k==b'CTDA']
    anger = [v for k,v in b[0x03000810] if k==b'CTDA']
    assert len(pain)==5 and len(anger)==8
    assert not any(struct.unpack_from('<H',v,8)[0]==289 for v in pain)
    def evaluate(conditions, health, combat, enabled):
        group=False
        for c in conditions:
            op=c[0]; compare=struct.unpack_from('<f',c,4)[0]
            fn=struct.unpack_from('<H',c,8)[0]; arg=struct.unpack_from('<I',c,12)[0]
            if fn==74: actual=int(enabled) if arg==0x03000806 else 1 if arg==0x03000805 else 0
            elif fn==289: actual=int(combat)
            elif fn==640: assert arg==24; actual=health
            elif fn==69: actual=0
            else: raise AssertionError(fn)
            comparison=op>>5
            ok={0:lambda:actual==compare,3:lambda:actual>=compare,4:lambda:actual<compare}[comparison]()
            group = group or ok
            if not op&1:
                if not group:return False
                group=False
        return True
    cases=0
    for health in (0,.1,.49,.49999,.5,.50001,1):
        for combat in (False,True):
            for enabled in (False,True):
                assert evaluate(pain,health,combat,enabled)==(enabled and health<.5)
                assert evaluate(anger,health,combat,enabled)==(combat and (not enabled or health>=.5))
                cases+=1
    print(f'PASS: only two effect-condition lists changed; {cases} actual plugin condition cases')
    p=bc.Pex((PACKAGE/'Scripts/CondiExp_AngryScript.pex').read_bytes())
    original=bc.Pex((ROOT/'baseline/Scripts/CondiExp_AngryScript.pex').read_bytes())
    for state in original.states:
        for f in state['funcs']:
            _,new=p.find(original.strings[state['name']],original.strings[f['name']])
            assert bc.signature(original,f)==bc.signature(p,new)
            if f['code']:assert new['code']
    cases=0
    for health in (.1,.49,.49999,.5,.50001,1):
        for enabled in (False,True):
            vm=VM(p,health,enabled)
            assert vm.run('PainHasPriority')==(enabled and health<.5)
            vm.run('OnUpdate')
            assert bool(vm.writes)==(not enabled or health>=.5)
            for method,args in [('CombatOuch',[False]),('CombatOuch',[True]),('OnEffectFinish',[None,None]),('OnHit',[None,bc.Native(),None,False,False,False,False])]:
                vm=VM(p,health,enabled); vm.run(method,args)
                assert bool(vm.writes)==(not enabled or health>=.5)
            cases+=1
    for method,args in [('CombatOuch',[False]),('CombatOuch',[True]),('OnEffectFinish',[None,None]),('OnHit',[None,bc.Native(),None,False,False,False,False])]:
        for transition in ((.4,False),(.8,True)):
            vm=VM(p,.8,transition=transition); vm.run(method,args)
            assert not any(h<.5 or d for m,h,d in vm.writes)
            if method=='OnEffectFinish': assert not vm.writes
            cases+=1
    for method,args in [('OnUpdate',[]),('CombatOuch',[False]),('CombatOuch',[True]),('OnEffectFinish',[None,None])]:
        vm=VM(p,.8,dead=True); vm.run(method,args); assert not vm.writes
        cases+=1
    print(f'PASS: {cases} compiled-script scenarios; thresholds, toggle, delayed handoff and death; original signatures retained')

if __name__=='__main__':main()
