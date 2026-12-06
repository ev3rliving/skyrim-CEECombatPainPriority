; SPDX-License-Identifier: GPL-3.0-only
; Modified for Combat Pain Priority by ev3rliving; based on CEE by crajj
; and Conditional Expressions by jayserpa. See NOTICE.md and LICENSE.
; Modified version: 1.1.2; licensing notices added 2026-12-06.
Scriptname CondiExp_Cold_Script extends ActiveMagicEffect 
import CondiExp_log
import CondiExp_util
Actor Property PlayerRef Auto
GlobalVariable Property Condiexp_CurrentlyCold Auto 
GlobalVariable Property Condiexp_CurrentlyBusy Auto
GlobalVariable Property Condiexp_CurrentlyBusyImmediate Auto
GlobalVariable Property Condiexp_ColdMethod Auto
GlobalVariable Property Condiexp_ModSuspended Auto
GlobalVariable Property Condiexp_GlobalCold Auto
condiexp_MCM Property config auto
GlobalVariable Property Condiexp_Verbose Auto

int coldExpression = 0 
 
Event OnEffectStart(Actor akTarget, Actor akCaster)
    if ShouldYieldToPain()
        return
    endif
    Condiexp_CurrentlyBusy.SetValueInt(1)
    trace_line("CondiExp_Cold: OnEffectStart", Condiexp_Verbose.GetValueInt())
	config.currentExpression="Cold"
	; a hard stop resets the face but leaves the ramp counter high - start
	; every episode from a clean ramp so the squint builds with the face
	coldExpression = 0
EndEvent

Function ShowExpression()
    if ShouldYieldToPain()
        return
    endif
	; severity (1 = chilly, 2 = cold, 3 = freezing) comes from StartMod via
	; config.Go - see coldSeverity there for why it's not in the cold global
	int severity = config.Go.coldSeverity
	if severity < 1
		severity = 1
	elseif severity > 3
		severity = 3
	endif
	; honor the MCM strength sliders, same as the JSON expression path
	float exprStr = config.Condiexp_ExpressionStr.GetValue()
	float modStr = config.Condiexp_ModifierStr.GetValue()
	float phStr = config.Condiexp_PhonemeStr.GetValue()
	verbose(PlayerRef, "Cold: severity " + severity, Condiexp_Verbose.GetValueInt())

	; severity shapes the episode: fear-base strength, squint depth,
	; whether the lips chatter at all, and how long it runs
	int baseStrength = 90
	int rampTarget = 65
	float maxTime = 15.0
	if severity == 1
		baseStrength = 50
		rampTarget = 40
		maxTime = 10.0
	elseif severity == 3
		baseStrength = 100
		rampTarget = 85
		maxTime = 20.0
	endif
	ColdMood(baseStrength, exprStr)

	float elapsed = 0.0
	int peakMin = 10
	int peakMax = 18
	float restMin = 0.4
	float restMax = 1.2
	if severity == 3
		peakMin = 14
		peakMax = 24
		restMin = 0.2
		restMax = 0.7
	endif
	int burstCycles = 0
	int c = 0
	float rest = 0.0

	while isCold() && (elapsed < maxTime)
		Utility.Wait(0.2)
		elapsed += 0.2                   ; keep track of time spent
		 ; cold intro: squint + both brows knit inward
		if (coldExpression <= rampTarget)
			if (coldExpression < 0)
				coldExpression = 0
			endif
			ColdModifier( 12, coldExpression, modStr)
			ColdModifier( 13, coldExpression, modStr)
			ColdModifier( 4, coldExpression, modStr)
			ColdModifier( 5, coldExpression, modStr)
			coldExpression += 5
		elseif severity == 1
			; chilly: hold the huddled squint - no teeth chatter yet
			Utility.Wait(0.3)
			elapsed += 0.3
		else
			; Tremble in waves, not a metronome: a short burst of chatter
			; with a random peak, then a beat of stillness holding the
			; squint - freezing chatters harder with shorter rests
			burstCycles = Utility.RandomInt(2, 4)
			c = 0
			while c < burstCycles
				ColdPhoneme( 0, 3, phStr)
				Utility.Wait(0.05)
				ColdPhoneme( 0, Utility.RandomInt(peakMin, peakMax), phStr)
				Utility.Wait(0.05)
				ColdPhoneme( 0, Utility.RandomInt(2, 6), phStr)
				Utility.Wait(0.05)
				c += 1
			endwhile
			ColdPhoneme( 0, 0, phStr)
			rest = Utility.RandomFloat(restMin, restMax)
			Utility.Wait(rest)
			elapsed += (burstCycles * 0.15) + rest
		endif
	endwhile
endFunction

bool Function isCold()
	bool bIsCold = Condiexp_CurrentlyCold.GetValueInt() >= 1

	bool isSuspended =  Condiexp_ModSuspended.GetValueInt() == 1
	bool isDisabled = Condiexp_GlobalCold.GetValueInt() == 0
	bool isImmediateEffect = Condiexp_CurrentlyBusyImmediate.GetValueInt() != 0 
	bool lowStamina = PlayerRef.GetActorValuePercentage("Stamina") < 0.5
	bool lowHealth = PlayerRef.GetActorValuePercentage("Health") < 0.5
	
	bool isSwimming = PlayerRef.IsSwimming()

	If isSuspended || isDisabled || lowStamina || lowHealth || isSwimming || isImmediateEffect || !bIsCold || isMouthBusyMFG(PlayerRef)
		log("CondiExp_Cold: cancelled effect")
		return false
	else
		return true
	endif
endfunction

bool Function isHardStop()
	bool isImmediateEffect = Condiexp_CurrentlyBusyImmediate.GetValueInt() != 0 
    bool isSuspended = Condiexp_ModSuspended.GetValueInt() != 0
    
	If isImmediateEffect || isMouthBusyMFG(PlayerRef) || isSuspended
		log("CondiExp_Cold: hard stop")
		return true
	endif

    return false
endfunction

Event OnEffectFinish(Actor akTarget, Actor akCaster)
    trace_line("CondiExp_Cold: OnEffectFinish - starting", Condiexp_Verbose.GetValueInt())
    Int Seconds = RandomNumber(config.Condiexp_PO3ExtenderInstalled.getValue() == 1, 1, 3)
	Utility.Wait(Seconds)
    if ShouldYieldToPain()
        return
    endif
    ShowExpression()
	; now we start/continue the outro sequence if not hard stop
    if isHardStop()
        ResetColdFace()
    else
        trace_line("Cold: cold outro", Condiexp_Verbose.GetValueInt())
        float outroModStr = config.Condiexp_ModifierStr.GetValue()
	    while (coldExpression >= 0) && !ShouldYieldToPain()
	    	if (coldExpression > 85)
	    		coldExpression = 85 ; highest ramp target (freezing)
	    	endif
	    	ColdModifier( 12, coldExpression, outroModStr)
	    	ColdModifier( 13, coldExpression, outroModStr)
	    	ColdModifier( 4, coldExpression, outroModStr)
	    	ColdModifier( 5, coldExpression, outroModStr)
	    	coldExpression  -= 5
	    	Utility.Wait(0.15) ; warming up and relaxing - brisk fade, not molasses
	    endwhile
	    ResetColdFace()
    endif

	trace_line("Cold: OnEffectFinish done", Condiexp_Verbose.GetValueInt())
    if !ShouldYieldToPain()
        if config.currentExpression == "Cold"
            config.currentExpression = ""
        endif
        if Condiexp_CurrentlyBusyImmediate.GetValueInt() == 0
            Condiexp_CurrentlyBusy.SetValueInt(0)
        endif
    endif
EndEvent

; A cancelled cold episode must not overwrite the higher-priority pain face.
; Check at every write, including after waits inside chatter and the outro.
bool Function ShouldYieldToPain()
    if !PlayerRef || PlayerRef.IsDead()
        return true
    endif
    return config.Condiexp_GlobalPain.GetValueInt() == 1 && PlayerRef.GetActorValuePercentage("Health") < 0.5
EndFunction

Function ColdMood(int strength, float modifier)
    if !ShouldYieldToPain()
        CondiExp_util.SmoothSetExpression(PlayerRef, 1, strength, modifier)
    endif
EndFunction

Function ColdModifier(int id, int strength, float modifier)
    if !ShouldYieldToPain()
        CondiExp_util.SetModifierFast(PlayerRef, id, strength, modifier)
    endif
EndFunction

Function ColdPhoneme(int id, int strength, float modifier)
    if !ShouldYieldToPain()
        CondiExp_util.SetPhonemeFast(PlayerRef, id, strength, modifier)
    endif
EndFunction

Function ResetColdFace()
    if !ShouldYieldToPain()
        resetMFGSmooth(PlayerRef)
    endif
EndFunction
