# gate every storyboard frame that has no verdict yet, three at a time, after the trial ends
cd "$(dirname "$0")"; L=../ch34/gate-trial; B=../../ai-art/03-storyboard
while pgrep -f "gate/trial.sh|bash trial.sh" >/dev/null; do sleep 10; done
one(){ i=$1; f=$(printf "new %02d" $i); [ -f "$L/$(printf new_%02d $i).json" ] && return; g=$(( (i-1)/4+1 )); case $(( (i-1)%4 )) in 0) b=0,0,.4988,.498;; 1) b=.5012,0,1,.498;; 2) b=0,.5025,.4988,1;; 3) b=.5012,.5025,1,1;; esac; python3 image_gate.py $B/grid-$g.png "$f" $L --box $b 2>&1 || true; }
export -f one; export L B; seq 1 24 | xargs -P 3 -I{} bash -c 'one {}'
