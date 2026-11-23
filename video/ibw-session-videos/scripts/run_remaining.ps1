# Renders the remaining IBW session videos in this window (close it to stop).
$Host.UI.RawUI.WindowTitle = "IBW session renders"
Set-Location C:\Users\USER\ibw-session-videos
python scripts\batch.py day2.json 3 14 5 6 7 8 15 2>&1 | Tee-Object -FilePath work\q4.log
python scripts\batch.py day1.json 6 7 12 14 15 16 2>&1 | Tee-Object -FilePath work\q4.log -Append
"ALL FINISHED" | Tee-Object -FilePath work\q4.log -Append
Read-Host "Done - press Enter to close"
