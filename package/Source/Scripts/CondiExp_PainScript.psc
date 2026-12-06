; SPDX-License-Identifier: GPL-3.0-only
; Modified for Combat Pain Priority by ev3rliving; based on CEE by crajj
; and Conditional Expressions by jayserpa. See NOTICE.md and LICENSE.
; Modified version: 1.1.2; licensing notices added 2026-12-06.
Scriptname CondiExp_PainScript extends ActiveMagicEffect
import CondiExp_util
import CondiExp_log
import CondiExp_Expression_Util

Actor Property PlayerRef Auto
GlobalVariable Property Condiexp_CurrentlyBusy Auto
GlobalVariable Property Condiexp_CurrentlyBusyImmediate Auto
condiexp_MCM Property config auto
CondiExp_BaseExpression Property painExpr Auto

bool painApplied = false

bool Function ShouldHoldPain()
    if !PlayerRef || PlayerRef.IsDead() || !config || !config.Go || !painExpr
        return false
    endif
    if !painExpr.Enabled || !PlayerRef.HasSpell(config.CondiExp_Effects)
        return false
    endif
    if config.Condiexp_GlobalPain.GetValueInt() != 1 || PlayerRef.GetActorValuePercentage("Health") >= 0.5
        return false
    endif
    return config.Go.isModEnabled() && !config.Go.isSuspendedByKey() && !config.Go.isSuspendedByDhlpEvent()
EndFunction

Function ApplyHeldPain()
    if ShouldHoldPain() && Condiexp_CurrentlyBusyImmediate.GetValueInt() == 1 && !shouldDeferPollingPlayer3D(PlayerRef)
        PlayPainExpression(PlayerRef, painExpr)
        painApplied = true
    endif
EndFunction

Event OnEffectStart(Actor akTarget, Actor akCaster)
    Condiexp_CurrentlyBusyImmediate.SetValueInt(1)
    Condiexp_CurrentlyBusy.SetValueInt(1)
    config.currentExpression = "Pain"
    ; Establish the face now rather than waiting for the effect to finish.
    ApplyHeldPain()
    SendSLAModEvent(config.Go.arousalPainThreshold, config.Go.arousalPain, "not feeling aroused because of very strong pain", PlayerRef, "CondiExpPain")
EndEvent

Event OnEffectFinish(Actor akTarget, Actor akCaster)
    int ticks = 0
    ; The trigger effect ends when its busy flag is raised. Keep that lock
    ; until pain actually ends; never reset the face between pain phases.
    if !painApplied
        ApplyHeldPain()
    endif
    while ShouldHoldPain() && Condiexp_CurrentlyBusyImmediate.GetValueInt() == 1
        Utility.Wait(0.25)
        ticks += 1
        if ticks >= 12
            ApplyHeldPain()
            ticks = 0
        endif
    endwhile
    ; A scene/pause or another owner may already have cleared the busy flags.
    ; Do not reset its face; check player death before calling the CEE utility.
    if Condiexp_CurrentlyBusyImmediate.GetValueInt() == 1
        if painApplied && PlayerRef && !PlayerRef.IsDead() && config.Go.isModEnabled() && !config.Go.isSuspendedByKey() && !config.Go.isSuspendedByDhlpEvent()
            resetMFGSmooth(PlayerRef)
        endif
        Condiexp_CurrentlyBusyImmediate.SetValueInt(0)
        Condiexp_CurrentlyBusy.SetValueInt(0)
    endif
    if config.currentExpression == "Pain"
        config.currentExpression = ""
    endif
EndEvent
