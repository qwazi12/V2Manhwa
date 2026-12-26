(python3 -c "
import sys;sys.argv=['x'];import sheets as S;S.draw('W_pair')"; python3 repair.py W_pair) > fifth-W.txt 2>&1 &
(python3 -c "
import sys;sys.argv=['x'];import sheets as S;S.draw('V_pair1');S.draw('V_pair2')"; python3 repair.py V_pair1 V_pair2) > fifth-V.txt 2>&1 &
wait; grep -h "^==" fifth-*.txt
