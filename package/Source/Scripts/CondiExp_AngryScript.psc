; SPDX-License-Identifier: GPL-3.0-only
; Modified for Combat Pain Priority by ev3rliving; based on CEE by crajj
; and Conditional Expressions by jayserpa. See NOTICE.md and LICENSE.
; Modified version: 1.1.2; licensing notices added 2026-12-06.
Scriptname CondiExp_AngryScript extends ActiveMagicEffect  
import CondiExp_log
import CondiExp_util
import CondiExp_Expression_Util

Actor Property PlayerRef Auto
bool property OpenMouth Auto
keyword property vampire auto
condiexp_MCM Property config auto
GlobalVariable Property Condiexp_CurrentlyBusy Auto
GlobalVariable Property Condiexp_CurrentlyBusyImmediate Auto
GlobalVariable Property Condiexp_ModSuspended Auto
GlobalVariable Property Condiexp_Verbose Auto
GlobalVariable Property Condiexp_PO3ExtenderInstalled Auto

Event OnEffectStart(Actor akTarget, Actor akCaster)
  if !PainHasPriority()
    config.currentExpression = "Angry"
  endif
  If PlayerRef.HasKeyword(Vampire)
   ; use vanilla
  else
    Angry()
  endif
 
EndEvent

Function Angry()
    RegisterForSingleUpdate(1)
EndFunction

Event OnUpdate()
    if shouldDeferPollingPlayer3D(PlayerRef)
      RegisterForSingleUpdate(2)
      return
    endif
    if PainHasPriority()
      RegisterForSingleUpdate(1)
      return
    endif
    if OpenMouth == False && PlayerRef.IsinCombat() && Condiexp_ModSuspended.getValue() == 0 && !PlayerRef.IsDead()
      verbose(PlayerRef, "Angry", Condiexp_Verbose.GetValue() as Int)
      if (PlayerRef && !PlayerRef.IsDead()) && !PainHasPriority()
          PlayerRef.SetExpressionOverride(15, RandomNumber(Condiexp_PO3ExtenderInstalled.GetValueInt() == 1, 35, 80))
      endif
      CombatPhoneme(4, 20)
      RegisterForSingleUpdate(1)
    EndIf
EndEvent

auto State NotReacting
  Event OnHit(ObjectReference akAggressor, Form akSource, Projectile akProjectile, bool abPowerAttack, bool abSneakAttack, bool abBashAttack, bool abHitBlocked)
    GoToState("Reacting")
    if !PainHasPriority() && abHitBlocked == False && akSource as weapon && OpenMouth == False && !PlayerRef.IsDead() && RandomNumber( Condiexp_PO3ExtenderInstalled.GetValueInt() == 1, 1, 100) < 40
      OpenMouth = True
      if (PlayerRef && !PlayerRef.IsDead()) && !PainHasPriority()
          PlayerRef.SetExpressionOverride(15,100)
      endif

      If PlayerRef.HasKeyword(Vampire)
        CombatOuch(true)
      else
        CombatOuch(false)
        if (PlayerRef && !PlayerRef.IsDead()) && !PainHasPriority()
            PlayerRef.SetExpressionOverride(15,75)
        endif
      endif
      Utility.Wait(2)
      OpenMouth = False
    endif
    GoToState("NotReacting")
  EndEvent

EndState

State Reacting
  Event OnHit(ObjectReference akAggressor, Form akSource, Projectile akProjectile, bool abPowerAttack, bool abSneakAttack, bool abBashAttack, bool abHitBlocked)
    ; Do nothing
  EndEvent
EndState

Event OnEffectFinish(Actor akTarget, Actor akCaster)
  Utility.Wait(0.5)
  if PlayerRef && !PlayerRef.IsDead() && !PainHasPriority()
    CondiExp_util.resetMFGSmooth(PlayerRef)
    if config.currentExpression == "Angry"
      config.currentExpression = ""
    endif
  endif
EndEvent

; Read the existing MCM property; no new saved properties or quest state.
bool Function PainHasPriority()
    return config.Condiexp_GlobalPain.GetValueInt() == 1 && PlayerRef.GetActorValuePercentage("Health") < 0.5
EndFunction

Function CombatPhoneme(int id, int amount)
    if PlayerRef && !PlayerRef.IsDead() && !PainHasPriority()
        CondiExp_util.SetPhoneMe(PlayerRef, id, amount)
    endif
EndFunction

; Same hit reaction timing, but recheck ownership after every wait.
Function CombatOuch(bool isVampire)
    if isVampire
        CombatPhoneme(10, 60)
        CombatPhoneme(9, 60)
        CombatPhoneme(5, 60)
        Utility.Wait(4)
        CombatPhoneme(10, 0)
        CombatPhoneme(9, 0)
        CombatPhoneme(5, 0)
    else
        CombatPhoneme(10, 100)
        Utility.Wait(0.2)
        CombatPhoneme(10, 0)
    endif
    Utility.Wait(1)
EndFunction
