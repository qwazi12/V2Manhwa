cd "$(dirname "$0")"; n=$(printf %02d $1); [ -f gate-log/approved/fall_$n.json ] && exit 0; b=""; [ $1 -gt 1 ] && b="--before draw-$(printf %02d $(($1-1))).png"
python3 ../gate/image_gate.py draw-$n.png "fall $n" gate-log --sheet ../../ai-art/03-storyboard/refs/E-younghoon.png --facts ../facts-younghoon.md $b > work/gate-$n.txt 2>&1; exit 0
