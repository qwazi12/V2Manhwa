cd "$(dirname "$0")"; B="../../ai-art/03-storyboard"; L=../ch34/gate-trial; T=.4988; U=.5012; V=.498; X=.5025
P="${MANHWA_PROJECT:?set MANHWA_PROJECT to the chapter project folder}/crops"
( python3 image_gate.py $B/grid-3.png "new 09" $L --box 0,0,$T,$V & python3 image_gate.py $B/grid-3.png "new 10" $L --box $U,0,1,$V & python3 image_gate.py $B/grid-3.png "new 12" $L --box $U,$X,1,1 & wait )
( python3 image_gate.py $B/grid-6.png "new 24" $L --box $U,$X,1,1 & python3 image_gate.py $B/grid-1.png "new 04" $L --box $U,$X,1,1 & python3 image_gate.py $B/grid-2.png "new 05" $L --box 0,0,$T,$V & wait )
( python3 image_gate.py $P/page008_panel_001.png "original 008_001" $L --box 0,.29,1,1 & python3 image_gate.py $P/page012_panel_001.png "original 012_001" $L --box 0,0,1,.87 & wait )
