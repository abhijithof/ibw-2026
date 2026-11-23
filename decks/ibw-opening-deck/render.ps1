param([string]$deck,[string]$prefix)
$pp = New-Object -ComObject PowerPoint.Application
$p = $pp.Presentations.Open($deck, $true, $false, $false)
$i=1; foreach($s in $p.Slides){ $s.Export("C:\Users\USER\ibw-opening-deck\render\$prefix-$('{0:D2}' -f $i).png","PNG",1600,900); $i++ }
$p.Close()
