#!/bin/sh
# Turns the wind, not the airfoil:  scripts/set_angle.sh 10
cd "$(dirname "$0")/.." || exit 1
awk -v a="$1" 'BEGIN{r=a*atan2(0,-1)/180; c=cos(r); s=sin(r);
printf "// Written by scripts/set_angle.sh\nwind    (%.9f %.9f 0);   // %s degrees\nliftDir (%.9f %.9f 0);\n",c,s,a,-s,c}' > system/angle
