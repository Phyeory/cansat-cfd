#!/usr/bin/env bash
# usage: ./progress.sh CASE   -> iteration, RSS, latest Cd/Cl/Cm from forceCoeffs.dat
C=$1; W=/home/KernelPanic/.zcode/workspace/6d6d2910-4278-45e6-9146-a7874b0033be/cansat-cfd/work
L=$W/cases/$C/log.simpleFoam
it=$(grep -c '^Time = ' $L 2>/dev/null)
rss=$(ps -eo rss,args | grep "[s]impleFoam" | grep -v "bash -e" | awk '{print int($1/1024)}' | head -1)
fc=$(ls $W/cases/$C/postProcessing/forceCoeffs/0/forceCoeffs.dat 2>/dev/null)
last=$( [ -n "$fc" ] && grep -v '^#' $fc | tail -1 | awk '{printf "t=%s Cd=%.4f Cl=%.4f Cs=%.4f Cm=%.5f", $1, $3, $5, $7, $9}' )
echo "$(date +%T) $C: iter=$it rss=${rss}MB ${last:-no forces yet} fatal=$(grep -cE 'FOAM FATAL|sigFpe' $L 2>/dev/null)"
