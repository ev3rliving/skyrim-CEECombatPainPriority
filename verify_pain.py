from pathlib import Path
import types,struct,subprocess,json,hashlib,zipfile
ROOT=Path(__file__).resolve().parent
path=ROOT/'tools/pex.py'
bc=types.ModuleType('bc');bc.__file__=str(path)
# Extend the mocked bytecode runner with Papyrus integer addition.
source=path.read_text().replace('elif op == 27: put(a[0],get(a[1])+get(a[2]))','elif op in (1, 2, 27): put(a[0],get(a[1])+get(a[2]))')
exec(compile(source,str(path),'exec'),bc.__dict__)
PACKAGE=ROOT/'package'
p=bc.Pex((PACKAGE/'Scripts/CondiExp_PainScript.pex').read_bytes())
old=bc.Pex((ROOT/'baseline/Scripts/CondiExp_PainScript.pex').read_bytes())
for state in old.states:
    for f in state['funcs']:
        _,new=p.find(old.strings[state['name']],old.strings[f['name']])
        assert bc.signature(old,f)==bc.signature(p,new)

class VM(bc.VM):
    def __init__(self,exit_kind='heal',exit_tick=16):
        self.p=p;self.health=.4;self.dead=False;self.enabled=True;self.mod=True
        self.key=False;self.scene=False;self.spell=True;self.deferred=False
        self.tick=0;self.exit_kind=exit_kind;self.exit_tick=exit_tick
        self.player=bc.Native();self.go=bc.Native(arousalpainthreshold=0,arousalpain=200)
        self.pain=bc.Native(enabled=True)
        self.toggle=bc.Native(value=1);self.busy=bc.Native(value=0);self.immediate=bc.Native(value=0)
        self.config=bc.Native(go=self.go,condiexp_globalpain=self.toggle,condiexp_effects=bc.Native(),currentexpression='')
        self.vars={'self':self,'::playerref_var':self.player,'::config_var':self.config,'::painexpr_var':self.pain,'::condiexp_currentlybusy_var':self.busy,'::condiexp_currentlybusyimmediate_var':self.immediate,'painapplied':False}
        self.applies=[];self.resets=[]
    def method(self,obj,method,args):
        if obj is self:return self.run(method,args)
        if method=='getvalueint':return obj.value
        if method=='setvalueint':obj.value=args[0];return
        if obj is self.player:
            if method=='isdead':return self.dead
            if method=='hasspell':return self.spell
            if method=='getactorvaluepercentage':return self.health
        if obj is self.go:
            if method=='ismodenabled':return self.mod
            if method=='issuspendedbykey':return self.key
            if method=='issuspendedbydhlpevent':return self.scene
        raise AssertionError(method)
    def static(self,cls,method,args):
        if method=='shoulddeferpollingplayer3d':return self.deferred
        if method=='sendslamodevent':return
        if method=='playpainexpression':
            assert self.health<.5 and not self.dead and self.mod and self.toggle.value==1
            self.applies.append(self.tick);return
        if method=='resetmfgsmooth':
            assert not self.dead and self.mod and not self.key and not self.scene
            self.resets.append(self.tick);return
        if method=='wait':
            assert args==[.25]
            self.tick+=1
            assert self.tick<=80,'Loop failed to exit'
            if self.tick==self.exit_tick:
                k=self.exit_kind
                if k=='heal':self.health=.5
                elif k=='death':self.dead=True
                elif k=='disable':self.toggle.value=0
                elif k=='pause':self.key=True
                elif k=='scene':self.scene=True
                elif k=='suspend':self.mod=False
                elif k=='uninstall':self.spell=False
                elif k=='ownership':self.immediate.value=0;self.busy.value=0;self.config.currentexpression='Other'
            return
        raise AssertionError((cls,method))

cases=0
for kind in ['heal','death','disable','pause','scene','suspend','uninstall','ownership']:
    for ticks in [1,12,16,37]:
        vm=VM(kind,ticks)
        vm.run('OnEffectStart',[vm.player,vm.player]);assert vm.applies==[0]
        vm.run('OnEffectFinish',[vm.player,vm.player])
        assert vm.tick==ticks and vm.immediate.value==vm.busy.value==0
        assert all(t<ticks for t in vm.applies)
        assert vm.resets==([ticks] if kind in ['heal','disable','uninstall'] else [])
        assert vm.config.currentexpression==('Other' if kind=='ownership' else '')
        cases+=1
vm=VM('heal',37);vm.run('OnEffectStart',[None,None]);vm.run('OnEffectFinish',[None,None])
assert vm.applies==[0,12,24,36] and vm.resets==[37]
vm=VM();vm.health=.5;vm.run('OnEffectStart',[None,None]);vm.run('OnEffectFinish',[None,None]);assert not vm.applies and not vm.resets
vm=VM();vm.deferred=True;vm.run('OnEffectStart',[None,None]);vm.run('OnEffectFinish',[None,None]);assert not vm.applies and not vm.resets
print(f'PASS: {cases+3} compiled lifecycle cases; immediate pain, no resets between phases, healing/death/disable/scene/pause/uninstall/ownership exits, 50% boundary and deferred 3D.')

for p in (PACKAGE/'Scripts').glob('*.pex'):
 assert b'canwriteface' not in p.read_bytes().lower(), p
print('PASS: no compiled references to CanWriteFace')
