#!/bin/sh
F=/home/claude/holdem-god/public/index.html
E=$(grep -n "^{$" $F | head -1 | cut -d: -f1)
S=$(grep -n "^const __m={}" $F | cut -d: -f1)
{ sed -n "${S},$((E-1))p" $F; echo "module.exports={require};"; } > /home/claude/sim/mods.js
