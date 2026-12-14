@echo off
REM Rerun the energy, noise and sustainability chain after the site's funnel changes.
REM Usage (repo root, cadaster env): "Bars's files\9_energy\code\run_all.bat"
set CAT=nomad\02_Code\data\barcelona\catastro\cat\08900U_14082026.CAT.gz
set C=Bars's files\9_energy\code
python "%C%\icaen.py" shops --cat "%CAT%" || goto :err
python "%C%\co2.py" || goto :err
python "%C%\energy_ground.py" || goto :err
python "%C%\energy_bill.py" || goto :err
python "%C%\icaen_systems.py" report || goto :err
python "%C%\validate_real.py" apply || goto :err
python "%C%\energy_poverty.py" || goto :err
python "%C%\cost.py" || goto :err
python "%C%\savings.py" || goto :err
python "Bars's files\12_housing\code\housing.py" || goto :err
python "Bars's files\11_noise\code\noise.py" report || goto :err
python "Bars's files\10_sustainability\code\build_sustainability_v12.py" || goto :err
python "Bars's files\10_sustainability\code\build_sustainability_v13.py" || goto :err
echo ALL DONE
certutil -hashfile "Bars's files\9_energy\output\energy.json" SHA256
goto :eof
:err
echo STOPPED: a step failed (or Python crashed). Run this file again.