(python3 -c "
import sys;sys.argv=['x'];import sheets as S;S.draw('C_hero1');S.draw('C_hero2')"; python3 repair.py C_hero1 C_hero2) > fourth-C.txt 2>&1 &
(python3 -c "
import sys;sys.argv=['x'];import sheets as S;S.draw('U_yh')"; python3 repair.py U_yh) > fourth-U.txt 2>&1 &
(python3 -c "
import sys;sys.argv=['x'];import sheets as S;S.draw('V_pair1')"
for i in $(seq 1 90); do grep -q "^== V_pair2" repair-log-2.txt && break; sleep 10; done
python3 -c "
import sys;sys.argv=['x'];import sheets as S;S.draw('V_pair2')"; python3 repair.py V_pair1 V_pair2) > fourth-V.txt 2>&1 &
wait; grep -h "^==" fourth-*.txt
