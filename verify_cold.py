from pathlib import Path
import sys
from tools.pex import Pex, VM as BaseVM, Native, signature
ROOT=Path(__file__).resolve().parent

class VM(BaseVM):
    def __init__(self,p,health=.4,enabled=True,transition=0,dead=False):
        self.p=p; self.health=health; self.enabled=enabled; self.transition=transition; self.dead=dead
        self.player=Native(); self.busy=Native(value=1); self.immediate=Native(value=int(health<.5 and enabled))
        self.config=Native(condiexp_globalpain=Native(value=int(enabled)),currentexpression='Pain' if self.immediate.value else 'Cold',go=Native(coldseverity=1),condiexp_expressionstr=Native(value=1),condiexp_modifierstr=Native(value=1),condiexp_phonemestr=Native(value=1),condiexp_po3extenderinstalled=Native(value=1))
        self.vars={'self':self,'::playerref_var':self.player,'::config_var':self.config,'::condiexp_currentlybusy_var':self.busy,'::condiexp_currentlybusyimmediate_var':self.immediate,'::condiexp_currentlycold_var':Native(value=0),'::condiexp_modsuspended_var':Native(value=0),'::condiexp_globalcold_var':Native(value=1),'::condiexp_verbose_var':Native(value=0),'coldexpression':0}
        self.writes=[];self.waits=0
    def method(self,obj,name,args):
        if obj is self:return self.run(name,args)
        if obj is self.player:
            if name=='getactorvaluepercentage':return self.health if args[0].lower()=='health' else 1.0
            if name=='isdead':return self.dead
            if name=='isswimming':return False
        if name in ('getvalue','getvalueint'):return obj.value
        if name=='setvalueint':obj.value=args[0];return
        raise AssertionError(('method',name))
    def static(self,cls,name,args):
        if name in ('trace_line','log','verbose'):return
        if name=='ismouthbusymfg':return False
        if name in ('randomnumber','randomint'):return 1
        if name=='randomfloat':return args[0]
        if name=='wait':
            self.waits+=1
            if self.waits==self.transition:
                self.health=.4;self.immediate.value=1;self.busy.value=1;self.config.currentexpression='Pain'
            return
        if name in ('smoothsetexpression','setmodifierfast','setphonemefast','resetmfgsmooth'):
            self.writes.append((name,self.health,self.dead));return
        raise AssertionError(('static',name))

def main():
    p=Pex((Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'package/Scripts/CondiExp_Cold_Script.pex').read_bytes())
    vm=VM(p);vm.run('OnEffectFinish',[None,None])
    if '--reproduce' in sys.argv:
        assert any(x[0]=='resetmfgsmooth' for x in vm.writes)
        assert vm.config.currentexpression=='' and vm.busy.value==0
        print('REPRODUCED: original Cold cleanup resets the face and clears Pain label/general busy flag while pain owns the immediate flag.')
        return
    count=0
    for method,args in [('OnEffectStart',[None,None]),('ShowExpression',[]),('OnEffectFinish',[None,None])]:
        for health in (.1,.49999):
            vm=VM(p,health=health);vm.run(method,args)
            assert not vm.writes,(method,vm.writes)
            assert vm.config.currentexpression=='Pain' and vm.busy.value==vm.immediate.value==1
            count+=1
    for transition in (1,2):
        vm=VM(p,health=.8,transition=transition);vm.run('OnEffectFinish',[None,None])
        assert not any(h<.5 for _,h,_ in vm.writes),vm.writes
        assert vm.config.currentexpression=='Pain' and vm.busy.value==vm.immediate.value==1
        count+=1
    for health,enabled in [(.5,True),(.8,True),(.4,False)]:
        vm=VM(p,health=health,enabled=enabled);vm.run('OnEffectFinish',[None,None])
        assert any(n=='resetmfgsmooth' for n,_,_ in vm.writes)
        assert vm.config.currentexpression=='' and vm.busy.value==0
        count+=1
    for transition in (2,3,4,5,6):
        vm=VM(p,health=.8,transition=transition)
        vm.vars['::condiexp_currentlycold_var'].value=3
        vm.config.go.coldseverity=3
        vm.vars['coldexpression']=90
        vm.run('OnEffectFinish',[None,None])
        assert not any(h<.5 for _,h,_ in vm.writes),vm.writes
        assert vm.config.currentexpression=='Pain' and vm.busy.value==vm.immediate.value==1
        count+=1
    for method,args in [('ColdMood',[50,1.0]),('ColdModifier',[4,50,1.0]),('ColdPhoneme',[0,15,1.0]),('ResetColdFace',[])]:
        vm=VM(p);vm.run(method,args);assert not vm.writes;count+=1
    vm=VM(p,health=.8,dead=True);vm.run('OnEffectFinish',[None,None]);assert not vm.writes;count+=1
    print(f'PASS: {count} compiled cold-handoff cases, including delayed pain takeover, normal cleanup, toggle and death.')

if __name__=='__main__':main()
